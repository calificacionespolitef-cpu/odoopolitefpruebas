# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class AccountPayment(models.Model):
    _inherit = "account.payment"

    # -------------------------------------------------------------------------
    # BUSINESS METHODS
    # BUSINESS METHODS
    # -------------------------------------------------------------------------
    def action_post(self):
        ''' draft -> posted and print Payment Receipt '''
        self.move_id._post(soft=False)
        # Return action print report
        # return {
        #     'type': 'ir.actions.report',
        #     'report_name': 'account.action_report_payment_receipt',
        # }
