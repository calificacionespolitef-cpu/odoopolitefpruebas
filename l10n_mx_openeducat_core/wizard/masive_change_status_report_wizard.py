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

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class WizardMassiveChangeStatusReport(models.Model):
    _name = 'wizard.massive.change.status.report'
    _description = "Change Students Status"

    state = fields.Selection([('Al corriente', 'Activo'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva'),
                              ('Egresado', 'Egresado')], string='Filter State', default='Al corriente', required=True)
    amount_owed = fields.Float(string='Amount Owed')
    sign_amount_owed = fields.Selection([('>', '>'), ('<', '<')], string='Sign')
    failed_subjects = fields.Boolean(string='Failed Subjects', required=True, default=False)
    qty_failed_subjects = fields.Integer(string='Quantity Failed')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    destiny_status = fields.Selection([('Al corriente', 'Activo'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva'),
                              ('Egresado', 'Egresado')], string='Destiny State', default='Egresado', required=True)
    report_type = fields.Selection([('PDF', 'PDF'), ('Excel', 'Excel')], string='Report Type', default='Excel',
                                   required=True)
    observations = fields.Text(string='Observations')
    students_affected_ids = fields.One2many('op.change.status.students.affected', 'massive_change_status_id',
                                            string='Students Affected')
    apply_filters_var = fields.Boolean(string='Apply Filters')

    def generate_pdf(self, elements):
        data = {'state': self.state,
                'amount_owed': self.amount_owed,
                'sign_amount_owed': self.sign_amount_owed,
                'failed_subjects': self.failed_subjects,
                'academic_year_id': self.academic_year_id.id,
                'destiny_status': self.destiny_status,
                'observations': self.observations,
                'students': elements}

        return self.env.ref('l10n_mx_openeducat_core.action_report_massive_change_status').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self, elements):
        data = {'state': self.state,
                'amount_owed': self.amount_owed,
                'sign_amount_owed': self.sign_amount_owed,
                'failed_subjects': self.failed_subjects,
                'academic_year_id': self.academic_year_id.id,
                'destiny_status': self.destiny_status,
                'observations': self.observations,
                'students': elements}

        return self.env.ref('l10n_mx_openeducat_core.report_massive_change_status_xls').report_action(self, data=data)

    def action_do(self):
        # Aqui se hace el cambio de estado de los estudiantes que cumplan con los filtros.
        students_to_change = []
        students_data = []
        # students = self.env['op.student'].search([('state', '=', self.state),
        #                                           ('debt', self.sign_amount_owed, self.amount_owed)])
        # Buscar las asignaturas de la lista de cada estudiante y compararlas con el listado de notas creado,
        # Verificar si esta reprobado y mantenerlo en un arreglo de objetos
        num = 1
        # for student in students:
        for student in self.students_affected_ids:
            if self.academic_year_id:
                if len(student.student_id.op_evaluation_ids) > 0:
                    for evalua in student.student_id.op_evaluation_ids:
                        if evalua.academic_year_id.id == self.academic_year_id.id:
                            for subject in evalua.op_subject_evaluation_ids:
                                if subject.evaluation < 60:
                                    students_to_change.append(student.student_id)
                                    students_data.append({'no': num,
                                                          'grado': evalua.admission_register_ids.learning_levels_id.name,
                                                          'admision': evalua.admission_register_ids.name,
                                                          'matricula': student.student_id.gr_no,
                                                          'nombre': student.student_id.name,
                                                          'adeudo': student.student_id.debt,
                                                          'materias_reprobadas': subject.subject_id.name,
                                                          'telef': student.student_id.mobile,
                                                          'usuario': self.env.user.name,
                                                          'company': student.company_id.name})
                                    num += 1
                else:
                    students_to_change.append(student.student_id)
            else:
                students_to_change.append(student.student_id)

        # Recorrer el resultado de los filtros y cambiar el estado de cada uno de ellos.
        for stud in students_to_change:
            stud.write({'state': self.destiny_status,
                        'observations': self.observations})

        return True

    def action_report(self):
        # Aqui se hace el cambio de estado de los estudiantes que cumplan con los filtros.
        students_data = []
        # students = self.env['op.student'].search([('state', '=', self.state),
        #                                           ('debt', self.sign_amount_owed, self.amount_owed)])
        # Buscar las asignaturas de la lista de cada estudiante y compararlas con el listado de notas creado,
        # Verificar si esta reprobado y mantenerlo en un arreglo de objetos
        num = 1
        # for student in students:
        for student in self.students_affected_ids:
            if self.academic_year_id:
                for evalua in student.student_id.op_evaluation_ids:
                    if evalua.academic_year_id.id == self.academic_year_id.id:
                        for subject in evalua.op_subject_evaluation_ids:
                            if subject.evaluation < 60:
                                students_data.append({'no': num,
                                                      'grado': evalua.admission_register_ids.learning_levels_id.name,
                                                      'admision': evalua.admission_register_ids.name,
                                                      'matricula': student.student_id.gr_no or '',
                                                      'nombre': student.student_id.name,
                                                      'adeudo': student.student_id.debt,
                                                      'materias_reprobadas': subject.subject_id.name,
                                                      'telef': student.student_id.mobile,
                                                      'usuario': self.env.user.name,
                                                      'company': student.student_id.partner_id.name})
                                num += 1
            else:
                students_data.append({'no': num,
                                      'grado': '',
                                      'admision': '',
                                      'matricula': student.student_id.gr_no or '',
                                      'nombre': student.student_id.name,
                                      'adeudo': student.student_id.debt,
                                      'materias_reprobadas': '',
                                      'telef': student.student_id.mobile,
                                      'usuario': self.env.user.name,
                                      'company': student.student_id.partner_id.name})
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
                raise UserError(_('If you mark Failed Subject field you must indicate how many failed subjects is the down limit  '))
            elif not self.sign_amount_owed and self.amount_owed > 0.0:
                raise UserError(_('If you complete Amount owed field you must select a sign for comparison.'))
            else:
                return True

    @api.onchange('apply_filters_var')
    def _onchange_apply_filters_var(self):
        students_id = []
        if self.apply_filters_var:
            vals = []
            if self.validate_filters():
                students_state = self.env['op.student'].search([('state', '=', self.state)])
                students_owed = []
                if self.amount_owed and self.sign_amount_owed:
                    if self.sign_amount_owed == '<':
                        ids = []
                        for std in students_state:
                            if std.debt <= self.amount_owed:
                                if self.academic_year_id:
                                    admiss = self.env['op.admission.register'].search([
                                        ('academic_years_id', '=', self.academic_year_id.id)])
                                    for adm in admiss:
                                        for app in adm.admission_ids:
                                            if app.student_id.id == std.id:
                                                ids.append(std.id)
                        students_owed = self.env['op.student'].search([('id', 'in', ids)])

                    elif self.sign_amount_owed == '>':
                        ids = []
                        for std in students_state:
                            if std.debt >= self.amount_owed:
                                if self.academic_year_id:
                                    admiss = self.env['op.admission.register'].search([
                                        ('academic_years_id', '=', self.academic_year_id.id)])
                                    for adm in admiss:
                                        for app in adm.admission_ids:
                                            if app.student_id.id == std.id:
                                                ids.append(std.id)
                        students_owed = self.env['op.student'].search([('id', 'in', ids)])

                if self.failed_subjects and self.academic_year_id:
                    if len(students_owed) > 0:
                        for stud in students_owed:
                            counter = 0
                            for evalua in stud.op_evaluation_ids:
                                if evalua.academic_year_id.id == self.academic_year_id.id:
                                    for subject in evalua.op_subject_evaluation_ids:
                                        if subject.evaluation < 60:
                                            counter += 1
                                            if counter >= self.qty_failed_subjects:
                                                if stud.id not in students_id:
                                                    vals.append((0, 0, {'student_id': stud.id,
                                                                        'admission_id': evalua.admission_register_ids,
                                                                        'subject_id': subject.subject_id.id,
                                                                        'company_id': stud.partner_id.id}))
                                                    students_id.append(stud.id)
                    else:
                        for stud in students_state:
                            counter = 0
                            for evalua in stud.op_evaluation_ids:
                                if evalua.academic_year_id.id == self.academic_year_id.id:
                                    for subject in evalua.op_subject_evaluation_ids:
                                        if subject.evaluation < 60:
                                            counter += 1
                                            if counter >= self.qty_failed_subjects:
                                                if stud.id not in students_id:
                                                    vals.append((0, 0, {'student_id': stud.id,
                                                                        'admission_id': evalua.admission_register_ids,
                                                                        'subject_id': subject.subject_id.id,
                                                                        'company_id': stud.partner_id.id}))
                                                    students_id.append(stud.id)

                if len(vals) == 0 and self.amount_owed and self.sign_amount_owed:
                    for student in students_owed:
                        if student.id not in students_id:
                            vals.append((0, 0, {'student_id': student.id,
                                                'admission_id': False,
                                                'subject_id': False,
                                                'company_id': student.partner_id.id}))
                            students_id.append(student.id)

            self.students_affected_ids = [(5, 0, 0)]
            self.students_affected_ids = vals


class StudentsAffected(models.Model):
    _name = 'op.change.status.students.affected'

    student_id = fields.Many2one('op.student', string='Student')
    admission_id = fields.Many2many('op.admission.register', string='Admission')
    subject_id = fields.Many2one('op.subject', string='Subject')
    company_id = fields.Many2one('res.partner', string='Company')
    massive_change_status_id = fields.Many2one('wizard.massive.change.status.report')
