# -*- coding: utf-8 -*-

from odoo import models, fields, api


class FeesTermsLine(models.Model):
    _inherit = 'op.fees.terms.line'

    custom_due_date = fields.Char(String='Due Date')
