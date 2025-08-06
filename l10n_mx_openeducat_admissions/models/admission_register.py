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
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class OpAdmissionRegister(models.Model):
    _inherit = "op.admission.register"
    _order = 'op_admission_register_category_id ASC'

    grade_order = fields.Integer(string='No. Orden')
    fees_term_id = fields.Many2one('op.fees.terms', 'Tazas de pago')
    learning_levels_id = fields.Many2one('op.learning.levels', string='Learning Level', required=True)
    op_admission_register_category_id = fields.Many2one('op.admission.register.category', string='Categoria')
    diplomado_recursivo = fields.Boolean(string='Diplomado Recursivo')

    @api.onchange('academic_years_id')
    def _onchange_academic_years_id(self):
        if self.academic_years_id:
            self.start_date = self.academic_years_id.start_date
            self.end_date = self.academic_years_id.end_date

    @api.onchange('fees_term_id')
    def _onchange_fees_term_id(self):
        if self.fees_term_id:
            self.product_id = self.fees_term_id.product_id


class RegistryFacultiesSubjects(models.Model):
    _name = 'op.registry.faculties.subjects'

    op_admission_register_id = fields.Many2one('op.admission.register', 'Admission', required=True)
    faculties_subject_assignment_ids = fields.One2many('op.faculties.subject.assignment',
                                                       'registry_faculties_subject_id',
                                                       string='Subject and Faculties')

    @api.onchange('op_admission_register_id')
    def _onchange_admission_register(self):
        faculties_subject_ids = [(6, 0, False)]
        if self.op_admission_register_id:
            for subject in self.op_admission_register_id.course_id.subject_ids:
                faculties_subject_ids.append((0, 0, {'subject_id': subject.id,
                                                     'faculty_id': False}))
            self.faculties_subject_assignment_ids = faculties_subject_ids


class OpFacultiesSubjectAssignment(models.Model):
    _name = 'op.faculties.subject.assignment'

    subject_id = fields.Many2one('op.subject', string='Subject', required=True)
    faculty_id = fields.Many2one('op.faculty', string='Faculty')
    # admission_register_id = fields.Many2one('op.admission.register')
    registry_faculties_subject_id = fields.Many2one('op.registry.faculties.subjects')


class OpLearningLevels(models.Model):
    _name = 'op.learning.levels'
    _order = 'op_learning_levels_category_id ASC'

    name = fields.Char('Learning Level', required=True)
    order = fields.Integer(string='Order', required=True)
    code_for_payment = fields.Char('Payment Code')
    op_learning_levels_category_id = fields.Many2one('op.learning.levels.category', string='Categoria')
    # evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation Type')


class OpAdmissionRegisterCategory(models.Model):
    _name = 'op.admission.register.category'

    name = fields.Char(string='Categoria', required=True)


class OpLearningLevelsCategory(models.Model):
    _name = 'op.learning.levels.category'

    name = fields.Char(string='Categoria', required=True)


class Product(models.Model):
    _inherit = 'product.product'
    _order = 'default_code ASC'

    one_field = fields.Boolean(string='None', defsault=True)