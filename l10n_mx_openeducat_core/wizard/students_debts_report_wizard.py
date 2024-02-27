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


class WizardOpStudentsDebtsReport(models.Model):
    _name = 'wizard.op.students.debts.report'
    _description = "Students Debts Report"

    state_active = fields.Boolean(string='Activo', default=True)
    state_baja_temporal = fields.Boolean(string='Baja Temporal', default=True)
    state_baja_definitiva = fields.Boolean(string='Baja Definitiva', default=True)
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    parent_course_ids = fields.One2many('op.course', 'students_debt_report_id', string='Course')
    # admission_id = fields.Many2one('op.admission.register', string='Admission', required=True,
    # domain=[('state', '=', 'done')])
    # admission_ids = fields.Many2many('op.admission.register', 'student_debt_report_admission_register_lst',
    #                                  string='Admission', required=True,
    #                                  domain=[('state', '=', 'done')])
    admission_register_ids = fields.One2many('op.admission.register', 'students_debt_report_id', string='Admission',
                                             check_company=True)

    @api.onchange('academic_year_id')
    def _onchange_academic_year_id(self):
        if self.academic_year_id:
            admission_register_lst = []
            admissions = self.env['op.admission.register'].search([('academic_years_id', '=', self.academic_year_id.id)])
            self.admission_register_ids = admissions._ids

    @api.onchange('admission_register_ids')
    def _onchange_admission_ids(self):
        if self.admission_register_ids:
            courses_lst = []
            for admission_id in self.admission_register_ids:
                courses_lst.append(admission_id.course_id.id)
            courses = self.env['op.course'].search([('id', 'in', courses_lst)])
            self.parent_course_ids = courses._ids

    # @api.onchange('admission_id')
    # def _onchange_admission_id(self):
    #     if self.admission_id:
    #         courses = self.env['op.course'].search([('id', '=', self.admission_id.course_id.id)])
    #         self.parent_course_ids = courses._ids

    def generate_pdf(self):
        parent_course_ids = []
        for pci in self.parent_course_ids:
            parent_course_ids.append(pci.id)

        admission_ids_array = []
        for adm_id in self.admission_register_ids:
            admission_ids_array.append(adm_id.id)
        data = {
            'state_active': self.state_active,
            'state_baja_temporal': self.state_baja_temporal,
            'state_baja_definitiva': self.state_baja_definitiva,
            'academic_year_id': self.academic_year_id.id,
            'admission_id': admission_ids_array,
            'parent_course_ids': parent_course_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.action_report_students_debts').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self):
        parent_course_ids = []
        for pci in self.parent_course_ids:
            parent_course_ids.append(pci.id)

        admission_ids = []
        for adm_id in self.admission_register_ids:
            admission_ids.append(adm_id.id)

        data = {
            'state_active': self.state_active,
            'state_baja_temporal': self.state_baja_temporal,
            'state_baja_definitiva': self.state_baja_definitiva,
            'academic_year_id': self.academic_year_id.id,
            'admission_id': admission_ids,
            'parent_course_ids': parent_course_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.report_students_debts_xls').report_action(self, data=data)


class OpCourse(models.Model):
    _inherit = 'op.course'

    students_debt_report_id = fields.Many2one('wizard.op.students.debts.report')


class OpAdmissionRegister(models.Model):
    _inherit = 'op.admission.register'

    students_debt_report_id = fields.Many2one('wizard.op.students.debts.report')
