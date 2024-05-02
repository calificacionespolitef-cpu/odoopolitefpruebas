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


class WizardMassiveChangeDiscountType(models.Model):
    _name = 'wizard.massive.change.discount.type'
    _description = "Change Students Discount Type"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    admission_register_id = fields.Many2one('op.admission.register', string='Grupo')
    students_affected_ids = fields.One2many('op.change.discount.students.affected', 'massive_change_status_id',
                                            string='Students Affected')
    discount_amount = fields.Float(string='Discount Amount %')
    discount_type = fields.Selection([('Permanente', 'Permanente'), ('Temporal', 'Temporal')], string='Discount type')

    def action_do(self):
        for adm in self.admission_register_id.admission_ids:
            for stud in self.students_affected_ids:
                if adm.student_id.id == stud.student_id.id:
                    adm.write({'discount_type': self.discount_type,
                               'discount': self.discount_amount
                               })
        return True

    @api.onchange('admission_register_id')
    def _onchange_admission_register_id(self):
        students_id = []
        if self.admission_register_id:
            for adm in self.admission_register_id.admission_ids:
                students_id.append((0, 0, {'student_id': adm.student_id.id}))
            # vals = []
            # if self.validate_filters():
            #     students_state = self.env['op.student'].search([('state', '=', self.state)])
            #     students_owed = []
            #     if self.amount_owed and self.sign_amount_owed:
            #         if self.sign_amount_owed == '<':
            #             ids = []
            #             for std in students_state:
            #                 if std.debt <= self.amount_owed:
            #                     ids.append(std.id)
            #             students_owed = self.env['op.student'].search([('id', 'in', ids)])
            #
            #         elif self.sign_amount_owed == '>':
            #             ids = []
            #             for std in students_state:
            #                 if std.debt >= self.amount_owed:
            #                     ids.append(std.id)
            #             students_owed = self.env['op.student'].search([('id', 'in', ids)])
            #
            #     if self.failed_subjects and self.academic_year_id:
            #         if len(students_owed) > 0:
            #             for stud in students_owed:
            #                 counter = 0
            #                 for evalua in stud.op_evaluation_ids:
            #                     if evalua.academic_year_id.id == self.academic_year_id.id:
            #                         for subject in evalua.op_subject_evaluation_ids:
            #                             if subject.evaluation < 60:
            #                                 counter += 1
            #                                 if counter >= self.qty_failed_subjects:
            #                                     if stud.id not in students_id:
            #                                         vals.append((0, 0, {'student_id': stud.id,
            #                                                             'admission_id': evalua.admission_register_ids,
            #                                                             'subject_id': subject.subject_id.id,
            #                                                             'company_id': stud.partner_id.id}))
            #                                         students_id.append(stud.id)
            #         else:
            #             for stud in students_state:
            #                 counter = 0
            #                 for evalua in stud.op_evaluation_ids:
            #                     if evalua.academic_year_id.id == self.academic_year_id.id:
            #                         for subject in evalua.op_subject_evaluation_ids:
            #                             if subject.evaluation < 60:
            #                                 counter += 1
            #                                 if counter >= self.qty_failed_subjects:
            #                                     if stud.id not in students_id:
            #                                         vals.append((0, 0, {'student_id': stud.id,
            #                                                             'admission_id': evalua.admission_register_ids,
            #                                                             'subject_id': subject.subject_id.id,
            #                                                             'company_id': stud.partner_id.id}))
            #                                         students_id.append(stud.id)
            #
            #     if len(vals) == 0 and self.amount_owed and self.sign_amount_owed:
            #         for student in students_owed:
            #             if student.id not in students_id:
            #                 vals.append((0, 0, {'student_id': student.id,
            #                                     'admission_id': False,
            #                                     'subject_id': False,
            #                                     'company_id': student.partner_id.id}))
            #                 students_id.append(student.id)

            self.students_affected_ids = [(5, 0, 0)]
            self.students_affected_ids = students_id


class StudentsAffectedDiscount(models.Model):
    _name = 'op.change.discount.students.affected'

    student_id = fields.Many2one('op.student', string='Student')
    massive_change_status_id = fields.Many2one('wizard.massive.change.discount.type')
