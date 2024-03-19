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


class WizardTemplateEvaluationReport(models.TransientModel):
    _name = 'wizard.tmpl.evaluation.report'
    _description = "Template Evaluation Report"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic year')
    learning_level_id = fields.Many2one('op.learning.levels', string='Learning Level')
    subject_id = fields.Many2one('op.subject', string='Subject')
    evaluation_id = fields.Many2one('op.evaluation.schedule', string='Evaluation name')
    admissions_list_ids = fields.Many2many('op.admission.register', string='Admissions')

    # @api.onchange('academic_year_id', 'learning_level_id', 'subject_id')
    # def _onchange_academic_learning_subject_ids(self):
    #     values = []
    #     admissions_id = []
    #     if self.academic_year_id and self.learning_level_id and self.subject_id:
    #         admissions = self.env['op.admission.register'].search([
    #             ('academic_years_id', '=', self.academic_year_id.id),
    #             ('learning_levels_id', '=', self.learning_level_id.id)])
    #         for adm in admissions:
    #             for subject in adm.course_id.subject_ids:
    #                 if subject.id == self.subject_id.id:
    #                     if adm.id not in admissions_id:
    #                         admissions_id.append(adm.id)
    #     self.admissions_list_ids = [(6, 0, admissions_id)]

    # start_date = fields.Date(string='Start Date')
    # end_date = fields.Date(string='End Date')
    # user_id = fields.Many2one('res.users', string='User payment register')
    # # payment_form = fields.Many2one('payment.acquirer', string='Payment Form', domain="[('state', '=', 'enabled')]")
    # payment_form_id = fields.Many2one('account.journal', string='Payment Form',
    #                                   domain="[('type', 'in', ['bank', 'cash'])]")

    def generate_excel(self):
        admissions_ids = []
        for adm in self.admissions_list_ids:
            admissions_ids.append(adm.id)
        data = {
            'academic_year_id': self.academic_year_id.id,
            'learning_level_id': self.learning_level_id.id,
            'subject_id': self.subject_id.id,
            'evaluation_id': self.evaluation_id.id,
            'admission_ids': admissions_ids
        }

        return self.env.ref('l10n_mx_openeducat_evaluation.report_tmpl_evaluation_xls').report_action(self, data=data)
