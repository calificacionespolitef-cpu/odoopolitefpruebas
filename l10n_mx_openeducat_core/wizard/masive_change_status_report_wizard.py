# -*- coding: utf-8 -*-
###############################################################################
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
#
###############################################################################

# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)


class WizardMassiveChangeStatusReport(models.Model):
    _name = 'wizard.massive.change.status.report'
    _description = "Change Students Status"

    state = fields.Selection([
        ('Al corriente', 'Activo'),
        ('Baja temporal', 'Baja temporal'),
        ('Baja definitiva', 'Baja definitiva'),
        ('Egresado', 'Egresado')], 
        string='Filter State', default='Al corriente', required=True)
    amount_owed = fields.Float(string='Amount Owed')
    sign_amount_owed = fields.Selection([('>', '>'), ('<', '<')], string='Sign')
    failed_subjects = fields.Boolean(string='Failed Subjects', required=True, default=False)
    qty_failed_subjects = fields.Integer(string='Quantity Failed')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    destiny_status = fields.Selection([
        ('Al corriente', 'Activo'),
        ('Baja temporal', 'Baja temporal'),
        ('Baja definitiva', 'Baja definitiva'),
        ('Egresado', 'Egresado')], 
        string='Destiny State', default='Egresado', required=True)
    report_type = fields.Selection([('PDF', 'PDF'), ('Excel', 'Excel')], string='Report Type', default='Excel', required=True)
    observations = fields.Text(string='Observations')
    students_affected_ids = fields.One2many(
        'op.change.status.students.affected', 'massive_change_status_id', string='Students Affected')
    apply_filters_var = fields.Boolean(string='Apply Filters')

    def generate_pdf(self, elements):
        data = {
            'state': self.state,
            'amount_owed': self.amount_owed,
            'sign_amount_owed': self.sign_amount_owed,
            'failed_subjects': self.failed_subjects,
            'academic_year_id': self.academic_year_id.id,
            'destiny_status': self.destiny_status,
            'observations': self.observations,
            'students': elements
        }
        return self.env.ref('l10n_mx_openeducat_core.action_report_massive_change_status').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self, elements):
        data = {
            'state': self.state,
            'amount_owed': self.amount_owed,
            'sign_amount_owed': self.sign_amount_owed,
            'failed_subjects': self.failed_subjects,
            'academic_year_id': self.academic_year_id.id,
            'destiny_status': self.destiny_status,
            'observations': self.observations,
            'students': elements
        }
        return self.env.ref('l10n_mx_openeducat_core.report_massive_change_status_xls').report_action(self, data=data)

    def action_do(self):
        students_to_change = []
        students_data = []
        num = 1
        for student in self.students_affected_ids:
            if self.academic_year_id:
                if len(student.student_id.op_evaluation_ids) > 0:
                    for evalua in student.student_id.op_evaluation_ids:
                        if evalua.academic_year_id.id == self.academic_year_id.id:
                            for subject in evalua.op_subject_evaluation_ids:
                                if subject.evaluation < 60:
                                    students_to_change.append(student.student_id)
                                    students_data.append({
                                        'no': num,
                                        'grado': evalua.admission_register_ids.learning_levels_id.name,
                                        'admision': evalua.admission_register_ids.name,
                                        'matricula': student.student_id.gr_no,
                                        'nombre': student.student_id.name,
                                        'adeudo': student.student_id.debt,
                                        'materias_reprobadas': subject.subject_id.name,
                                        'telef': student.student_id.mobile,
                                        'usuario': self.env.user.name,
                                        'company': student.company_id.name
                                    })
                                    num += 1
                else:
                    students_to_change.append(student.student_id)
            else:
                students_to_change.append(student.student_id)

        for stud in students_to_change:
            stud.write({'state': self.destiny_status,
                        'observations': self.observations})
        return True

    def action_report(self):
        students_data = []
        num = 1
        for student in self.students_affected_ids:
            if self.academic_year_id:
                for evalua in student.student_id.op_evaluation_ids:
                    if evalua.academic_year_id.id == self.academic_year_id.id:
                        for subject in evalua.op_subject_evaluation_ids:
                            if subject.evaluation < 60:
                                students_data.append({
                                    'no': num,
                                    'grado': evalua.admission_register_ids.learning_levels_id.name,
                                    'admision': evalua.admission_register_ids.name,
                                    'matricula': student.student_id.gr_no or '',
                                    'nombre': student.student_id.name,
                                    'adeudo': student.student_id.debt,
                                    'materias_reprobadas': subject.subject_id.name,
                                    'telef': student.student_id.mobile,
                                    'usuario': self.env.user.name,
                                    'company': student.student_id.partner_id.name
                                })
                                num += 1
            else:
                students_data.append({
                    'no': num,
                    'grado': '',
                    'admision': '',
                    'matricula': student.student_id.gr_no or '',
                    'nombre': student.student_id.name,
                    'adeudo': student.student_id.debt,
                    'materias_reprobadas': '',
                    'telef': student.student_id.mobile,
                    'usuario': self.env.user.name,
                    'company': student.student_id.partner_id.name
                })
                num += 1
        if self.report_type == 'PDF':
            return self.generate_pdf(students_data)
        elif self.report_type == 'Excel':
            return self.generate_excel(students_data)
        else:
            raise UserError(_('You must select at least one report type'))

    def validate_filters(self):
        if self.academic_year_id or self.sign_amount_owed:
            if self.failed_subjects and not self.academic_year_id:
                raise UserError(_('If you mark Failed Subject field you must select an Academic Year.'))
            elif self.failed_subjects and not self.qty_failed_subjects:
                raise UserError(_('If you mark Failed Subject field you must indicate how many failed subjects is the down limit'))
            elif not self.sign_amount_owed and self.amount_owed > 0.0:
                raise UserError(_('If you complete Amount owed field you must select a sign for comparison.'))
            else:
                return True

    @api.onchange('apply_filters_var')
    def _onchange_apply_filters_var(self):
        vals = []

        if not self.apply_filters_var:
            return

        if not self.validate_filters():
            return

        # ============================================
        # 🔹 1. Buscar alumnos del año académico
        # ============================================
        admitted_ids = set()
        
        if self.academic_year_id:
            Admission = self.env['op.admission.register']

            # Detectar el nombre correcto del campo de año académico
            if 'academic_year_id' in Admission._fields:
                year_field = 'academic_year_id'
            elif 'academic_years_id' in Admission._fields:
                year_field = 'academic_years_id'
            else:
                raise UserError(_('No se encontró un campo de año académico en op.admission.register'))

            admissions = Admission.search([
                (year_field, '=', self.academic_year_id.id)
            ])

            # Extraer los estudiantes vinculados a esas admisiones
            for adm in admissions:
                if hasattr(adm, 'admission_ids') and adm.admission_ids:
                    for entrada in adm.admission_ids:
                        if entrada.student_id:
                            admitted_ids.add(entrada.student_id.id)
                elif hasattr(adm, 'student_id') and adm.student_id:
                    admitted_ids.add(adm.student_id.id)

        # ============================================
        # 🔹 2. Construcción del dominio base
        # ============================================
        domain = []

        # Filtro de año académico
        if admitted_ids:
            domain.append(('id', 'in', list(admitted_ids)))
        elif self.academic_year_id:
            # Si se seleccionó año académico pero no hay alumnos, no mostrar ninguno
            self.students_affected_ids = [(5, 0, 0)]
            return {
                'warning': {
                    'title': _('Sin resultados'),
                    'message': _('No se encontraron estudiantes para el año académico seleccionado.')
                }
            }

        # Filtro de estado
        if self.state:
            domain.append(('state', '=', self.state))

        # ============================================
        # 🔹 3. Buscar estudiantes base
        # ============================================
        _logger.info(f"🔍 Dominio base: {domain}")
        _logger.info(f"📋 Año académico: {self.academic_year_id.name if self.academic_year_id else 'Ninguno'}")
        _logger.info(f"📋 Estado filtrado: {self.state}")
        _logger.info(f"📋 Estudiantes del año académico: {len(admitted_ids)}")
        
        students_base = self.env['op.student'].search(domain)
        _logger.info(f"📊 Estudiantes encontrados (antes de filtrar deuda): {len(students_base)}")

        # ============================================
        # 🔹 4. FILTRAR MANUALMENTE por deuda (campo computed)
        # ============================================
        students_filtered = []
        count_included = 0
        count_excluded = 0
        
        # Verificar si el modelo tiene el método _compute_debt
        has_compute_method = hasattr(self.env['op.student'], '_compute_debt')
        
        # Determinar si se debe filtrar por deuda
        filter_by_debt = self.amount_owed and self.sign_amount_owed
        
        for stud in students_base:
            # Forzar cálculo del campo computed si el método existe
            if has_compute_method:
                try:
                    stud._compute_debt()
                except:
                    pass
            
            # Obtener el valor de deuda - intentar diferentes formas
            try:
                student_debt = float(stud.debt or 0.0)
            except:
                # Si debt no funciona, intentar con debit - credit
                try:
                    student_debt = float((stud.debit or 0.0) - (stud.credit or 0.0))
                except:
                    student_debt = 0.0
            
            # Log detallado solo para los primeros 5 estudiantes
            if count_included + count_excluded < 5:
                _logger.info(f"   👤 {stud.name} ({stud.gr_no})")
                _logger.info(f"      - Campo debt: {stud.debt}")
                _logger.info(f"      - Valor calculado: ${student_debt:,.2f}")
            
            # ============================================
            # 🔹 LÓGICA DE FILTRADO POR DEUDA
            # ============================================
            include_student = False
            
            if filter_by_debt:
                # Si hay filtro de monto configurado, aplicarlo
                if self.sign_amount_owed == '>':
                    include_student = student_debt > self.amount_owed
                elif self.sign_amount_owed == '<':
                    include_student = student_debt < self.amount_owed
            else:
                # Si NO hay filtro de monto, incluir a TODOS los estudiantes del año
                include_student = True
            
            # Solo agregar si cumple con la condición
            if include_student:
                students_filtered.append(stud)
                count_included += 1
                if count_included <= 3:  # Mostrar solo los primeros 3
                    _logger.info(f"   ✅ INCLUIDO: {stud.name} - Deuda: ${student_debt:,.2f}")
            else:
                count_excluded += 1
        
        _logger.info(f"")
        _logger.info(f"{'='*60}")
        _logger.info(f"📊 RESUMEN FINAL:")
        _logger.info(f"   Total estudiantes del año: {len(students_base)}")
        _logger.info(f"   Filtro aplicado: {self.sign_amount_owed} {self.amount_owed if filter_by_debt else 'SIN FILTRO'}")
        _logger.info(f"   ✅ Incluidos: {count_included}")
        _logger.info(f"   ❌ Excluidos: {count_excluded}")
        _logger.info(f"{'='*60}")

        # ============================================
        # 🔹 5. Cargar lista de resultados
        # ============================================
        for stud in students_filtered:
            vals.append((0, 0, {
                'student_id': stud.id,
                'admission_id': False,
                'subject_id': False,
                'company_id': stud.partner_id.id if stud.partner_id else False
            }))

        # Limpiar y actualizar
        self.students_affected_ids = [(5, 0, 0)]
        self.students_affected_ids = vals
        
        # Mensaje informativo
        if not vals:
            if filter_by_debt:
                message = _(f'De {len(students_base)} estudiantes encontrados, ninguno cumple con el filtro: deuda {self.sign_amount_owed} {self.amount_owed}.')
            else:
                message = _(f'No se encontraron estudiantes que cumplan los criterios seleccionados.')
            
            return {
                'warning': {
                    'title': _('Sin resultados'),
                    'message': message
                }
            }

class StudentsAffected(models.Model):
    _name = 'op.change.status.students.affected'

    student_id = fields.Many2one('op.student', string='Student')
    admission_id = fields.Many2many('op.admission.register', string='Admission')
    subject_id = fields.Many2one('op.subject', string='Subject')
    company_id = fields.Many2one('res.partner', string='Company')
    massive_change_status_id = fields.Many2one('wizard.massive.change.status.report')
