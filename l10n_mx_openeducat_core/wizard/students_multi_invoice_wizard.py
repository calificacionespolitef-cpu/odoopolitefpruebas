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


class WizardOpStudentMultiInvoice(models.Model):
    _name = 'wizard.op.student.multi.invoice'
    _description = "Multi invoicing for a student"

    def _get_students(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    def _get_bank_account(self):
        bank = self.env['res.partner.bank'].search([], order='id ASC', limit=1)
        if len(bank) == 0:
            raise UserError(_('No existen cuentas bancarias configuradas para Pagos'))
        return bank

    student_id = fields.Many2one('op.student', default=_get_students, string='Students')
    # start_date = fields.Date(string='Start Date', required=True)
    # end_date = fields.Date(string='End Date', required=True)
    fees_detail_ids = fields.One2many('op.student.fees.details', 'x_id',
                                      string='Pending Payments', required=True)
    journal_id = fields.Many2one('account.journal', string='Journal', required=True)
    partner_bank_id = fields.Many2one('res.partner.bank', string='Partner Bank', required=True, default=_get_bank_account)
    amount = fields.Monetary(string='Amount', required=True)
    payment_date = fields.Date(string='Payment date', required=True)
    communication = fields.Char(string='Memo')
    currency_id = fields.Many2one('res.currency', compute='_get_company_currency', readonly=True,
                                  string="Currency", help='Utility field to express amount currency')
    company_id = fields.Many2one('res.company', string='Company', related='student_id.company_id', store=True)
    bank_ids = fields.One2many('res.partner.bank', 'op_student_multi_invoice_id')
    # @api.onchange('start_date', 'end_date')
    # def _onchange_start_end_date(self):
    #     if self.start_date and self.end_date:
    #         self.fees_detail_ids = self.student_id.pending_payment_ids

    @api.onchange('student_id')
    def _onchange_student_id(self):
        if self.student_id:
            # Recorrer los pending payments y buscar los compute de cada uno
            for pending in self.student_id.pending_payment_ids:
                pending.invoice_id._compute_interest()
            self.fees_detail_ids = self.student_id.pending_payment_ids
            # self.bank_ids = self.student_id.partner_id.bank_ids

    @api.onchange('fees_detail_ids')
    def _onchange_fees_details_ids(self):
        amount = 0.00
        journal_id = False
        if self.fees_detail_ids:
            for fee in self.fees_detail_ids:
                if fee.do_pay:
                    amount += fee.amount
                    journal_id = fee.invoice_id.journal_id
                    # self.line_ids += fee.invoice_id.line_ids
        self.amount = amount
        self.journal_id = self.env['account.journal'].search([('type', '=', 'bank')], order='id DESC', limit=1)

    def do_payments(self):
        if self.fees_detail_ids:
            for fee in self.fees_detail_ids:
                if fee.do_pay:
                    vals = {
                        'amount': fee.amount,
                        'currency_id': self.currency_id.id,
                        'journal_id': self.journal_id.id,
                        'company_id': self.company_id.id,
                        'date': self.payment_date,
                        'ref': fee.invoice_id.payment_reference,
                        'partner_id': self.student_id.partner_id.id,
                    }
                    payment = self.env['account.payment'].create(vals)
                    if payment:
                        payment.action_post()
                        template = payment.env.ref('account.mail_template_data_payment_receipt', raise_if_not_found=False)
                        template.sudo().send_mail(payment.id, force_send=True)
                        for line in fee.invoice_id.line_ids:
                            line.write({'payment_id': payment.id})
                        fee.invoice_id.write({'payment_state': 'paid'})

    def _get_company_currency(self):
        for partner in self:
            if partner.company_id:
                partner.currency_id = partner.sudo().company_id.currency_id
            else:
                partner.currency_id = self.env.company.currency_id


class OpStudentFeesDetails(models.Model):
    _inherit = 'op.student.fees.details'

    do_pay = fields.Boolean(string='Payable', default=True)


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    op_student_multi_invoice_id = fields.Many2one('wizard.op.student.multi.invoice')

