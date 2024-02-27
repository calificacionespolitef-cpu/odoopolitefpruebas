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


class WizardOpStudentsPaymentVoucherReport(models.Model):
    _name = 'wizard.op.students.pay.voucher.report'
    _description = "Students Payment Voucher Report"

    admission_register_id = fields.Many2one('op.admission.register', string='Admission')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic year')
    student_ids = fields.Many2many('op.student', string='Students')

    @api.onchange('admission_register_id')
    def _onchange_admission_register_id(self):
        if self.admission_register_id:
            students_list = []
            for adm in self.admission_register_id.admission_ids:
                if len(adm.student_id.pending_payment_ids) > 0:
                    students_list.append(adm.student_id.id)

            self.student_ids = self.env['op.student'].browse(students_list)

    def generate_pdf(self):
        student_list_ids = []
        for std in self.student_ids:
            student_list_ids.append(std.id)

        data = {
            'admission_register_id': self.admission_register_id.id,
            'academic_year_id': self.academic_year_id.id,
            'student_ids': student_list_ids
        }

        return self.env.ref('l10n_mx_openeducat_core.action_report_students_pay_voucher').with_context(
            landscape=True).report_action(self, data=data)

