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


class WizardOneStudentSendMailVoucher(models.TransientModel):
    _name = 'wizard.one.student.send.mail.voucher'
    _description = "Send One Student Voucher by Mail"

    def _get_students(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    student_id = fields.Many2one('op.student', default=_get_students)

    def send_mail_voucher_students(self):
        if self.student_id.state == 'Al corriente':
            template = self.student_id.env.ref('l10n_mx_openeducat_core.email_template_custom_core_voucher',
                                            raise_if_not_found=False)
            template.sudo().send_mail(self.student_id.id, force_send=True)
        return {'type': 'ir.actions.act_window_close'}


