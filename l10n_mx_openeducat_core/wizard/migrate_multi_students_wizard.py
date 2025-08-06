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
    since_learning_levels_id = fields.Many2one('op.learning.levels', string='Since Learning Level', required=True)
    until_learning_levels_id = fields.Many2one('op.learning.levels', string='Until Learning Level', required=True)
    multi_students_migrate_ids = fields.One2many('multi.students.migrate', 'migrate_multi_students_id',
                                                 string='Details', required=True)

    @api.onchange('since_learning_levels_id', 'until_learning_levels_id')
    def _onchange_since_learning_levels_id(self):
        if self.since_learning_levels_id and self.until_learning_levels_id:
            # Here we put the charge to one2many field depending no of grades quantity
            arreglo_carga = []
            # Buscar admisiones del academic year since
            admissions_since = self.env['op.admission.register'].search([
                ('academic_years_id', '=', self.since_academic_year_id.id), ('learning_levels_id', '=', self.since_learning_levels_id.id)])
            for adm in admissions_since:
                arreglo_carga.append((0, 0, {'since_admission_register_id': adm.id,
                                             'since_learning_levels_id': self.since_learning_levels_id.id,
                                             'until_learning_levels_id': self.until_learning_levels_id.id,
                                             'until_admission_register_id': False
                                             }))
            self.multi_students_migrate_ids = [(5, 0, 0)]
            self.multi_students_migrate_ids = arreglo_carga

    def migrate_students_admissions(self):
        # Here we put the function that create different admissions by criteria in wizard
        for adm in self.multi_students_migrate_ids:
            cargar_en_admision = []
            # Buscar las admisiones correspondientes al academic_year_since y que a la vez sean del learning_level_since
            since_admission_register = self.env['op.admission.register'].search([
                ('learning_levels_id', '=', adm.since_learning_levels_id.id),
                ('academic_years_id', '=', self.since_academic_year_id.id)])
            for admis in adm.since_admission_register_id:
                name_since_admission = admis.name.split('-')
                # name = adm.until_learning_levels_id.name + ' -' + name_since_admission[
                #     1] + '- ' + admis.course_id.parent_id.name + ' / ' + self.until_academic_year_id.name
                until_admission_register = self.env['op.admission.register'].search([
                    ('id', '=', adm.until_admission_register_id.id)])
                if len(until_admission_register) > 0:
                    # Crear un Lote para lo nuevo
                    batch = self.env['op.batch'].search([('course_id', '=', admis.course_id.id)], limit=1)
                    if len(batch) == 0:
                        batch = self.env['op.batch'].create({'name': name,
                                                             'start_date': until_admission_register.start_date,
                                                             'end_date': until_admission_register.end_date,
                                                             'code': name_since_admission[0][1] +
                                                                     name_since_admission[1][1] +
                                                                     name_since_admission[2][
                                                                         1] + self.until_academic_year_id.name[0:3],
                                                             'course_id': until_admission_register.course_id.id})
                    for apl in admis.admission_ids:
                        if apl.is_student == False:
                            admission_apl = self.env['op.admission'].create({'register_id': until_admission_register.id,
                                                                             'application_date': until_admission_register.start_date,
                                                                             'admission_date': self.inscription_date,
                                                                             'course_id': until_admission_register.course_id.id,
                                                                             'student_id': False,
                                                                             'batch_id': batch.id,
                                                                             'is_student': False,
                                                                             'first_name': apl.first_name,
                                                                             'middle_name': False,
                                                                             'last_name': apl.last_name,
                                                                             'fees_term_id': until_admission_register.fees_term_id.id,
                                                                             # 'application_number': False,
                                                                             'birth_date': apl.birth_date,
                                                                             'email': apl.email,
                                                                             'gender': apl.gender,
                                                                             'name': apl.name,
                                                                             'fees': until_admission_register.product_id.lst_price,
                                                                             'mobile': apl.mobile,
                                                                             'phone': apl.phone,
                                                                             'discount': apl.discount,
                                                                             'discount_type': apl.discount_type,
                                                                             'curp': apl.student_id.curp
                                                                             })
                        else:
                            #  Excluir si el estudiante está archivado o en estado 'Baja definitiva'
                            if not apl.student_id.active or apl.student_id.state == 'Baja definitiva':
                                continue  # No migrar este estudiante

                            admission_apl = self.env['op.admission'].create({'register_id': until_admission_register.id,
                                                                             'application_date': until_admission_register.start_date,
                                                                             'admission_date': self.inscription_date,
                                                                             'course_id': until_admission_register.course_id.id,
                                                                             'student_id': apl.student_id.id,
                                                                             'batch_id': batch.id,
                                                                             'is_student': True,
                                                                             'first_name': apl.student_id.first_name,
                                                                             'middle_name': apl.student_id.middle_name,
                                                                             'last_name': apl.student_id.last_name,
                                                                             'fees_term_id': until_admission_register.fees_term_id.id,
                                                                             # 'application_number': False,
                                                                             'birth_date': apl.student_id.birth_date,
                                                                             'email': apl.student_id.email,
                                                                             'gender': apl.student_id.gender,
                                                                             'name': apl.student_id.name,
                                                                             'fees': until_admission_register.product_id.lst_price,
                                                                             'mobile': apl.student_id.mobile,
                                                                             'phone': apl.student_id.mobile,
                                                                             'discount': apl.discount,
                                                                             'discount_type': apl.discount_type,
                                                                             'curp': apl.student_id.curp
                                                                             })
                        if admission_apl.discount_type == 'Permanente' or admission_apl.discount == 0.00:
                            admission_apl.write({'state': 'admission'})
                            admission_apl.enroll_student()
                else:
                    raise UserError(
                        _('No existen registros de admision analogos para el grado especifico que desea migrar'))

            # return True
            # for admis in since_admission_register:
            #     name_since_admission = admis.name.split('-')
            #     name = adm.until_learning_levels_id.name + ' -' + name_since_admission[1] + '- ' + admis.course_id.parent_id.name + ' / ' + self.until_academic_year_id.name
            #     until_admission_register = self.env['op.admission.register'].search([
            #         ('learning_levels_id', '=', adm.until_learning_levels_id.id),
            #         ('academic_years_id', '=', self.until_academic_year_id.id),
            #         ('name', '=', name)])
            #     if len(until_admission_register) > 0:
            #         # Crear un Lote para lo nuevo
            #         batch = self.env['op.batch'].search([('course_id', '=', admis.course_id.id)], limit=1)
            #         if len(batch) == 0:
            #             batch = self.env['op.batch'].create({'name': name,
            #                                              'start_date': until_admission_register.start_date,
            #                                              'end_date': until_admission_register.end_date,
            #                                              'code': name_since_admission[0][1] + name_since_admission[1][1] + name_since_admission[2][1] + self.until_academic_year_id.name[0:3],
            #                                              'course_id': until_admission_register.course_id.id})
            #         for apl in admis.admission_ids:
            #             if apl.is_student == False:
            #                 admission_apl = self.env['op.admission'].create({'register_id': until_admission_register.id,
            #                                                                  'application_date': until_admission_register.start_date,
            #                                                                  'admission_date': self.inscription_date,
            #                                                                  'course_id': until_admission_register.course_id.id,
            #                                                                  'student_id': False,
            #                                                                  'batch_id': batch.id,
            #                                                                  'is_student': False,
            #                                                                  'first_name': apl.first_name,
            #                                                                  'middle_name': False,
            #                                                                  'last_name': apl.last_name,
            #                                                                  'fees_term_id': until_admission_register.fees_term_id.id,
            #                                                                  # 'application_number': False,
            #                                                                  'birth_date': apl.birth_date,
            #                                                                  'email': apl.email,
            #                                                                  'gender': apl.gender,
            #                                                                  'name': apl.name,
            #                                                                  'fees': until_admission_register.product_id.lst_price,
            #                                                                  'mobile': apl.mobile,
            #                                                                  'phone': apl.phone,
            #                                                                  'discount': apl.discount,
            #                                                                  'discount_type': apl.discount_type,
            #                                                                  'curp': apl.student_id.curp
            #                                                                  })
            #             else:
            #                 #  Excluir si el estudiante está archivado o en estado 'Baja definitiva'
            #                 if not apl.student_id.active or apl.student_id.state == 'Baja definitiva':
            #                     continue  # No migrar este estudiante
            #
            #                 admission_apl = self.env['op.admission'].create({'register_id': until_admission_register.id,
            #                                                                  'application_date': until_admission_register.start_date,
            #                                                                  'admission_date': self.inscription_date,
            #                                                                  'course_id': until_admission_register.course_id.id,
            #                                                                  'student_id': apl.student_id.id,
            #                                                                  'batch_id': batch.id,
            #                                                                  'is_student': True,
            #                                                                  'first_name': apl.student_id.first_name,
            #                                                                  'middle_name': apl.student_id.middle_name,
            #                                                                  'last_name': apl.student_id.last_name,
            #                                                                  'fees_term_id': until_admission_register.fees_term_id.id,
            #                                                                  # 'application_number': False,
            #                                                                  'birth_date': apl.student_id.birth_date,
            #                                                                  'email': apl.student_id.email,
            #                                                                  'gender': apl.student_id.gender,
            #                                                                  'name': apl.student_id.name,
            #                                                                  'fees': until_admission_register.product_id.lst_price,
            #                                                                  'mobile': apl.student_id.mobile,
            #                                                                  'phone': apl.student_id.mobile,
            #                                                                  'discount': apl.discount,
            #                                                                  'discount_type': apl.discount_type,
            #                                                                  'curp': apl.student_id.curp
            #                                                                  })
            #             if admission_apl.discount_type == 'Permanente' or admission_apl.discount == 0.00:
            #                 admission_apl.write({'state': 'admission'})
            #                 admission_apl.enroll_student()
            #     else:
            #         raise UserError(_('No existen registros de admision analogos para el grado especifico que desea migrar'))

        return True


class MultiStudentsMigrate(models.Model):
    _name = 'multi.students.migrate'

    since_admission_register_id = fields.Many2one('op.admission.register', string='Since Group')
    until_admission_register_id = fields.Many2one('op.admission.register', string='Until Group')
    since_learning_levels_id = fields.Many2one('op.learning.levels', string='Since Learning Level')
    until_learning_levels_id = fields.Many2one('op.learning.levels', string='Until Learning Level')
    migrate_multi_students_id = fields.Many2one('wizard.migrate.multi.students')


