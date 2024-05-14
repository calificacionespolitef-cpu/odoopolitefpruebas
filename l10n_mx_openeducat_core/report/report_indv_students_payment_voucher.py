# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportStudentPaymentVoucher(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_studentvoucher'
    _description = 'Single Students Payment Voucher Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        model = self.env.context.get('active_model')
        students = self.env['op.student'].search([('id', 'in', docids)])
        if 'student_id' in data:
            students = self.env['op.student'].search([('id', 'in', data['student_id'])])
        docs_data = []
        for std in students:
            vouchers = []
            for pend_pay in std.pending_payment_ids:
                if 'admission_register_id' in data:
                    if pend_pay.admission_register_id.id == data['admission_register_id']:
                        dict_payment = {'concepto': pend_pay.invoice_description,
                                        'referencia': pend_pay.invoice_id.before_payment_reference,
                                        'importe': pend_pay.amount_total_invoice,
                                        'fecha_limite': pend_pay.date}
                        vouchers.append(dict_payment)
                else:
                    data['admission_register_id'] = pend_pay.admission_register_id.id
                    data['academic_year_id'] = pend_pay.admission_register_id.academic_years_id.id
                    dict_payment = {'concepto': pend_pay.invoice_description,
                                    'referencia': pend_pay.invoice_id.before_payment_reference,
                                    'importe': pend_pay.amount_total_invoice,
                                    'fecha_limite': pend_pay.date}
                    vouchers.append(dict_payment)
            if len(vouchers) > 0:
                grupo = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).name.split('-')
                tipo = 'NO'
                if self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).learning_levels_id.evaluation_type_id.name == 'SEMESTRAL':
                    tipo = 'SI'
                dict_student = {'nombre': std.name,
                                'matricula': std.gr_no,
                                'grupo': grupo[0],
                                'ciclo': self.env['op.academic.year'].search(
                                    [('id', '=', data['academic_year_id'])]).name,
                                'seccion': self.env['op.admission.register'].search(
                                    [('id', '=', data['admission_register_id'])]).course_id.parent_id.name,
                                'vouchers': vouchers,
                                'semestral': tipo}
                if len(grupo) >= 2:
                    dict_student = {'nombre': std.name,
                                    'matricula': std.gr_no,
                                    'grupo': grupo[0] + '-' + grupo[1],
                                    'ciclo': self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])]).name,
                                    'seccion': self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).course_id.parent_id.name,
                                    'vouchers': vouchers,
                                    'semestral': tipo}
                docs_data.append(dict_student)

        # Buscar Company y su numero de cuenta.
        data['no_cuenta'] = self.env.user.company_id.partner_id.bank_ids[0].l10n_mx_edi_clabe
        data['company_name'] = self.env.user.company_id.name

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs': docs_data,
            'time': time,
        }
