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
from odoo.tools.misc import formatLang, format_date, get_lang


class WizardStudentSendMailVoucher(models.TransientModel):
    _name = 'wizard.student.send.mail.voucher'
    _description = "Send Students Voucher by Mail"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    admission_register_ids = fields.Many2many('op.admission.register', string='Admissions')

    def send_mail_voucher_students(self):
        for record in self.admission_register_ids:
            for app in record.admission_ids:
                if app.is_student:
                    if app.student_id.state == 'Al corriente' and len(app.student_id.pending_payment_ids) > 0:
                        template = app.student_id.env.ref('l10n_mx_openeducat_core.email_template_custom_core_voucher',
                                                            raise_if_not_found=False)
                        template.sudo().send_mail(app.student_id.id, force_send=True)

        return {'type': 'ir.actions.act_window_close'}


