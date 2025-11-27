# -*- coding: utf-8 -*-
from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class OpAdmissionInherit(models.Model):
    _inherit = 'op.admission'

    def write(self, vals):
        """
        Hook que intercepta cambios en el campo register_id
        Mueve las calificaciones cuando se cambia de grupo/admisión
        SOLO valida el NIVEL (ignora año académico)
        Detecta formaciones laborales y abre wizard de mapeo
        """
        # Guardar el estado anterior ANTES del write
        old_data = {}
        for admission in self:
            old_data[admission.id] = {
                'register_id': admission.register_id.id if admission.register_id else False,
                'course_id': admission.register_id.course_id.id if admission.register_id and admission.register_id.course_id else False,
                'academic_year_id': admission.register_id.academic_years_id.id if admission.register_id and admission.register_id.academic_years_id else False,
            }
        
        # Si se está cambiando el register_id, verificar formaciones laborales ANTES del write
        if 'register_id' in vals and vals.get('register_id'):
            new_register_id = vals['register_id']
            
            for admission in self:
                old_register_id = old_data.get(admission.id, {}).get('register_id')
                
                # Solo procesar si realmente cambió el register_id
                if old_register_id and old_register_id != new_register_id:
                    # Verificar si hay mapeo en el contexto (viene del wizard de mapeo)
                    if not self.env.context.get('formacion_laboral_mapping'):
                        # Detectar formaciones laborales
                        formacion_subjects = self._detect_formacion_laboral_hook(admission, old_register_id)
                        
                        if formacion_subjects:
                            # Abrir wizard de mapeo y detener el write
                            _logger.info("[CAMBIO ADMISION] Detectadas %s formaciones laborales, abriendo wizard de mapeo" % len(formacion_subjects))
                            return self._open_mapping_wizard_hook(admission, old_register_id, new_register_id, formacion_subjects)
        
        # Ejecutar el write original
        result = super(OpAdmissionInherit, self).write(vals)
        
        # Si se cambió el register_id, mover las calificaciones
        if 'register_id' in vals and vals.get('register_id'):
            new_register_id = vals['register_id']
            
            for admission in self:
                old_register_id = old_data.get(admission.id, {}).get('register_id')
                old_course_id = old_data.get(admission.id, {}).get('course_id')
                old_academic_year_id = old_data.get(admission.id, {}).get('academic_year_id')
                
                # Solo procesar si realmente cambió el register_id
                if old_register_id and old_register_id != new_register_id:
                    student_id = admission.student_id.id
                    student_name = admission.student_id.name
                    
                    _logger.info("")
                    _logger.info("="*70)
                    _logger.info("[CAMBIO ADMISION] Detectado cambio de register_id")
                    _logger.info("[CAMBIO ADMISION] Alumno: %s (ID: %s)" % (student_name, student_id))
                    _logger.info("[CAMBIO ADMISION] De registro %s a %s" % (old_register_id, new_register_id))
                    
                    # Obtener el mapeo del contexto (si existe)
                    subject_mapping = self.env.context.get('formacion_laboral_mapping', {})
                    if subject_mapping:
                        _logger.info("[CAMBIO ADMISION] Mapeo de formaciones laborales activo: %s mapeos" % len(subject_mapping))
                    
                    # Obtener información del nuevo registro
                    new_register = self.env['op.admission.register'].browse(new_register_id)
                    new_course_id = new_register.course_id.id if new_register.course_id else False
                    new_academic_year_id = new_register.academic_years_id.id if new_register.academic_years_id else False
                    
                    # CRÍTICO: Solo validar el NIVEL (ignorar año académico)
                    # Esto permite mover entre MATUTINO/VESPERTINO del mismo semestre
                    same_context = (
                        old_course_id and new_course_id and 
                        old_course_id == new_course_id
                    )
                    
                    _logger.info("[CAMBIO ADMISION] Nivel anterior: %s | Nivel nuevo: %s" % (old_course_id, new_course_id))
                    _logger.info("[CAMBIO ADMISION] Año anterior: %s | Año nuevo: %s" % (old_academic_year_id, new_academic_year_id))
                    _logger.info("[CAMBIO ADMISION] Mismo contexto (MISMO NIVEL, año puede variar): %s" % same_context)
                    
                    # ============================================================
                    # 1. MOVER/ELIMINAR EVALUACIONES (op.evaluation)
                    # ============================================================
                    
                    evaluations = self.env['op.evaluation'].search([
                        ('student_id', '=', student_id),
                        ('admission_register_id', '=', old_register_id)
                    ])
                    
                    _logger.info("[CAMBIO ADMISION] Evaluaciones encontradas: %s" % len(evaluations))
                    
                    if same_context:
                        # MISMO CONTEXTO: Mover evaluaciones
                        if evaluations:
                            evaluations.write({'admission_register_id': new_register_id})
                            _logger.info("[CAMBIO ADMISION] Movidas %s evaluaciones" % len(evaluations))
                    else:
                        # DIFERENTE CONTEXTO: Eliminar evaluaciones anteriores
                        if evaluations:
                            evaluations.unlink()
                            _logger.info("[CAMBIO ADMISION] Eliminadas %s evaluaciones (diferente contexto)" % len(evaluations))
                    
                    # ============================================================
                    # 2. MOVER/ELIMINAR STUDENT GRADES (TODOS LOS PARCIALES)
                    # ============================================================
                    
                    student_grades = self.env['op.student.grades'].search([
                        ('student_id', '=', student_id),
                        ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id)
                    ])
                    
                    _logger.info("[CAMBIO ADMISION] Student grades encontradas: %s" % len(student_grades))
                    
                    if same_context:
                        # MISMO CONTEXTO: Mover calificaciones respetando parciales
                        if student_grades:
                            moved_count = 0
                            not_found_count = 0
                            mapped_count = 0
                            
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
                                    _logger.info("[CAMBIO ADMISION]   🔀 MAPEO: %s → %s | Schedule: %s" % (
                                        old_subject_name,
                                        target_subject_name,
                                        old_schedule_name
                                    ))
                                    mapped_count += 1
                                else:
                                    _logger.info("[CAMBIO ADMISION]   Buscando: %s | Materia: %s" % (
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
                                    _logger.info("[CAMBIO ADMISION]     → Encontrada con profesor: %s" % new_professor_name)
                                    
                                    # Verificar si ya existe
                                    existing = self.env['op.student.grades'].search([
                                        ('student_id', '=', student_id),
                                        ('evaluation_to_faculties_id', '=', new_faculty_eval.id)
                                    ], limit=1)
                                    
                                    if existing:
                                        existing.write({'grade': grade.grade})
                                        grade.unlink()
                                        _logger.info("[CAMBIO ADMISION]   ✓ Actualizada (ya existía) | Calificación: %s" % grade.grade)
                                    else:
                                        grade.write({'evaluation_to_faculties_id': new_faculty_eval.id})
                                        _logger.info("[CAMBIO ADMISION]   ✓ Movida correctamente | Calificación: %s" % grade.grade)
                                    moved_count += 1
                                else:
                                    _logger.warning("[CAMBIO ADMISION]   ✗ No existe en destino (eliminada) | Materia: %s | Schedule: %s" % (old_subject_name, old_schedule_name))
                                    grade.unlink()
                                    not_found_count += 1
                            
                            _logger.info("[CAMBIO ADMISION] Parciales encontrados: %s" % ', '.join(sorted(schedules_found)))
                            _logger.info("[CAMBIO ADMISION] Movidas: %s | Mapeadas: %s | No encontradas: %s" % (moved_count, mapped_count, not_found_count))
                    else:
                        # DIFERENTE CONTEXTO: Eliminar y crear vacías
                        if student_grades:
                            student_grades.unlink()
                            _logger.info("[CAMBIO ADMISION] Eliminadas %s calificaciones (diferente contexto)" % len(student_grades))
                        
                        # Crear líneas vacías
                        new_faculty_evals = self.env['op.evaluation.to.faculties'].search([
                            ('admission_register_id', '=', new_register_id)
                        ])
                        
                        created_count = 0
                        for faculty_eval in new_faculty_evals:
                            existing = self.env['op.student.grades'].search([
                                ('student_id', '=', student_id),
                                ('evaluation_to_faculties_id', '=', faculty_eval.id)
                            ], limit=1)
                            
                            if not existing:
                                self.env['op.student.grades'].create({
                                    'student_id': student_id,
                                    'evaluation_to_faculties_id': faculty_eval.id,
                                    'grade': 0
                                })
                                created_count += 1
                        
                        _logger.info("[CAMBIO ADMISION] Creadas %s lineas vacias" % created_count)
                    
                    _logger.info("[CAMBIO ADMISION] Proceso completado")
                    _logger.info("="*70)
        
        return result

    def _detect_formacion_laboral_hook(self, admission, old_register_id):
        """
        Detecta si el alumno tiene calificaciones en formaciones laborales
        """
        student_id = admission.student_id.id
        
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

    def _open_mapping_wizard_hook(self, admission, old_register_id, new_register_id, formacion_subjects):
        """
        Abre el wizard de mapeo de formaciones laborales desde el hook
        """
        # Crear el wizard
        mapping_wizard = self.env['formacion.laboral.mapping.wizard'].create({
            'admission_id': admission.id,
            'old_register_id': old_register_id,
            'new_register_id': new_register_id,
            'is_from_merge': False,
            'merge_wizard_id': False
        })
        
        # Crear las líneas de mapeo
        for item in formacion_subjects:
            # Buscar una formación laboral por defecto en el destino
            default_subject = self.env['op.evaluation.to.faculties'].search([
                ('admission_register_id', '=', new_register_id),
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