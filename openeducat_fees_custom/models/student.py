# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class OpStudentFeesDetails1(models.Model):
    _inherit = "op.student.fees.details"

    invoice_description = fields.Char(
        string='Invoice Description',
        compute='_compute_invoice_description',
        required=False)

    pay_platform = fields.Boolean(
        string='Pay Platform',
        compute='_compute_pay_platform',
        default=False,
        required=False)

    def _compute_pay_platform(self):
        for detail in self:
            obj_invoice_line = detail.invoice_id.invoice_line_ids.search(
                [('product_id.product_tmpl_id.can_pay_plataform', '=', True),
                 ('id', 'in', detail.invoice_id.invoice_line_ids.ids)])
            if obj_invoice_line:
                detail.pay_platform = True
            else:
                detail.pay_platform = False

    def _compute_invoice_description(self):
        for detail in self:
            description = ''
            obj_invoice_line = detail.invoice_id.invoice_line_ids
            for line in obj_invoice_line:
                description = description + '-' + line.product_id.name
            detail.invoice_description = description
