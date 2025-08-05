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


class WizardGenerateMultiAdmissions(models.Model):
    _name = 'wizard.generate.multi.admissions'
    _description = "Generate Multiples Admissions"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    no_of_grades = fields.Integer(string='Grados', required=True)
    multi_grade_admission_ids = fields.One2many('op.multi.grade.admission', 'generate_multi_admissions_id',
                                                string='Details', required=True)

    @api.onchange('no_of_grades')
    def _onchange_no_of_grades(self):
        if self.no_of_grades:
            # Here we put the charge to one2many field depending no of grades quantity
            arreglo_carga = []
            for i in range(0, self.no_of_grades):
                arreglo_carga.append((0, 0, {'name': False,
                                             'since_letter': 'A',
                                             'until_letter': 'A',
                                             'op_course_id': False,
                                             'fees_term_id': False,
                                             'product_id': False
                                             }))
            self.multi_grade_admission_ids = arreglo_carga

    def do_multi_admissions(self):
        # Here we put the function that create different admissions by criteria in wizard
        for adm in self.multi_grade_admission_ids:
            # Para cada  uno de los elementos crear las admisiones desde la letra A hasta la letra until
            # con aplicaciones vacias.
            contador = 0
            begin_letter = adm.since_letter
            while begin_letter < adm.until_letter:
                contador += 1
                begin_letter = chr(ord(begin_letter)+1)
            begin_letter = adm.since_letter
            for i in range(0, contador+1):
                object_register = self.env['op.admission.register'].create({'grade_order': 0,
                                                                            'name': adm.name.name + ' - ' + begin_letter + ' - ' + adm.op_course_id.parent_id.name + ' / ' + self.academic_year_id.name,
                                                                            'fees_term_id': adm.fees_term_id.id,
                                                                            'course_id': adm.op_course_id.id,
                                                                            'start_date': self.start_date,
                                                                            'end_date': self.end_date,
                                                                            'product_id': adm.product_id.id,
                                                                            'academic_years_id': self.academic_year_id.id,
                                                                            'learning_levels_id': adm.name.id,
                                                                            'max_count': 100})
                object_register.confirm_register()
                object_register.start_application()
                object_register.start_admission()
                begin_letter = chr(ord(begin_letter)+1)

        return True


class OpMultiGradeAdmission(models.Model):
    _name = 'op.multi.grade.admission'

    # name = fields.Char(string='Grado')
    name = fields.Many2one('op.learning.levels', string='Grado')
    since_letter = fields.Selection([('A', 'A'), ('B', 'B'), ('C', 'C'),
                                     ('D', 'D'), ('E', 'E'), ('F', 'F'),
                                     ('G', 'G'), ('H', 'H'), ('I', 'I')], string='Since', required=True)
    until_letter = fields.Selection([('A', 'A'), ('B', 'B'), ('C', 'C'),
                                ('D', 'D'), ('E', 'E'), ('F', 'F'),
                                ('G', 'G'), ('H', 'H'), ('I', 'I')], string='Until', required=True)
    op_course_id = fields.Many2one('op.course', string='Course')
    fees_term_id = fields.Many2one('op.fees.terms', string='Fees Terms')
    product_id = fields.Many2one('product.product', string='Course Price')
    generate_multi_admissions_id = fields.Many2one('wizard.generate.multi.admissions')


    @api.onchange('fees_term_id')
    def _onchange_fees_term(self):
        if self.fees_term_id:
            if len(self.fees_term_id.product_id) > 0:
                self.product_id = self.fees_term_id.product_id.id
            else:
                raise UserError(_('Debe seleccionar un Cargo Termino que este configurado con un valor valido para el precio del Curso'))