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

    def enroll_student(self):
        import logging
        _logger = logging.getLogger(__name__)
        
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
            # NUEVO: MOVER CALIFICACIONES (del wizard de fusión)
            # ============================================================
            
            # Buscar si hubo un cambio de registro (viene de cancelar)
            # Buscar el último course_detail para determinar el registro anterior
            course_details = record.student_id.course_detail_ids.sorted(key=lambda r: r.id, reverse=True)
            
            # Determinar registro anterior (si existe)
            old_register_id = False
            if len(course_details) > 1:
                # Si hay más de un course_detail, buscar admisiones anteriores
                old_admissions = self.env['op.admission'].search([
                    ('student_id', '=', student_id),
                    ('register_id', '!=', record.register_id.id),
                    ('state', 'in', ['cancel', 'done'])
                ], order='id desc', limit=1)
                
                if old_admissions:
                    old_register_id = old_admissions[0].register_id.id
                    
                    _logger.info("")
                    _logger.info("="*70)
                    _logger.info("[ENROLL] Detectado cambio de registro para: %s" % record.student_id.name)
                    _logger.info("[ENROLL] De registro %s a %s" % (old_register_id, record.register_id.id))
                    
                    # Obtener información del registro origen
                    old_register = old_admissions[0].register_id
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
                            
                            # Agrupar por schedule name para ver qué parciales tiene
                            schedules_found = set()
                            
                            for grade in student_grades:
                                old_faculty = grade.evaluation_to_faculties_id
                                old_schedule_name = old_faculty.evaluation_schedule_id.name
                                old_subject_id = old_faculty.subject_id.id
                                old_subject_name = old_faculty.subject_id.name
                                
                                schedules_found.add(old_schedule_name)
                                
                                _logger.info("[ENROLL]   Buscando: %s | Materia: %s" % (
                                    old_schedule_name,
                                    old_subject_name
                                ))
                                
                                # CRÍTICO: Buscar la evaluación SOLO por materia + schedule
                                # IGNORAR el profesor (puede ser diferente en el nuevo grupo)
                                new_faculty_eval = self.env['op.evaluation.to.faculties'].search([
                                    ('admission_register_id', '=', record.register_id.id),
                                    ('subject_id', '=', old_subject_id),
                                    ('evaluation_schedule_id.name', '=', old_schedule_name)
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
                            
                            _logger.info("[ENROLL] Parciales/Final encontrados: %s" % ', '.join(sorted(schedules_found)))
                            _logger.info("[ENROLL] Movidas: %s | No encontradas: %s" % (moved_count, not_found_count))
                    else:
                        # DIFERENTE CONTEXTO: Eliminar calificaciones del contexto anterior
                        if student_grades:
                            student_grades.unlink()
                            _logger.info("[ENROLL] Eliminadas %s calificaciones (diferente contexto)" % len(student_grades))
                        
                        # CREAR LÍNEAS VACÍAS EN EL NUEVO CONTEXTO
                        new_faculty_evals = self.env['op.evaluation.to.faculties'].search([
                            ('admission_register_id', '=', record.register_id.id)
                        ])
                        
                        _logger.info("[ENROLL] Evaluaciones en nuevo registro: %s" % len(new_faculty_evals))
                        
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
                        
                        _logger.info("[ENROLL] Creadas %s lineas vacias en nuevo contexto" % created_count)
                    
                    _logger.info("="*70)
            
            # ============================================================
            # PARTE ORIGINAL: CREAR FACTURAS (SOLO PARA LAS NO PAGADAS)
            # ============================================================
            
            # CRÍTICO: Verificar si ya existen fees_detail con facturas pagadas
            existing_fees = record.student_id.fees_detail_ids.filtered(
                lambda f: f.invoice_id and f.invoice_id.payment_state == 'paid'
            )
            
            _logger.info("[INSCRIBIR] Student ID: %s | Fees existentes pagados: %s", 
                        student_id, len(existing_fees))
            
            if record.fees_term_id.fees_terms in ['fixed_days', 'fixed_date']:
                val = []
                product_id = record.register_id.product_id.id
                
                if not record.register_id.diplomado_recursivo:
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
                            'product_id': product_id,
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
                            'product_id': product_id,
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