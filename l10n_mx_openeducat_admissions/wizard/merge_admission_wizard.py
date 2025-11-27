# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class MergeAdmissionWizard(models.TransientModel):
    _name = 'merge.admission.wizard'
    _description = 'Wizard to Merge Admission Registers'

    register_id = fields.Many2one(
        'op.admission.register', 
        string='Registro de Admision', 
        required=True
    )
    done_count = fields.Integer(
        string='Total en Estado Done', 
        compute='_compute_done_count'
    )
    merge_with = fields.Many2one(
        'op.admission.register', 
        string='Fusionar con', 
        required=True
    )
    admission_ids = fields.Many2many(
        'op.admission', 
        string='Admisiones a Fusionar', 
        domain="[('state', '=', 'done'), ('register_id', '=', register_id)]"
    )

    @api.depends('register_id')
    def _compute_done_count(self):
        for record in self:
            if record.register_id:
                record.done_count = self.env['op.admission'].search_count([
                    ('register_id', '=', record.register_id.id),
                    ('state', '=', 'done')
                ])
            else:
                record.done_count = 0

    def action_merge_registers(self):
        """
        MODIFICADO: Detecta formaciones laborales y abre wizard de mapeo
        """
        self.ensure_one()
        
        if not self.admission_ids:
            raise ValueError("No hay registros seleccionados para fusionar.")
        
        # Detectar si hay formaciones laborales
        formacion_subjects = self._detect_formacion_laboral(self.admission_ids[0])
        
        if formacion_subjects:
            # Abrir wizard de mapeo
            _logger.info("[WIZARD FUSION] Detectadas %s formaciones laborales, abriendo wizard de mapeo" % len(formacion_subjects))
            return self._open_mapping_wizard(self.admission_ids[0], formacion_subjects, from_merge=True)
        else:
            # Continuar con el proceso normal
            _logger.info("[WIZARD FUSION] No se detectaron formaciones laborales, procesando directamente")
            return self._process_merge(self.admission_ids)

    def _detect_formacion_laboral(self, admission):
        """
        Detecta si el alumno tiene calificaciones en formaciones laborales
        Retorna lista de {subject, schedule} únicos
        """
        student_id = admission.student_id.id
        old_register_id = admission.register_id.id
        
        student_grades = self.env['op.student.grades'].search([
            ('student_id', '=', student_id),
            ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id),
            ('evaluation_to_faculties_id.subject_id.name', 'ilike', 'FORMACION LABORAL BASICO')
        ])
        
        if student_grades:
            # Agrupar por subject_id y schedule para evitar duplicados
            formacion_dict = {}
            for grade in student_grades:
                subject = grade.evaluation_to_faculties_id.subject_id
                schedule = grade.evaluation_to_faculties_id.evaluation_schedule_id
                
                key = (subject.id, schedule.id)
                if key not in formacion_dict:
                    formacion_dict[key] = {
                        'subject': subject,
                        'schedule': schedule
                    }
            
            return list(formacion_dict.values())
        
        return []

    def _open_mapping_wizard(self, admission, formacion_subjects, from_merge=False):
        """
        Abre el wizard de mapeo de formaciones laborales
        """
        # Crear el wizard
        mapping_wizard = self.env['formacion.laboral.mapping.wizard'].create({
            'admission_id': admission.id,
            'old_register_id': admission.register_id.id,
            'new_register_id': self.merge_with.id,
            'is_from_merge': from_merge,
            'merge_wizard_id': self.id if from_merge else False
        })
        
        # Crear las líneas de mapeo
        for item in formacion_subjects:
            # Buscar una formación laboral por defecto en el destino (la primera disponible)
            default_subject = self.env['op.evaluation.to.faculties'].search([
                ('admission_register_id', '=', self.merge_with.id),
                ('subject_id.name', 'ilike', 'FORMACION LABORAL BASICO')
            ], limit=1).subject_id
            
            self.env['formacion.laboral.mapping.line'].create({
                'wizard_id': mapping_wizard.id,
                'old_subject_id': item['subject'].id,
                'schedule_name': item['schedule'].name,
                'new_subject_id': default_subject.id if default_subject else False
            })
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Mapear Formaciones Laborales',
            'res_model': 'formacion.laboral.mapping.wizard',
            'res_id': mapping_wizard.id,
            'view_mode': 'form',
            'target': 'new'
        }

    def action_merge_registers_with_mapping(self):
        """
        Ejecuta la fusión después de aplicar el mapeo
        """
        # Obtener el mapeo del contexto
        subject_mapping = self.env.context.get('formacion_laboral_mapping', {})
        
        _logger.info("[WIZARD FUSION] Aplicando fusión con mapeo de formaciones: %s" % subject_mapping)
        
        return self._process_merge(self.admission_ids, subject_mapping=subject_mapping)

    def _process_merge(self, admissions, subject_mapping=None):
        """
        Fusiona admisiones y mueve calificaciones automáticamente
        Considera NIVEL, TODOS LOS PARCIALES y CALIFICACION FINAL
        IGNORANDO EL PROFESOR (puede cambiar entre grupos)
        Aplica mapeo de formaciones laborales si está presente
        """
        if subject_mapping is None:
            subject_mapping = {}
        
        _logger.info("")
        _logger.info("="*70)
        _logger.info("[WIZARD FUSION] Iniciando fusion de %s admisiones" % len(admissions))
        _logger.info("[WIZARD FUSION] De registro %s a %s" % (self.register_id.id, self.merge_with.id))
        
        if subject_mapping:
            _logger.info("[WIZARD FUSION] Mapeo de formaciones laborales activo: %s mapeos" % len(subject_mapping))
        
        # Obtener información del registro origen
        old_course_id = self.register_id.course_id.id if self.register_id.course_id else False
        old_academic_year_id = self.register_id.academic_years_id.id if self.register_id.academic_years_id else False
        
        # Obtener información del registro destino
        new_course_id = self.merge_with.course_id.id if self.merge_with.course_id else False
        new_academic_year_id = self.merge_with.academic_years_id.id if self.merge_with.academic_years_id else False
        
        # Determinar si es el mismo contexto
        # SOLO se considera mismo contexto si es el MISMO NIVEL
        # NO importa si el año académico es diferente (MATUTINO vs VESPERTINO)
        same_context = (
            old_course_id and new_course_id and 
            old_course_id == new_course_id
        )
        
        _logger.info("[WIZARD FUSION] Nivel anterior: %s | Nivel nuevo: %s" % (old_course_id, new_course_id))
        _logger.info("[WIZARD FUSION] Año anterior: %s | Año nuevo: %s" % (old_academic_year_id, new_academic_year_id))
        _logger.info("[WIZARD FUSION] Mismo contexto (nivel): %s" % same_context)
        
        # Procesar cada admision
        for admission in admissions:
            student_id = admission.student_id.id
            student_name = admission.student_id.name
            old_register_id = admission.register_id.id
            
            _logger.info("[WIZARD FUSION] Procesando alumno: %s (ID: %s)" % (student_name, student_id))
            
            # ============================================================
            # 1. MOVER/ELIMINAR EVALUACIONES (op.evaluation)
            # ============================================================
            
            evaluations = self.env['op.evaluation'].search([
                ('student_id', '=', student_id),
                ('admission_register_id', '=', old_register_id)
            ])
            
            _logger.info("[WIZARD FUSION] Evaluaciones encontradas: %s" % len(evaluations))
            
            if same_context:
                # MISMO CONTEXTO: Mover evaluaciones
                if evaluations:
                    evaluations.write({'admission_register_id': self.merge_with.id})
                    _logger.info("[WIZARD FUSION] Movidas %s evaluaciones (mismo contexto)" % len(evaluations))
            else:
                # DIFERENTE CONTEXTO: Eliminar evaluaciones anteriores
                if evaluations:
                    evaluations.unlink()
                    _logger.info("[WIZARD FUSION] Eliminadas %s evaluaciones (diferente contexto)" % len(evaluations))
            
            # ============================================================
            # 2. MOVER/ELIMINAR STUDENT GRADES (TODOS LOS PARCIALES + FINAL)
            # ============================================================
            
            # Buscar TODAS las líneas de calificaciones del alumno en el registro anterior
            student_grades = self.env['op.student.grades'].search([
                ('student_id', '=', student_id),
                ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id)
            ])
            
            _logger.info("[WIZARD FUSION] Student grades encontradas (todos los parciales + final): %s" % len(student_grades))
            
            if same_context:
                # MISMO CONTEXTO: Mover calificaciones respetando el mismo parcial
                if student_grades:
                    moved_count = 0
                    not_found_count = 0
                    mapped_count = 0
                    
                    # Agrupar por schedule name para ver qué parciales tiene
                    schedules_found = set()
                    
                    for grade in student_grades:
                        old_faculty = grade.evaluation_to_faculties_id
                        old_schedule_name = old_faculty.evaluation_schedule_id.name
                        old_schedule_id = old_faculty.evaluation_schedule_id.id
                        old_subject_id = old_faculty.subject_id.id
                        old_subject_name = old_faculty.subject_id.name
                        
                        schedules_found.add(old_schedule_name)
                        
                        # CRÍTICO: Verificar si hay mapeo para esta materia
                        target_subject_id = subject_mapping.get(old_subject_id, old_subject_id)
                        
                        if target_subject_id != old_subject_id:
                            target_subject_name = self.env['op.subject'].browse(target_subject_id).name
                            _logger.info("[WIZARD FUSION]   🔀 MAPEO: %s → %s | Schedule: %s" % (
                                old_subject_name,
                                target_subject_name,
                                old_schedule_name
                            ))
                            mapped_count += 1
                        else:
                            _logger.info("[WIZARD FUSION]   Buscando: %s | Materia: %s" % (
                                old_schedule_name,
                                old_subject_name
                            ))
                        
                        # CRÍTICO: Extraer solo el tipo de evaluación (antes del /)
                        # Ejemplo: "PARCIAL 1 SEMESTRAL/INGLES V" → "PARCIAL 1 SEMESTRAL"
                        # Esto funciona tanto para "PARCIAL 1 SEMESTRAL/..." como "PARCIAL 1 SEMESTRAL VES/..."
                        schedule_parts = old_schedule_name.split('/')
                        schedule_type = schedule_parts[0].strip() if schedule_parts else old_schedule_name

                        # Remover sufijos de turno del tipo de evaluación
                        for suffix in [' MAT', ' VES', ' MATUTINO', ' VESPERTINO']:
                            if schedule_type.endswith(suffix):
                                schedule_type = schedule_type.replace(suffix, '').strip()
                                break

                        _logger.info("[WIZARD FUSION]     Buscando por tipo: '%s' + Materia ID: %s" % (schedule_type, target_subject_id))

                        # Buscar por materia + tipo de evaluación (ignorando la parte después del /)
                        new_faculty_eval = self.env['op.evaluation.to.faculties'].search([
                            ('admission_register_id', '=', self.merge_with.id),
                            ('subject_id', '=', target_subject_id),
                            ('evaluation_schedule_id.name', '=ilike', schedule_type + '%')
                        ], limit=1)
                        
                        if new_faculty_eval:
                            new_professor_name = new_faculty_eval.faculty_id.name if new_faculty_eval.faculty_id else "Sin profesor"
                            _logger.info("[WIZARD FUSION]     → Encontrada con profesor: %s" % new_professor_name)
                            
                            # Verificar si ya existe el alumno en la nueva evaluación
                            existing = self.env['op.student.grades'].search([
                                ('student_id', '=', student_id),
                                ('evaluation_to_faculties_id', '=', new_faculty_eval.id)
                            ], limit=1)
                            
                            if existing:
                                # Si ya existe, actualizar la calificación
                                existing.write({'grade': grade.grade})
                                grade.unlink()
                                _logger.info("[WIZARD FUSION]   ✓ Actualizada (ya existía) | Calificación: %s" % grade.grade)
                            else:
                                # Si no existe, mover la línea
                                grade.write({'evaluation_to_faculties_id': new_faculty_eval.id})
                                _logger.info("[WIZARD FUSION]   ✓ Movida correctamente | Calificación: %s" % grade.grade)
                            moved_count += 1
                        else:
                            # Si no existe la evaluación en el nuevo registro, eliminar la línea
                            _logger.warning("[WIZARD FUSION]   ✗ No existe en destino (eliminada) | Materia: %s | Schedule: %s" % (old_subject_name, old_schedule_name))
                            grade.unlink()
                            not_found_count += 1
                    
                    _logger.info("[WIZARD FUSION] Parciales/Final encontrados: %s" % ', '.join(sorted(schedules_found)))
                    _logger.info("[WIZARD FUSION] Movidas: %s | Mapeadas: %s | No encontradas: %s" % (moved_count, mapped_count, not_found_count))
            else:
                # DIFERENTE CONTEXTO: Eliminar calificaciones del contexto anterior
                if student_grades:
                    student_grades.unlink()
                    _logger.info("[WIZARD FUSION] Eliminadas %s calificaciones (diferente contexto)" % len(student_grades))
                
                # CREAR LÍNEAS VACÍAS EN EL NUEVO CONTEXTO
                new_faculty_evals = self.env['op.evaluation.to.faculties'].search([
                    ('admission_register_id', '=', self.merge_with.id)
                ])
                
                _logger.info("[WIZARD FUSION] Evaluaciones en nuevo registro: %s" % len(new_faculty_evals))
                
                created_count = 0
                for faculty_eval in new_faculty_evals:
                    # Verificar si el alumno ya tiene una línea en esta evaluación
                    existing = self.env['op.student.grades'].search([
                        ('student_id', '=', student_id),
                        ('evaluation_to_faculties_id', '=', faculty_eval.id)
                    ], limit=1)
                    
                    if not existing:
                        # Crear línea vacía
                        self.env['op.student.grades'].create({
                            'student_id': student_id,
                            'evaluation_to_faculties_id': faculty_eval.id,
                            'grade': 0
                        })
                        created_count += 1
                
                _logger.info("[WIZARD FUSION] Creadas %s lineas vacias en nuevo contexto" % created_count)
            
            # ============================================================
            # 3. CAMBIAR LA ADMISION (SIN CREAR NUEVAS FACTURAS)
            # ============================================================
            
            _logger.info("[WIZARD FUSION] Cambiando admision sin crear facturas...")
            
            admission.write({
                'state': 'draft',
                'register_id': self.merge_with.id
            })
            
            admission.write({'state': 'admission'})
            
            _logger.info("[WIZARD FUSION] Alumno procesado correctamente (facturas preservadas)")
        
        _logger.info("[WIZARD FUSION] Fusion completada exitosamente")
        _logger.info("="*70)
        
        return {'type': 'ir.actions.act_window_close'}