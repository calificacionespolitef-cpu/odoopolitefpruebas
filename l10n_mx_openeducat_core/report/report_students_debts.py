# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportStudentsDebts(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_studentsdebts'
    _description = 'Students Debts Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        # if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
        #     raise UserError(_("Form content is missing, this report cannot be printed."))

        total = []
        model = self.env.context.get('active_model')
        # docs = self.env[model].browse(self.env.context.get('active_id'))

        academic_year = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register = self.env['op.admission.register'].search([('id', '=', data['admission_id'])])

        docs = [{'admission': admission_register.name}]

        students_list = []
        for ar in admission_register.admission_ids:
            student = self.env['op.student'].search([('state', '=', data['state']),
                                                     ('id', '=', ar.student_id.id)])
            if len(student) > 0 and (student.course_detail_ids._ids in data['parent_course_ids'] or len(data['parent_course_ids']) == 0):
                if len(student.pending_payment_ids) > 0:
                    adeudo = 0.00
                    for pending in student.pending_payment_ids:
                        if pending.product_id.id == admission_register.product_id.id:
                            adeudo += pending.invoice_id.amount_total
                    students_list.append({'name': student.name,
                                          'matricula': ar.application_number,
                                          'curso_admission': admission_register.name,
                                          'adeudo': adeudo,
                                          'telefono_celular': student.mobile})

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs_students': students_list,
            'docs': docs,
            'time': time,
        }
