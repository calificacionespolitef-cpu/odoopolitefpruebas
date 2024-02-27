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


class WizardOpStudentsList(models.TransientModel):
    _name = 'wizard.op.students.list'
    _description = "Generate Students List"

    # admission_id = fields.Many2one('op.admission', string='Course/Admission')
    admission_register_id = fields.Many2one('op.admission.register', string='Course/Admission')

    def generate_pdf(self):
        data = {'form': False}
        if self.admission_register_id:
            data['form'] = self.read(['admission_register_id'])[0]

        return self.env.ref('l10n_mx_openeducat_core.action_report_students_list').with_context(
            landscape=True).report_action(self, data=data)

    def generate_excel(self):
        data = {
            'admission_register_id': self.admission_register_id.id
        }

        return self.env.ref('l10n_mx_openeducat_core.report_students_list_xls').report_action(self, data=data)
