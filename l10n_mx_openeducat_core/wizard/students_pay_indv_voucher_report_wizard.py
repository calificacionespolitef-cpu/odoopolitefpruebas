# -*- coding: utf-8 -*-
###############################################################################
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
#
###############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class WizardOpStudentPaymentVoucherReport(models.Model):
    _name = 'wizard.op.student.pay.voucher.report'
    _description = "Payment Voucher Report"

    def _get_students(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    admission_register_id = fields.Many2one('op.admission.register', string='Admission')
    admission_register_lst = fields.Many2many('op.admission.register')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic year')
    student_id = fields.Many2one('op.student', string='Students', default=_get_students)

    @api.onchange('student_id', 'academic_year_id')
    def _onchange_student_id(self):
        if self.student_id:
            if len(self.student_id.pending_payment_ids) > 0:
                adm_list = []
                admissions_list = self.env['op.admission.register'].search([
                    ('academic_years_id', '=', self.academic_year_id.id)])
                for adm in admissions_list:
                    for std in adm.admission_ids:
                        if std.student_id.id == self.student_id.id:
                            adm_list.append(adm.id)

                self.admission_register_lst = self.env['op.admission.register'].browse(adm_list)
            else:
                raise UserError(_('No hay pagos pendientes para generar Papeletas.'))

    def generate_pdf(self):
        student_list_ids = [self.student_id.id]

        data = {
            'admission_register_id': self.admission_register_id.id,
            'academic_year_id': self.academic_year_id.id,
            'student_id': student_list_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.action_report_student_pay_voucher').with_context(
            landscape=True).report_action(self, data=data)

