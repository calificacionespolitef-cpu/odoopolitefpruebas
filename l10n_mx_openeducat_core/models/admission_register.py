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
#
##############################################################################

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class OpAdmissionRegister(models.Model):
    _inherit = "op.admission.register"

    def write(self, vals):
        if 'state' in vals:
            if vals['state'] == 'done':
                for application in self.admission_ids:
                    if application.student_id:
                        if not application.student_id.gr_no:
                            application.student_id.write({'gr_no': 'A' + str(application.application_number[2:6])})
        return super(OpAdmissionRegister, self).write(vals)


class OpFeesTermsLine(models.Model):
    _inherit = "op.fees.terms.line"

    value = fields.Float('Value (%)', digits='Valor(%)')