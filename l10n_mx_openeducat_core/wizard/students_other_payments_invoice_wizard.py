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


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    payment_id = fields.Many2one('account.payment', string='Payment')


class WizardStudentOtherPayInvoice(models.Model):
    _name = 'wizard.student.other.pay.invoice'
    _description = "Other Payments Fees for a student"

    def _get_students(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    def _get_bank_account(self):
        bank = self.env['res.partner.bank'].search([], order='id ASC', limit=1)
        if len(bank) == 0:
            raise UserError(_('No existen cuentas bancarias configuradas para Pagos'))
        return bank

    def _get_journal(self):
        journal = self.env['account.journal'].search([('name', '=', 'Customer Invoices')], limit=1)
        if len(journal) == 0:
            journal = self.env['account.journal'].search([], order='id ASC', limit=1)
        return journal

    student_id = fields.Many2one('op.student', default=_get_students, string='Students')
    product_ids = fields.Many2many('product.product')
    date_invoice = fields.Date(string='Date', default=lambda self: fields.Date.today())
    journal_id = fields.Many2one('account.journal', string='Journal', default=_get_journal, required=True)
    currency_id = fields.Many2one('res.currency', compute='_get_company_currency', readonly=True,
                                  string="Currency", help='Utility field to express amount currency')
    company_id = fields.Many2one('res.company', string='Company', related='student_id.company_id', store=True)

    def do_invoices(self):
        if self.product_ids:
            for product in self.product_ids:
                invoice = self.env['account.move'].create({'move_type': 'out_invoice',
                                                           'partner_id': self.student_id.partner_id.id,
                                                           'invoice_date': self.date_invoice,
                                                           'journal_id': self.journal_id.id})

                line_values = {'product_id': product.id,
                               'quantity': 1,
                               'price_unit': product.lst_price,
                               'account_id': product.property_account_income_id.id}

                invoice.write({'invoice_line_ids': [(0, 0, line_values)]})
                invoice_name = ''
                for iname in invoice.name:
                    if iname in ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']:
                        invoice_name += iname
                reference = str(self.student_id.gr_no)[1:5] + str(product.code_for_payment) + invoice_name
                invoice.write({'before_payment_reference': reference})
                invoice.write({'state': 'posted'})

    def _get_company_currency(self):
        for partner in self:
            if partner.company_id:
                partner.currency_id = partner.sudo().company_id.currency_id
            else:
                partner.currency_id = self.env.company.currency_id


