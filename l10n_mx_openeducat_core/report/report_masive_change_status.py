# -*- coding: utf-8 -*-

import time
from odoo import fields, api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportMassiveChangeStatus(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_massivechangestatus'
    _description = 'Students Status Changed'

    @api.model
    def _get_report_values(self, docids, data=None):
        model = self.env.context.get('active_model')
        docs = self.env[model].browse(self.env.context.get('active_id'))

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs_lista': data['students'],
            'docs': docs,
            'time': time,
        }
