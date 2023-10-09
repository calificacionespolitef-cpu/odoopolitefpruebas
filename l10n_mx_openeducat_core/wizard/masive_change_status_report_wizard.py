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


class WizardMassiveChangeStatusReport(models.TransientModel):
    _name = 'wizard.massive.change.status.report'
    _description = "Change Students Status"

    state = fields.Selection([('Al corriente', 'Activo'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva'),
                              ('Egresado', 'Egresado')], string='Filter State', default='Al corriente', required=True)
    amount_owed = fields.Float(string='Amount Owed', required=True)
    sign_amount_owed = fields.Selection([('>', '>'), ('<', '<')], string='Sign', required=True)
    failed_subjects = fields.Boolean(string='Failed Subjects', required=True, default=True)
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    destiny_status = fields.Selection([('Al corriente', 'Activo'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva'),
                              ('Egresado', 'Egresado')], string='Destiny State', default='Egresado', required=True)
    report_type = fields.Selection([('PDF', 'PDF'), ('Excel', 'Excel')], string='Report Type', default='Excel', required=True)

    def generate_pdf(self, elements):
        data = {'state': self.state,
                'amount_owed': self.amount_owed,
                'sign_amount_owed': self.sign_amount_owed,
                'failed_subjects': self.failed_subjects,
                'academic_year_id': self.academic_year_id.id,
                'destiny_status': self.destiny_status,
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
                'students': elements}

        return self.env.ref('l10n_mx_openeducat_core.report_massive_change_status_xls').report_action(self, data=data)

    def action_do(self):
        # Aqui se hace el cambio de estado de los estudiantes que cumplan con los filtros.
        students_to_change = []
        students_data = []
        students = self.env['op.student'].search([('state', '=', self.state),
                                                  ('debt', self.sign_amount_owed, self.amount_owed)])
        # Buscar las asignaturas de la lista de cada estudiante y compararlas con el listado de notas creado,
        # Verificar si esta reprobado y mantenerlo en un arreglo de objetos
        num = 1
        for student in students:
            for evalua in student.op_evaluation_ids:
                if evalua.academic_year_id.id == self.academic_year_id.id:
                    for subject in evalua.op_subject_evaluation_ids:
                        subject_limit = self.env['op.subject.evaluation.limits'].search([
                                ('course_id', '=', evalua.course_id.id),
                                ('subject_id', '=', subject.subject_id.id)])
                        if len(subject_limit) == 1:
                            if subject_limit.limit > subject.evaluation:
                                students_to_change.append(student)
                                students_data.append({'no': num,
                                                      'grado': evalua.admission_register_ids.learning_levels_id.name,
                                                      'admision': evalua.admission_register_ids.name,
                                                      'matricula': student.gr_no,
                                                      'nombre': student.name,
                                                      'adeudo': student.debt,
                                                      'materias_reprobadas': subject.subject_id.name,
                                                      'telef': student.mobile,
                                                      'usuario': self.env.user.name,
                                                      'company': self.env.user.company_id.name})
                                num += 1

        # Recorrer el resultado de los filtros y cambiar el estado de cada uno de ellos.
        for stud in students_to_change:
            stud.write({'state': self.destiny_status})

        if self.report_type == 'PDF':
            return self.generate_pdf(students_data)
        elif self.report_type == 'Excel':
            return self.generate_excel(students_data)
        else:
            raise UserError(_('You must select at least one report type'))
