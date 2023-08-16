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


class WizardMigrateMultiStudents(models.Model):
    _name = 'wizard.migrate.multi.students'
    _description = "Migrate Multiples Students"

    since_academic_year_id = fields.Many2one('op.academic.year', string='Since Academic Year', required=True)
    until_academic_year_id = fields.Many2one('op.academic.year', string='Until Academic Year', required=True)
    inscription_date = fields.Date(string='Inscription Date', required=True)
    multi_students_migrate_ids = fields.One2many('multi.students.migrate', 'migrate_multi_students_id',
                                                 string='Details', required=True)

    @api.onchange('since_academic_year_id')
    def _onchange_since_academic_year_id(self):
        if self.since_academic_year_id:
            # Here we put the charge to one2many field depending no of grades quantity
            arreglo_carga = []
            # Buscar admisiones del academic year since
            admissions_since = self.env['op.admission.register'].search([
                ('academic_years_id', '=', self.since_academic_year_id.id)])
            for adm in admissions_since:
                arreglo_carga.append((0, 0, {'since_admission_register_id': adm.id,
                                             'until_admission_register_id': False
                                             }))
            self.multi_students_migrate_ids = arreglo_carga

    def migrate_students_admissions(self):
        # Here we put the function that create different admissions by criteria in wizard
        for adm in self.multi_students_migrate_ids:
            cargar_en_admision = []
            for apl in adm.since_admission_register_id.admission_ids:
                admission_apl = self.env['op.admission'].create({'register_id': adm.until_admission_register_id.id,
                                                                 'application_date': adm.until_admission_register_id.start_date,
                                                                 'admission_date': self.inscription_date,
                                                                 'course_id': adm.until_admission_register_id.course_id.id,
                                                                 'student_id': apl.student_id.id,
                                                                 'is_student': True,
                                                                 'first_name': apl.student_id.first_name,
                                                                 'middle_name': apl.student_id.middle_name,
                                                                 'last_name': apl.student_id.last_name,
                                                                 'fees_term_id': adm.until_admission_register_id.fees_term_id.id,
                                                                 # 'application_number': False,
                                                                 'birth_date': apl.student_id.birth_date,
                                                                 'email': apl.student_id.email,
                                                                 'gender': apl.student_id.gender,
                                                                 'name': apl.student_id.name
                                                                 })

                admission_apl.write({'state': 'done'})
                # cargar_en_admision.append(admission_apl.id)
                # cargar_en_admision.append((0, 0, {'register_id': adm.until_admission_register_id.id,
                #                                   'application_date': adm.until_admission_register_id.start_date,
                #                                   'admission_date': self.inscription_date,
                #                                   'course_id': adm.until_admission_register_id.course_id.id,
                #                                   'student_id': apl.student_id.id,
                #                                   'is_student': True
                #                                   }))

            # adm.until_admission_register_id.admission_ids = [(6, False, cargar_en_admision)]
        return True


class MultiStudentsMigrate(models.Model):
    _name = 'multi.students.migrate'

    since_admission_register_id = fields.Many2one('op.admission.register', string='Since Group')
    until_admission_register_id = fields.Many2one('op.admission.register', string='Until Group')
    migrate_multi_students_id = fields.Many2one('wizard.migrate.multi.students')

    @api.onchange('until_admission_register_id')
    def _onchange_until_admission_register_id(self):
        if self.until_admission_register_id:
            if self.migrate_multi_students_id.until_academic_year_id.id != self.until_admission_register_id.academic_years_id.id:
                if len(self.until_admission_register_id.academic_years_id) > 0:
                    raise UserError(_('You were selected an admission not corresponding with the academic year in until configuration'))

