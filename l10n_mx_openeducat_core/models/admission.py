# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenEduCat Inc
#    Copyright (C) 2009-TODAY OpenEduCat Inc(<http://www.openeducat.org>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.
#
#    You should have received a copy of the GNU Lesser General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#ESTOESUNAPRUEBA
##############################################################################

from datetime import datetime

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class OpAdmission(models.Model):
    _inherit = 'op.admission'
    
    # Variable de clase para guardar temporalmente el registro anterior
    # Diccionario: {admission_id: old_register_id}
    _temp_previous_registers = {}

    def write(self, vals):
        """
        Override write para detectar cambios en register_id y guardar el registro anterior.
        Esto es necesario para el wizard de formaciones laborales.
        """
        import logging
        _logger = logging.getLogger(__name__)
        
        # Si se está cambiando el register_id, guardar el valor anterior
        if 'register_id' in vals:
            for record in self:
                if record.register_id and record.register_id.id != vals['register_id']:
                    old_reg_id = record.register_id.id
                    _logger.info("[WRITE] Detectado cambio de registro: %s → %s (Admisión: %s)" % (
                        old_reg_id, 
                        vals['register_id'],
                        record.application_number
                    ))
                    
                    # Guardar en variable de clase
                    OpAdmission._temp_previous_registers[record.id] = old_reg_id
                    _logger.info("[WRITE] Guardado en caché: admission_id=%s, old_register_id=%s" % (record.id, old_reg_id))
        
        # Ejecutar el write original
        result = super(OpAdmission, self).write(vals)
        
        return result

    def enroll_student(self, skip_fees=False):
        import logging
        _logger = logging.getLogger(__name__)
        
        # ✅ CRÍTICO: Asegurar que solo procesamos UN registro a la vez
        self.ensure_one()
        
        for record in self:
            if record.register_id.max_count:
                total_admission = self.env['op.admission'].search_count(
                    [('register_id', '=', record.register_id.id),
                     ('state', '=', 'done')])
                if not total_admission < record.register_id.max_count:
                    msg = 'Max Admission In Admission Register :- (%s)' % (
                        record.register_id.max_count)
                    raise ValidationError(_(msg))
            
            if not record.student_id:
                vals = record.get_student_vals()
                record.partner_id = vals.get('partner_id')
                record.student_id = student_id = self.env[
                    'op.student'].create(vals).id
                record.student_id.write({'gr_no': 'A' + str(record.application_number[2:])})
            else:
                student_id = record.student_id.id
                if not record.student_id.gr_no:
                    record.student_id.write({'gr_no': 'A' + str(record.application_number[2:])})
                record.student_id.write({
                    'course_detail_ids': [[0, False, {
                        'course_id':
                            record.course_id and record.course_id.id or False,
                        'batch_id':
                            record.batch_id and record.batch_id.id or False,
                        'fees_term_id': record.fees_term_id.id,
                        'fees_start_date': record.fees_start_date,
                    }]],
                })
            
            # ============================================================
            # MOVER CALIFICACIONES (con detección de formaciones laborales)
            # ============================================================
            
            # Buscar si hubo un cambio de registro
            course_details = record.student_id.course_detail_ids.sorted(key=lambda r: r.id, reverse=True)
            
            # Determinar registro anterior (si existe)
            old_register_id = False
            
            # ✅ PRIORIDAD 1: Si viene del write() con cambio de registro, usar ese
            if record.id in OpAdmission._temp_previous_registers:
                old_register_id = OpAdmission._temp_previous_registers[record.id]
                _logger.info("[ENROLL] Usando registro anterior de caché (cambio manual): %s" % old_register_id)
                # NO limpiar la caché aquí - se limpiará después de mover las calificaciones
            
            # ✅ PRIORIDAD 2: Buscar en course_details si hay más de uno
            elif len(course_details) > 1:
                # Si hay más de un course_detail, buscar admisiones anteriores
                old_admissions = self.env['op.admission'].search([
                    ('student_id', '=', student_id),
                    ('register_id', '!=', record.register_id.id),
                    ('state', 'in', ['cancel', 'done'])
                ], order='id desc', limit=1)
                
                if old_admissions:
                    old_register_id = old_admissions[0].register_id.id
                    _logger.info("[ENROLL] Usando registro anterior de admisiones previas: %s" % old_register_id)
            
            if old_register_id:
                    
                    # ============================================================
                    # ✅ NUEVO: DETECTAR FORMACIONES LABORALES ANTES DE MOVER
                    # ============================================================
                    
                    if not self.env.context.get('formacion_laboral_mapping'):
                        _logger.info("[ENROLL CHECK] Verificando formaciones laborales...")
                        
                        formacion_grades = self.env['op.student.grades'].search([
                            ('student_id', '=', student_id),
                            ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id),
                            ('evaluation_to_faculties_id.subject_id.name', 'ilike', 'FORMACION LABORAL BASICO')
                        ])
                        
                        _logger.info("[ENROLL CHECK] Formaciones encontradas: %s" % len(formacion_grades))
                        
                        if formacion_grades:
                            # Agrupar por subject + schedule
                            formacion_dict = {}
                            for grade in formacion_grades:
                                subject = grade.evaluation_to_faculties_id.subject_id
                                schedule = grade.evaluation_to_faculties_id.evaluation_schedule_id
                                
                                key = (subject.id, schedule.id)
                                if key not in formacion_dict:
                                    formacion_dict[key] = {
                                        'subject': subject,
                                        'schedule': schedule
                                    }
                                    _logger.info("[ENROLL CHECK] - %s (%s)" % (subject.name, schedule.name))
                            
                            formacion_subjects = list(formacion_dict.values())
                            
                            _logger.info("[ENROLL CHECK] ✅ Abriendo wizard para %s formaciones" % len(formacion_subjects))
                            
                            # Crear wizard de mapeo
                            mapping_wizard = self.env['formacion.laboral.mapping.wizard'].create({
                                'admission_id': record.id,
                                'old_register_id': old_register_id,
                                'new_register_id': record.register_id.id,
                                'is_from_merge': False,
                                'merge_wizard_id': False
                            })
                            
                            # Crear líneas del wizard
                            for item in formacion_subjects:
                                subject = item['subject']
                                schedule = item['schedule']
                                
                                # Crear la línea (el wizard calculará available_subject_ids automáticamente)
                                line = self.env['formacion.laboral.mapping.line'].create({
                                    'wizard_id': mapping_wizard.id,
                                    'old_subject_id': subject.id,
                                    'schedule_name': schedule.name
                                })
                                
                                _logger.info("[ENROLL CHECK]   Línea creada: %s (%s) → %s" % (
                                    subject.name,
                                    schedule.name,
                                    line.new_subject_id.name if line.new_subject_id else "Sin auto-selección"
                                ))
                            
                            # Retornar acción del wizard
                            return {
                                'type': 'ir.actions.act_window',
                                'name': 'Mapear Formaciones Laborales',
                                'res_model': 'formacion.laboral.mapping.wizard',
                                'res_id': mapping_wizard.id,
                                'view_mode': 'form',
                                'target': 'new',
                                'context': dict(self.env.context, from_enroll=True)
                            }
                    
                    # Si llegamos aquí, no hay formaciones laborales O ya se mapearon
                    # Continuar con el movimiento normal
                    
                    _logger.info("")
                    _logger.info("="*70)
                    _logger.info("[ENROLL] Detectado cambio de registro para: %s" % record.student_id.name)
                    _logger.info("[ENROLL] De registro %s a %s" % (old_register_id, record.register_id.id))
                    
                    # Obtener información del registro origen usando el ID directamente
                    old_register = self.env['op.admission.register'].browse(old_register_id)
                    old_course_id = old_register.course_id.id if old_register.course_id else False
                    old_academic_year_id = old_register.academic_years_id.id if old_register.academic_years_id else False
                    
                    # Obtener información del registro destino
                    new_course_id = record.register_id.course_id.id if record.register_id.course_id else False
                    new_academic_year_id = record.register_id.academic_years_id.id if record.register_id.academic_years_id else False
                    
                    # Determinar si es el mismo contexto
                    # SOLO se considera mismo contexto si es el MISMO NIVEL
                    # NO importa si el año académico es diferente (MATUTINO vs VESPERTINO)
                    same_context = (
                        old_course_id and new_course_id and 
                        old_course_id == new_course_id
                    )
                    
                    _logger.info("[ENROLL] Nivel anterior: %s | Nivel nuevo: %s" % (old_course_id, new_course_id))
                    _logger.info("[ENROLL] Año anterior: %s | Año nuevo: %s" % (old_academic_year_id, new_academic_year_id))
                    _logger.info("[ENROLL] Mismo contexto (nivel + año): %s" % same_context)
                    
                    # ✅ NUEVO: Obtener mapeo del contexto (si existe)
                    subject_mapping = self.env.context.get('formacion_laboral_mapping', {})
                    if subject_mapping:
                        _logger.info("[ENROLL] ✅ Mapeo de formaciones activo: %s mapeos" % len(subject_mapping))
                    
                    # ============================================================
                    # 1. MOVER/ELIMINAR EVALUACIONES (op.evaluation)
                    # ============================================================
                    
                    evaluations = self.env['op.evaluation'].search([
                        ('student_id', '=', student_id),
                        ('admission_register_id', '=', old_register_id)
                    ])
                    
                    _logger.info("[ENROLL] Evaluaciones encontradas: %s" % len(evaluations))
                    
                    if same_context:
                        # MISMO CONTEXTO: Mover evaluaciones
                        if evaluations:
                            evaluations.write({'admission_register_id': record.register_id.id})
                            _logger.info("[ENROLL] Movidas %s evaluaciones (mismo contexto)" % len(evaluations))
                    else:
                        # DIFERENTE CONTEXTO: Eliminar evaluaciones anteriores
                        if evaluations:
                            evaluations.unlink()
                            _logger.info("[ENROLL] Eliminadas %s evaluaciones (diferente contexto)" % len(evaluations))
                    
                    # ============================================================
                    # 2. MOVER/ELIMINAR STUDENT GRADES (TODOS LOS PARCIALES + FINAL)
                    # ============================================================
                    
                    # Buscar TODAS las líneas de calificaciones del alumno en el registro anterior
                    student_grades = self.env['op.student.grades'].search([
                        ('student_id', '=', student_id),
                        ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id)
                    ])
                    
                    _logger.info("[ENROLL] Student grades encontradas (todos los parciales + final): %s" % len(student_grades))
                    
                    if same_context:
                        # MISMO CONTEXTO: Mover calificaciones respetando el mismo parcial
                        if student_grades:
                            moved_count = 0
                            not_found_count = 0
                            mapped_count = 0  # ✅ NUEVO: Contador de formaciones mapeadas
                            
                            # Agrupar por schedule name para ver qué parciales tiene
                            schedules_found = set()
                            
                            for grade in student_grades:
                                old_faculty = grade.evaluation_to_faculties_id
                                old_schedule_name = old_faculty.evaluation_schedule_id.name
                                old_schedule_id = old_faculty.evaluation_schedule_id.id  # ✅ NUEVO
                                old_subject_id = old_faculty.subject_id.id
                                old_subject_name = old_faculty.subject_id.name
                                
                                schedules_found.add(old_schedule_name)
                                
                                # ✅ CRÍTICO: Verificar si hay mapeo para esta materia (IGUAL QUE MERGE)
                                target_subject_id = subject_mapping.get(old_subject_id, old_subject_id)
                                
                                if target_subject_id != old_subject_id:
                                    target_subject_name = self.env['op.subject'].browse(target_subject_id).name
                                    _logger.info("[ENROLL]   🔀 MAPEO: %s → %s | Schedule: %s" % (
                                        old_subject_name,
                                        target_subject_name,
                                        old_schedule_name
                                    ))
                                    mapped_count += 1
                                else:
                                    _logger.info("[ENROLL]   Buscando: %s | Materia: %s" % (
                                        old_schedule_name,
                                        old_subject_name
                                    ))
                                
                                # CRÍTICO: Extraer solo el tipo de evaluación (antes del /)
                                # Ejemplo: "PARCIAL 1 SEMESTRAL/INGLES V" → "PARCIAL 1 SEMESTRAL"
                                # IGUAL QUE EL MERGE
                                schedule_parts = old_schedule_name.split('/')
                                schedule_type = schedule_parts[0].strip() if schedule_parts else old_schedule_name
                                
                                # Remover sufijos de turno del tipo de evaluación
                                for suffix in [' MAT', ' VES', ' MATUTINO', ' VESPERTINO']:
                                    if schedule_type.endswith(suffix):
                                        schedule_type = schedule_type.replace(suffix, '').strip()
                                        break
                                
                                _logger.info("[ENROLL]     Buscando por tipo: '%s' + Materia ID: %s" % (schedule_type, target_subject_id))
                                
                                # Buscar por materia + tipo de evaluación (ignorando la parte después del /)
                                # IGUAL QUE EL MERGE
                                new_faculty_eval = self.env['op.evaluation.to.faculties'].search([
                                    ('admission_register_id', '=', record.register_id.id),
                                    ('subject_id', '=', target_subject_id),
                                    ('evaluation_schedule_id.name', '=ilike', schedule_type + '%')  # ✅ LIKE, no =
                                ], limit=1)
                                
                                if new_faculty_eval:
                                    new_professor_name = new_faculty_eval.faculty_id.name if new_faculty_eval.faculty_id else "Sin profesor"
                                    _logger.info("[ENROLL]     → Encontrada con profesor: %s" % new_professor_name)
                                    
                                    # Verificar si ya existe el alumno en la nueva evaluación
                                    existing = self.env['op.student.grades'].search([
                                        ('student_id', '=', student_id),
                                        ('evaluation_to_faculties_id', '=', new_faculty_eval.id)
                                    ], limit=1)
                                    
                                    if existing:
                                        # Si ya existe, actualizar la calificación
                                        existing.write({'grade': grade.grade})
                                        grade.unlink()
                                        _logger.info("[ENROLL]   ✓ Actualizada (ya existía) | Calificación: %s" % grade.grade)
                                    else:
                                        # Si no existe, mover la línea
                                        grade.write({'evaluation_to_faculties_id': new_faculty_eval.id})
                                        _logger.info("[ENROLL]   ✓ Movida correctamente | Calificación: %s" % grade.grade)
                                    moved_count += 1
                                else:
                                    # Si no existe la evaluación en el nuevo registro, eliminar la línea
                                    _logger.warning("[ENROLL]   ✗ No existe en destino (eliminada) | Materia: %s | Schedule: %s" % (old_subject_name, old_schedule_name))
                                    grade.unlink()
                                    not_found_count += 1
                            
                            _logger.info("[ENROLL] Parciales: %s" % ', '.join(sorted(schedules_found)))
                            _logger.info("[ENROLL] Movidas: %s | Mapeadas: %s | No encontradas: %s" % (moved_count, mapped_count, not_found_count))  # ✅ NUEVO
                    else:
                        # DIFERENTE CONTEXTO: Eliminar todas las calificaciones anteriores
                        if student_grades:
                            student_grades.unlink()
                            _logger.info("[ENROLL] Eliminadas %s calificaciones (diferente contexto)" % len(student_grades))
                        
                        # Buscar todas las evaluaciones del nuevo registro
                        new_faculty_evals = self.env['op.evaluation.to.faculties'].search([
                            ('admission_register_id', '=', record.register_id.id)
                        ])
                        
                        _logger.info("[ENROLL] Evaluaciones en nuevo registro: %s" % len(new_faculty_evals))
                        
                        # Crear líneas de calificación vacías para TODAS las evaluaciones del nuevo registro
                        created_count = 0
                        for faculty_eval in new_faculty_evals:
                            # Verificar si ya existe una línea para este alumno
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
                        
                        _logger.info("[ENROLL] Creadas %s lineas vacias en nuevo contexto" % created_count)
                    
                    _logger.info("="*70)
                    
                    # ✅ Limpiar la caché después de mover las calificaciones exitosamente
                    if record.id in OpAdmission._temp_previous_registers:
                        del OpAdmission._temp_previous_registers[record.id]
                        _logger.info("[ENROLL] Limpiada caché de registro anterior")
            
            # ============================================================
            # CONTINUAR CON EL RESTO: CREAR FEES Y FACTURAS
            # ============================================================
            
            # ✅ NUEVO: Si skip_fees=True, saltar toda la lógica de fees
            if skip_fees:
                _logger.info("[INSCRIBIR] skip_fees=True, saltando creación de fees")
                # Solo actualizar el estado de la admisión
                record.write({
                    'nbr': 1,
                    'state': 'done',
                    'admission_date': fields.Date.today(),
                    'student_id': student_id,
                    'is_student': True,
                })
                return True
            
            # Buscar los fees ya existentes que están pagados
            existing_fees = record.student_id.fees_detail_ids.filtered(
                lambda f: f.invoice_id.payment_state == 'paid'
            )
            
            _logger.info("[INSCRIBIR] Student ID: %s | Fees existentes pagados: %s" % (
                student_id,
                len(existing_fees)
            ))
            
            # Validar que haya fees_term_id
            if record.fees_term_id:
                val = []
                # ✅ CRÍTICO: Obtener el producto del registro de admisión (IGUAL QUE ANTES)
                product_id = record.register_id.product_id if record.register_id.product_id else False
                
                if not product_id:
                    # Si el registro no tiene producto, intentar buscar el genérico
                    try:
                        product_id = self.env.ref('openeducat_core.product_product_product_form_fees')
                    except ValueError:
                        _logger.warning("[INSCRIBIR] No hay producto en register_id ni referencia genérica")
                        product_id = False
                
                _logger.info("[INSCRIBIR] Producto ID: %s" % (product_id.id if product_id else 'None'))
                
                # Si NO tiene fees, crear todos los fees del término
                if not record.student_id.fees_detail_ids:
                    for line in record.fees_term_id.line_ids:
                        no_days = line.due_days
                        per_amount = line.value
                        amount = round(((per_amount * record.fees) / 100), 0)
                        dict_val = {
                            'fees_line_id': line.id,
                            'amount': amount,
                            'fees_factor': per_amount,
                            'product_id': product_id.id if product_id else False,
                            'discount': record.discount or record.fees_term_id.discount,
                            'state': 'draft',
                            'course_id': record.course_id and record.course_id.id or False,
                            'batch_id': record.batch_id and record.batch_id.id or False,
                            'admission_register_id': record.register_id and record.register_id.id or False,
                        }
                        if line.due_date:
                            date = line.due_date
                            dict_val.update({
                                'date': date
                            })
                        elif self.fees_start_date:
                            date = self.fees_start_date + relativedelta(
                                days=no_days)
                            dict_val.update({
                                'date': date,
                            })
                        else:
                            date_now = (datetime.today() + relativedelta(
                                days=no_days)).date()
                            dict_val.update({
                                'date': date_now,
                            })
                        if dict_val['date'] != '':
                            val.append([0, False, dict_val])
                            _logger.info("[INSCRIBIR] ✓ Fee NUEVO creado: Línea ID %s | Monto: %s", 
                                       line.id, amount)
                else:
                    for line in record.fees_term_id.line_ids:
                        # Verificar si ya existe un fee_detail pagado para esta línea
                        fee_existente = existing_fees.filtered(
                            lambda f: f.fees_line_id.id == line.id and 
                            f.invoice_id.payment_state == 'paid'
                        )
                        
                        if fee_existente:
                            _logger.info("[INSCRIBIR] ✓ Fee YA PAGADO, no se crea: Línea ID %s", line.id)
                            continue  # Saltar esta línea, ya está pagada
                        
                        no_days = line.due_days
                        per_amount = line.value
                        amount = round(((per_amount * record.fees) / 100), 0)
                        dict_val = {
                            'fees_line_id': line.id,
                            'amount': amount,
                            'fees_factor': per_amount,
                            'product_id': product_id.id,
                            'discount': record.discount or record.fees_term_id.discount,
                            'state': 'draft',
                            'course_id': record.course_id and record.course_id.id or False,
                            'batch_id': record.batch_id and record.batch_id.id or False,
                            'admission_register_id': record.register_id and record.register_id.id or False,
                        }
                        if line.due_date:
                            date = line.due_date
                            if date.day != 15:
                                date = fields.Date().from_string(str(date.year) + '-' + str(date.month) + '-15')
                            dict_val.update({
                                'date': date
                            })
                        elif self.fees_start_date:
                            date = self.fees_start_date + relativedelta(
                                days=no_days)
                            if date.day != 15:
                                date = fields.Date().from_string(str(date.year) + '-' + str(date.month) + '-15')
                            dict_val.update({
                                'date': date,
                            })
                        else:
                            date_now = (datetime.today() + relativedelta(
                                days=no_days)).date()
                            if date_now.day != 15:
                                date_now = fields.Date().from_string(str(date_now.year) + '-' + str(date_now.month) + '-15')
                            dict_val.update({
                                'date': date_now,
                            })
                        if dict_val['date'] != '':
                            val.append([0, False, dict_val])
                            _logger.info("[INSCRIBIR] ✓ Fee NUEVO creado: Línea ID %s | Monto: %s", 
                                       line.id, amount)
                
                # Solo escribir fees_detail si hay nuevos fees por crear
                if val:
                    record.student_id.write({
                        'fees_detail_ids': val
                    })
                    _logger.info("[INSCRIBIR] Total fees NUEVOS creados: %s", len(val))
                else:
                    _logger.info("[INSCRIBIR] No se crearon fees nuevos (todos ya están pagados)")

                # Crear facturas SOLO para fees en estado 'draft' (los nuevos)
                fees_sin_factura = record.student_id.fees_detail_ids.filtered(
                    lambda f: f.state == 'draft'
                )
                
                _logger.info("[INSCRIBIR] Fees sin factura (para crear): %s", len(fees_sin_factura))
                
                for fees_detail in fees_sin_factura:
                    fees_detail.get_invoice()
                    gr_no = record.student_id.gr_no
                    if not record.student_id.gr_no:
                        gr_no = 'A' + str(record.application_number[2:])
                    invoice_name = ''
                    for iname in fees_detail.invoice_id.name:
                        if iname in ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']:
                            invoice_name += iname
                    reference1 = str(gr_no)[1:] + invoice_name[4:]

                    # FUNCION PARA AGREGAR DIGITO VERIFICADOR MODULO 97
                    def calcular_digitos_verificadores_modificada(reference1):
                        suma_sucursal = 303
                        suma_cuenta = 654
                        ponderadores = [37, 31, 29, 23, 19, 17, 13, 11, 7, 5, 3, 2, 1]
                        suma_referencia = sum(
                            int(digito) * ponderadores[i % len(ponderadores)]
                            for i, digito in enumerate(reference1[::-1])
                        )
                        suma_total = suma_sucursal + suma_cuenta + suma_referencia
                        parte_entera = suma_total // 97
                        producto = parte_entera * 97
                        residuo = suma_total - producto
                        digitos_verificadores = 99 - residuo
                        return f"{reference1}{digitos_verificadores:02d}"

                    # Calcula la referencia con el dígito verificador
                    reference = calcular_digitos_verificadores_modificada(reference1)

                    # Escribe la referencia en los detalles de pago
                    fees_detail.write({'before_payment_reference': reference})
                    fees_detail.invoice_id.write({'state': 'draft'})
                    fees_detail.invoice_id.write({'before_payment_reference': reference})
                    fees_detail.invoice_id.write({'state': 'posted'})
                    
                    _logger.info("[INSCRIBIR] ✓ Factura creada: %s | Referencia: %s", 
                               fees_detail.invoice_id.name, reference)

        record.write({
            'nbr': 1,
            'state': 'done',
            'admission_date': fields.Date.today(),
            'student_id': student_id,
            'is_student': True,
        })
        reg_id = self.env['op.subject.registration'].create({
            'student_id': student_id,
            'batch_id': record.batch_id.id,
            'course_id': record.course_id.id,
            'min_unit_load': record.course_id.min_unit_load or 0.0,
            'max_unit_load': record.course_id.max_unit_load or 0.0,
            'state': 'draft',
        })
        if not record.phone or not record.mobile:
            raise UserError(
                _('Please fill in the mobile number'))
        reg_id.get_subjects()