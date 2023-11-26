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
        students = self.env['op.student'].search([('id', 'in', data['student_id'])])
        docs_data = []
        for std in students:
            vouchers = []
            for pend_pay in std.pending_payment_ids:
                if pend_pay.admission_register_id.id == data['admission_register_id']:
                    dict_payment = {'concepto': pend_pay.invoice_description,
                                    'referencia': pend_pay.invoice_id.before_payment_reference,
                                    'importe': pend_pay.amount,
                                    'fecha_limite': pend_pay.date}
                    vouchers.append(dict_payment)
            if len(vouchers) > 0:
                grupo = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).name.split('-')
                tipo = 'NO'
                if self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).learning_levels_id.evaluation_type_id.name == 'SMEESTRAL':
                    tipo = 'SI'
                dict_student = {'nombre': std.name,
                                'matricula': std.gr_no,
                                'grupo': grupo[0] + '-' + grupo[1],
                                'ciclo': self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])]).name,
                                'seccion': self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])]).course_id.parent_id.name,
                                'vouchers': vouchers,
                                'semestral': tipo}
                docs_data.append(dict_student)

        # if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
        #     raise UserError(_("Form content is missing, this report cannot be printed."))

        # total = []
        # # docs = self.env[model].browse(self.env.context.get('active_id'))
        #
        # academic_year = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        # # admission_register = self.env['op.admission.register'].search([('id', '=', data['admission_id'])])
        # admission_register = self.env['op.admission.register'].search([('id', 'in', data['admission_id'])])
        #
        # admission_name = ''
        # for adm_name in admission_register:
        #     admission_name += adm_name.name + '/'
        # docs = [{'admission': admission_name}]
        # states_list = []
        # if data['state_active']:
        #     states_list.append('Al corriente')
        # if data['state_baja_temporal']:
        #     states_list.append('Baja temporal')
        # if data['state_baja_definitiva']:
        #     states_list.append('Baja definitiva')
        #
        # students_list = []
        # for adm_reg in admission_register:
        #     for ar in adm_reg.admission_ids:
        #         student = self.env['op.student'].search([('state', 'in', states_list),
        #                                                  ('id', '=', ar.student_id.id)])
        #         if len(student) > 0:
        #             for student_course in student.course_detail_ids:
        #                 if student_course.course_id.id in data['parent_course_ids']:
        #                     if len(student.pending_payment_ids) > 0:
        #                         adeudo = 0.00
        #                         for pending in student.pending_payment_ids:
        #                             if pending.product_id.id == adm_reg.product_id.id:
        #                                 adeudo += pending.invoice_id.amount_total
        #                         if adeudo > 0.0:
        #                             students_list.append({'name': student.name,
        #                                                   # 'matricula': ar.application_number,
        #                                                   'matricula': student.gr_no,
        #                                                   'curso_admission': adm_reg.name,
        #                                                   'adeudo': adeudo,
        #                                                   'telefono_celular': student.mobile})
        #                 elif len(data['parent_course_ids']) == 0:
        #                     if len(student.pending_payment_ids) > 0:
        #                         adeudo = 0.00
        #                         for pending in student.pending_payment_ids:
        #                             if pending.product_id.id == adm_reg.product_id.id:
        #                                 adeudo += pending.invoice_id.amount_total
        #                         if adeudo > 0.0:
        #                             students_list.append({'name': student.name,
        #                                                   'matricula': student.gr_no,
        #                                                   'curso_admission': adm_reg.name,
        #                                                   'adeudo': adeudo,
        #                                                   'telefono_celular': student.mobile})
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs': docs_data,
            'time': time,
        }
