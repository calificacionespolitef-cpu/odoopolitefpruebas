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
#ESTOESUNAPRUEBA
##############################################################################

from datetime import datetime

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class OpAdmission(models.Model):
    _inherit = 'op.admission'

    def enroll_student(self):
        for record in self:
            if record.register_id.max_count:
                total_admission = self.env['op.admission'].search_count(
                    [('register_id', '=', record.register_id.id),
                     ('state', '=', 'done')])
                if not total_admission < record.register_id.max_count:
                    msg = 'Max Admission In Admission Register :- (%s)' % (
                        record.register_id.max_count)
                    raise ValidationError(_(msg))
            if not record.student_id:
                vals = record.get_student_vals()
                record.partner_id = vals.get('partner_id')
                record.student_id = student_id = self.env[
                    'op.student'].create(vals).id
                record.student_id.write({'gr_no': 'A' + str(record.application_number[2:])})

            else:
                student_id = record.student_id.id
                if not record.student_id.gr_no:
                    record.student_id.write({'gr_no': 'A' + str(record.application_number[2:])})
                record.student_id.write({
                    'course_detail_ids': [[0, False, {
                        'course_id':
                            record.course_id and record.course_id.id or False,
                        'batch_id':
                            record.batch_id and record.batch_id.id or False,
                        'fees_term_id': record.fees_term_id.id,
                        'fees_start_date': record.fees_start_date,
                    }]],
                })
            if record.fees_term_id.fees_terms in ['fixed_days', 'fixed_date']:
                val = []
                product_id = record.register_id.product_id.id
                if not record.register_id.diplomado_recursivo:
                    for line in record.fees_term_id.line_ids:
                        no_days = line.due_days
                        per_amount = line.value
                        amount = round(((per_amount * record.fees) / 100), 0)
                        dict_val = {
                            'fees_line_id': line.id,
                            'amount': amount,
                            'fees_factor': per_amount,
                            'product_id': product_id,
                            'discount': record.discount or record.fees_term_id.discount,
                            'state': 'draft',
                            'course_id': record.course_id and record.course_id.id or False,
                            'batch_id': record.batch_id and record.batch_id.id or False,
                            'admission_register_id': record.register_id and record.register_id.id or False,
                        }
                        if line.due_date:
                            date = line.due_date
                            dict_val.update({
                                'date': date
                            })
                        elif self.fees_start_date:
                            date = self.fees_start_date + relativedelta(
                                days=no_days)
                            dict_val.update({
                                'date': date,
                            })
                        else:
                            date_now = (datetime.today() + relativedelta(
                                days=no_days)).date()
                            dict_val.update({
                                'date': date_now,
                            })
                        if dict_val['date'] != '':
                            val.append([0, False, dict_val])
                else:
                    for line in record.fees_term_id.line_ids:
                        no_days = line.due_days
                        per_amount = line.value
                        amount = round(((per_amount * record.fees) / 100), 0)
                        dict_val = {
                            'fees_line_id': line.id,
                            'amount': amount,
                            'fees_factor': per_amount,
                            'product_id': product_id,
                            'discount': record.discount or record.fees_term_id.discount,
                            'state': 'draft',
                            'course_id': record.course_id and record.course_id.id or False,
                            'batch_id': record.batch_id and record.batch_id.id or False,
                            'admission_register_id': record.register_id and record.register_id.id or False,
                        }
                        if line.due_date:
                            date = line.due_date
                            if date.day != 15:
                                date = fields.Date().from_string(str(date.year) + '-' + str(date.month) + '-15')
                            dict_val.update({
                                'date': date
                            })
                        elif self.fees_start_date:
                            date = self.fees_start_date + relativedelta(
                                days=no_days)
                            if date.day != 15:
                                date = fields.Date().from_string(str(date.year) + '-' + str(date.month) + '-15')
                            dict_val.update({
                                'date': date,
                            })
                        else:
                            date_now = (datetime.today() + relativedelta(
                                days=no_days)).date()
                            if date_now.day != 15:
                                date_now = fields.Date().from_string(str(date_now.year) + '-' + str(date_now.month) + '-15')
                            dict_val.update({
                                'date': date_now,
                            })
                        if dict_val['date'] != '':
                            val.append([0, False, dict_val])
                
                record.student_id.write({
                    'fees_detail_ids': val
                })

                # added by client requirement, not recommended
                # repair - charge all invoices again
                for fees_detail in record.student_id.fees_detail_ids:
                    if fees_detail.state == 'draft':
                        fees_detail.get_invoice()
                        gr_no = record.student_id.gr_no
                        if not record.student_id.gr_no:
                            gr_no = 'A' + str(record.application_number[2:])
                        invoice_name = ''
                        for iname in fees_detail.invoice_id.name:
                            if iname in ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']:
                                invoice_name += iname
                        reference1 = str(gr_no)[1:] + invoice_name[4:]

                        # FUNCION PARA AGREGAR DIGITO VERIFICADOR MODULO 97
                        def calcular_digitos_verificadores_modificada(reference1):
                            suma_sucursal = 303
                            suma_cuenta = 654
                            ponderadores = [37, 31, 29, 23, 19, 17, 13, 11, 7, 5, 3, 2, 1]
                            suma_referencia = sum(
                                int(digito) * ponderadores[i % len(ponderadores)]
                                for i, digito in enumerate(reference1[::-1])
                            )
                            suma_total = suma_sucursal + suma_cuenta + suma_referencia
                            parte_entera = suma_total // 97
                            producto = parte_entera * 97
                            residuo = suma_total - producto
                            digitos_verificadores = 99 - residuo
                            return f"{reference1}{digitos_verificadores:02d}"

                        # Calcula la referencia con el dígito verificador
                        reference = calcular_digitos_verificadores_modificada(reference1)

                        # Escribe la referencia en los detalles de pago
                        fees_detail.write({'before_payment_reference': reference})
                        fees_detail.invoice_id.write({'state': 'draft'})
                        fees_detail.invoice_id.write({'before_payment_reference': reference})
                        fees_detail.invoice_id.write({'state': 'posted'})

        record.write({
            'nbr': 1,
            'state': 'done',
            'admission_date': fields.Date.today(),
            'student_id': student_id,
            'is_student': True,
        })
        reg_id = self.env['op.subject.registration'].create({
            'student_id': student_id,
            'batch_id': record.batch_id.id,
            'course_id': record.course_id.id,
            'min_unit_load': record.course_id.min_unit_load or 0.0,
            'max_unit_load': record.course_id.max_unit_load or 0.0,
            'state': 'draft',
        })
        if not record.phone or not record.mobile:
            raise UserError(
                _('Please fill in the mobile number'))
        reg_id.get_subjects()
