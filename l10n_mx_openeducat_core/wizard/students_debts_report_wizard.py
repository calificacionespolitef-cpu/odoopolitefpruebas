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

    state = fields.Selection([('Al corriente', 'Al corriente'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva')], string='State', required=True)
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    parent_course_ids = fields.One2many('op.course', 'students_debt_report_id', string='Course')
    admission_id = fields.Many2one('op.admission.register', string='Admission', required=True, domain=[('state', '=', 'done')])

    @api.onchange('admission_id')
    def _onchange_admission_id(self):
        if self.admission_id:
            courses = self.env['op.course'].search([('id', '=', self.admission_id.course_id.id)])
            self.parent_course_ids = courses._ids

    def generate_pdf(self):
        parent_course_ids = []
        for pci in parent_course_ids:
            parent_course_ids.append(pci.id)
        data = {
            'state': self.state,
            'academic_year_id': self.academic_year_id.id,
            'admission_id': self.admission_id.id,
            'parent_course_ids': parent_course_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.action_report_students_debts').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self):
        parent_course_ids = []
        for pci in parent_course_ids:
            parent_course_ids.append(pci.id)
        data = {
            'state': self.state,
            'academic_year_id': self.academic_year_id.id,
            'admission_id': self.admission_id.id,
            'parent_course_ids': parent_course_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.report_students_debts_xls').report_action(self, data=data)


class OpCourse(models.Model):
    _inherit = 'op.course'

    students_debt_report_id = fields.Many2one('wizard.op.students.debts.report')
