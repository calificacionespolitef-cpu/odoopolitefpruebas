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


class WizardOpStudentGenerateGrno(models.Model):
    _name = 'wizard.op.student.generate.grno'
    _description = "Generate Gr No. for students"

    def _get_admission_register(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    admission_register_id = fields.Many2one('op.admission.register', default=_get_admission_register,
                                            string='Admission Register')

    def generate_gr_no_for_applicants(self):
        for app in self.admission_register_id.admission_ids:
            if not app.student_id.gr_no:
                app.student_id.write({'gr_no': 'A' + str(app.application_number[2:6])})