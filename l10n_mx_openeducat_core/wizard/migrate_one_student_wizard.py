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


class WizardMigrateOneStudent(models.Model):
    _name = 'wizard.migrate.one.student'
    _description = "Migrate One Student"

    def _get_students(self):
        if self.env.context and self.env.context.get('active_id'):
            return self.env.context.get('active_id')
        return []

    student_id = fields.Many2one('op.student', default=_get_students, string='Students')
    since_academic_year_id = fields.Many2one('op.academic.year', string='Since Academic Year', required=True)
    until_academic_year_id = fields.Many2one('op.academic.year', string='Until Academic Year', required=True)
    since_admission_register_id = fields.Many2one('op.admission.register', string='Since Group')
    until_admission_register_id = fields.Many2one('op.admission.register', string='Until Group')
    inscription_date = fields.Date(string='Inscription Date', required=True)

    def migrate_student_admissions(self):
        # Buscar aplicacion en el since
        aplicant = ''
        for apl in self.since_admission_register_id.admission_ids:
            if apl.student_id.id == self.student_id.id:
                aplicant = apl

        admission_apl = self.env['op.admission'].create({'register_id': self.until_admission_register_id.id,
                                                         'application_date': self.until_admission_register_id.start_date,
                                                         'admission_date': self.inscription_date,
                                                         'course_id': self.until_admission_register_id.course_id.id,
                                                         'student_id': self.student_id.id,
                                                         'is_student': True,
                                                         'first_name': self.student_id.first_name,
                                                         'middle_name': self.student_id.middle_name,
                                                         'last_name': self.student_id.last_name,
                                                         'fees_term_id': self.until_admission_register_id.fees_term_id.id,
                                                         # 'application_number': False,
                                                         'birth_date': self.student_id.birth_date,
                                                         'email': self.student_id.email,
                                                         'gender': self.student_id.gender,
                                                         'name': self.student_id.name,
                                                         'fees': self.until_admission_register_id.product_id.lst_price,
                                                         'mobile': self.student_id.mobile,
                                                         'phone': self.student_id.mobile,
                                                         'discount': 0.00,
                                                         'discount_type': False
                                                         })
        if aplicant != '':
             admission_apl.write({'discount': aplicant.discount,
                                  'discount_type': aplicant.discount_type})

        if admission_apl.discount_type == 'Permanente' or admission_apl.discount == 0.00:
            admission_apl.write({'state': 'done'})

        return True

