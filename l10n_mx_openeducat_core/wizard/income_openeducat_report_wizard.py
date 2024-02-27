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


class WizardIncomeOpeneducatReport(models.TransientModel):
    _name = 'wizard.income.openeducat.report'
    _description = "Income Openeducat Report"

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    user_id = fields.Many2one('res.users', string='User payment register')
    # payment_form = fields.Many2one('payment.acquirer', string='Payment Form', domain="[('state', '=', 'enabled')]")
    payment_form_id = fields.Many2one('account.journal', string='Payment Form',
                                      domain="[('type', 'in', ['bank', 'cash'])]")

    def generate_pdf(self):
        data = {'start_date': self.start_date,
                'end_date': self.end_date,
                'user_id': self.user_id.id,
                'payment_form': self.payment_form_id.id}
        # if self.admission_register_id:
        #     data['form'] = self.read(['admission_register_id'])[0]

        return self.env.ref('l10n_mx_openeducat_core.action_report_income_openeducat').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self):
        data = {
            'start_date': self.start_date,
            'end_date': self.end_date,
            'user_id': self.user_id.id,
            'payment_form': self.payment_form_id.id
        }

        return self.env.ref('l10n_mx_openeducat_core.report_income_openeducat_xls').report_action(self, data=data)
