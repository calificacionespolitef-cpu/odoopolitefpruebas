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
#
##############################################################################

from odoo import models, api, fields, exceptions, _


class OpFeesTermsLine(models.Model):
    _inherit = "op.fees.terms.line"
    _order = "due_date ASC"

    late_interest = fields.Float(string='Interés demora')
    product_id = fields.Many2one('product.product', string='Product', compute='compute_product_id')
    company_id = fields.Many2one('res.company', string='Company')
    account_journal_id = fields.Many2one('account.journal', string='Diario Contable')

    def compute_product_id(self):
        for record in self:
            if len(record.fees_element_line) > 0:
                self.product_id = record.fees_element_line[0].product_id
                account_journals = self.env['account.journal'].search(['|', ('type', '=', 'sale'), ('default_account_id', '=', self.product_id.property_account_income_id.id)], limit=1)
                if len(account_journals) > 0:
                    self.account_journal_id = account_journals
                    self.company_id = self.account_journal_id.company_id




class OpFeesTerms(models.Model):
    _inherit = "op.fees.terms"

    @api.onchange('name')
    def _onchange_name(self):
        fees_element_line = self.env['op.fees.element'].create({'product_id': 1,
                                                                'value': 100})
        line = self.env['op.fees.terms.line'].create({'due_days': 0,
                                                      'value': 100,
                                                      'percent_affected': False,
                                                      'fees_element_line': [(6, 0, [fees_element_line.id])]})
        self.line_ids = [(6, False, [line.id])]

    def calculate_fees_term_line(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Distribucion Porcentual'),
            'res_model': 'fees.detailed.distribution.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_id': self.id},
            'views': [[False, 'form']]
        }

    @api.model
    def create(self, vals):
        res = super(OpFeesTerms, self).create(vals)
        if not res.line_ids:
            raise exceptions.AccessError(_("Fees Terms must be Required!"))
        total = 0.0
        for line in res.line_ids:
            if line.value:
                total += line.value
        if total != 100.0:
            raise exceptions.AccessError(
                _("Fees terms must be divided as such sum up in 100%"))
        return res

