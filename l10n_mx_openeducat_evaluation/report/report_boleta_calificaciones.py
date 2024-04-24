# -*- coding: utf-8 -*-

import time
from odoo import fields, api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportBoletaCalif(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_evaluation.report_boletacalif'
    _description = 'Boleta de Calificaciones'

    @api.model
    def _get_report_values(self, docids, data=None):
        # if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
        #     raise UserError(_("Form content is missing, this report cannot be printed."))

        # total = []
        model = self.env.context.get('active_model')
        company = self.env.context.get('allowed_company_ids')

        # docs = self.env[model].browse(self.env.context.get('active_id'))
        academic_year_id = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register_id = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])])
        evaluation_config_id = data['evaluation_config_id']

        today = fields.Date().from_string(fields.Date().today())
        docs = [{'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year)}]

        # Buscar todos los estudiantes y recorrer los fees pagados
        # students = self.env['op.student'].search([], order='name ASC')
        lista_valores = []
        # for student in students:
        #     for fees in student.fees_detail_ids:
        #         if fees.invoice_payment_state == 'paid' and fees.company_id.id in company:
        #                 # Buscar el pago correspondiente
        #                 pago = self.env['account.payment'].search([('ref', '=', fees.invoice_id.payment_reference)],
        #                                                           order='id DESC', limit=1)
        #                 if len(user) > 0:
        #                     pago = self.env['account.payment'].search([('ref', '=', fees.invoice_id.payment_reference),
        #                                                                ('create_uid', '=', user.id)], order='id DESC',
        #                                                               limit=1)
        #                 if len(pago) > 0:
        #                     if pago.journal_id.id == payment_form.id:
        #                         if start_date <= fields.Date().from_string(pago.date) <= end_date:
        #                             student_mat = 'No GR.'
        #                             if student.gr_no:
        #                                 student_mat = student.gr_no
        #                             dict_lista = {'nombre_matricula': student.name,
        #                                           'gr_no': student_mat,
        #                                           'cuenta_diario': pago.destination_account_id.name + '/' + fees.invoice_id.journal_id.name,
        #                                           'anno': fields.Date().from_string(pago.date).year,
        #                                           'mes': fields.Date().from_string(pago.date).month,
        #                                           'dia': fields.Date().from_string(pago.date).day,
        #                                           'num_fact': fees.invoice_id.name,
        #                                           'concepto': fees.invoice_description,
        #                                           'precio_cantidad': pago.amount}
        #                             lista_valores.append(dict_lista)

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs_lista': lista_valores,
            'docs': docs,
            'time': time,
        }
