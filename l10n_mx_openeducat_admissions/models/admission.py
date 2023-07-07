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

from datetime import datetime

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class OpAdmission(models.Model):
    _inherit = 'op.admission'

    @api.onchange('course_id')
    def onchange_course(self):
        self.batch_id = False
        term_id = False
        if self.register_id and self.register_id.fees_term_id:
            term_id = self.register_id.fees_term_id.id
        self.fees_term_id = term_id

    # def enroll_student(self):
    #     for record in self:
    #         if record.register_id.max_count:
    #             total_admission = self.env['op.admission'].search_count(
    #                 [('register_id', '=', record.register_id.id),
    #                  ('state', '=', 'done')])
    #             if not total_admission < record.register_id.max_count:
    #                 msg = 'Max Admission In Admission Register :- (%s)' % (
    #                     record.register_id.max_count)
    #                 raise ValidationError(_(msg))
    #         if not record.student_id:
    #             vals = record.get_student_vals()
    #             record.partner_id = vals.get('partner_id')
    #             record.student_id = student_id = self.env[
    #                 'op.student'].create(vals).id
    #
    #         else:
    #             student_id = record.student_id.id
    #             record.student_id.write({
    #                 'course_detail_ids': [[0, False, {
    #                     'course_id':
    #                         record.course_id and record.course_id.id or False,
    #                     'batch_id':
    #                         record.batch_id and record.batch_id.id or False,
    #                     'fees_term_id': record.fees_term_id.id,
    #                     'fees_start_date': record.fees_start_date,
    #                 }]],
    #             })
    #         if record.fees_term_id.fees_terms in ['fixed_days', 'fixed_date']:
    #             val = []
    #             product_id = record.register_id.product_id.id
    #             for line in record.fees_term_id.line_ids:
    #                 no_days = line.due_days
    #                 per_amount = line.value
    #                 amount = (per_amount * record.fees) / 100
    #                 dict_val = {
    #                     'fees_line_id': line.id,
    #                     'amount': amount,
    #                     'fees_factor': per_amount,
    #                     'product_id': product_id,
    #                     'discount': record.discount or record.fees_term_id.discount,
    #                     'state': 'draft',
    #                     'course_id': record.course_id and record.course_id.id or False,
    #                     'batch_id': record.batch_id and record.batch_id.id or False,
    #                 }
    #                 if line.due_date:
    #                     date = line.due_date
    #                     dict_val.update({
    #                         'date': date
    #                     })
    #                 elif self.fees_start_date:
    #                     date = self.fees_start_date + relativedelta(
    #                         days=no_days)
    #                     dict_val.update({
    #                         'date': date,
    #                     })
    #                 else:
    #                     date_now = (datetime.today() + relativedelta(
    #                         days=no_days)).date()
    #                     dict_val.update({
    #                         'date': date_now,
    #                     })
    #                 val.append([0, False, dict_val])
    #             record.student_id.write({
    #                 'fees_detail_ids': val
    #             })
    #
    #             # added by client requirement, not recommended
    #             for fees_detail in record.student_id.fees_detail_ids:
    #                 fees_detail.get_invoice()
    #         record.write({
    #             'nbr': 1,
    #             'state': 'done',
    #             'admission_date': fields.Date.today(),
    #             'student_id': student_id,
    #             'is_student': True,
    #         })
    #         reg_id = self.env['op.subject.registration'].create({
    #             'student_id': student_id,
    #             'batch_id': record.batch_id.id,
    #             'course_id': record.course_id.id,
    #             'min_unit_load': record.course_id.min_unit_load or 0.0,
    #             'max_unit_load': record.course_id.max_unit_load or 0.0,
    #             'state': 'draft',
    #         })
    #         if not record.phone or not record.mobile:
    #             raise UserError(
    #                 _('Please fill in the mobile number'))
    #         reg_id.get_subjects()

    # def confirm_rejected(self):
    #     self.state = 'reject'
    #
    # def confirm_pending(self):
    #     self.state = 'pending'
    #
    # def confirm_to_draft(self):
    #     self.state = 'draft'
    #
    # def confirm_cancel(self):
    #     self.state = 'cancel'
    #     if self.is_student and self.student_id.fees_detail_ids:
    #         self.student_id.fees_detail_ids.state = 'cancel'
    #
    # def payment_process(self):
    #     self.state = 'fees_paid'
    #
    # def open_student(self):
    #     form_view = self.env.ref('openeducat_core.view_op_student_form')
    #     tree_view = self.env.ref('openeducat_core.view_op_student_tree')
    #     value = {
    #         'domain': str([('id', '=', self.student_id.id)]),
    #         'view_type': 'form',
    #         'view_mode': 'tree, form',
    #         'res_model': 'op.student',
    #         'view_id': False,
    #         'views': [(form_view and form_view.id or False, 'form'),
    #                   (tree_view and tree_view.id or False, 'tree')],
    #         'type': 'ir.actions.act_window',
    #         'res_id': self.student_id.id,
    #         'target': 'current',
    #         'nodestroy': True
    #     }
    #     self.state = 'done'
    #     return value
    #
    # def create_invoice(self):
    #     """ Create invoice for fee payment process of student """
    #
    #     partner_id = self.env['res.partner'].create({'name': self.name})
    #     account_id = False
    #     product = self.register_id.product_id
    #     if product.id:
    #         account_id = product.property_account_income_id.id
    #     if not account_id:
    #         account_id = product.categ_id.property_account_income_categ_id.id
    #     if not account_id:
    #         raise UserError(
    #             _('There is no income account defined for this product: "%s". \
    #                You may have to install a chart of account from Accounting \
    #                app, settings menu.') % (product.name,))
    #     if self.fees <= 0.00:
    #         raise UserError(
    #             _('The value of the deposit amount must be positive.'))
    #     amount = self.fees
    #     name = product.name
    #     invoice = self.env['account.invoice'].create({
    #         'name': self.name,
    #         'origin': self.application_number,
    #         'move_type': 'out_invoice',
    #         'reference': False,
    #         'account_id': partner_id.property_account_receivable_id.id,
    #         'partner_id': partner_id.id,
    #         'invoice_line_ids': [(0, 0, {
    #             'name': name,
    #             'origin': self.application_number,
    #             'account_id': account_id,
    #             'price_unit': amount,
    #             'quantity': 1.0,
    #             'discount': 0.0,
    #             'uom_id': self.register_id.product_id.uom_id.id,
    #             'product_id': product.id,
    #         })],
    #     })
    #     invoice.compute_taxes()
    #     form_view = self.env.ref('account.invoice_form')
    #     tree_view = self.env.ref('account.invoice_tree')
    #     value = {
    #         'domain': str([('id', '=', invoice.id)]),
    #         'view_type': 'form',
    #         'view_mode': 'form',
    #         'res_model': 'account.invoice',
    #         'view_id': False,
    #         'views': [(form_view and form_view.id or False, 'form'),
    #                   (tree_view and tree_view.id or False, 'tree')],
    #         'type': 'ir.actions.act_window',
    #         'res_id': invoice.id,
    #         'target': 'current',
    #         'nodestroy': True
    #     }
    #     self.partner_id = partner_id
    #     self.state = 'payment_process'
    #     return value
    #
    # @api.model
    # def get_import_templates(self):
    #     return [{
    #         'label': _('Import Template for Admission'),
    #         'template': '/openeducat_admission/static/xls/op_admission.xls'
    #     }]

# class OpStudentCourseInherit(models.Model):
#     _inherit = "op.student.course"
#
#     fees_term_id = fields.Many2one('op.fees.terms', string='Fees Term')
#     fees_start_date = fields.Date('Fees Start Date')
