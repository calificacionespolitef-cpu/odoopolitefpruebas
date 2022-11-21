# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    can_pay_plataform = fields.Boolean(
        string='Pay Platform',
        required=False)
