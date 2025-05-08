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


class WizardGenerateEvalSchedule(models.Model):
    _name = 'wizard.generate.eval.schedule'
    _description = "Generate Evaluation Schedule"

    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation type', required=True)
    evaluation_type_name = fields.Char(string='Evaluation type name')
    course_id = fields.Many2one('op.course', string='Course')
    # learning_level_id = fields.Many2one('op.learning.levels', string='Learning level', required=True)
    academic_year_id = fields.Many2one('op.academic.year', string='Academic year', required=True)
    auxiliar_generate_schedule_ids = fields.One2many('auxiliar.generate.schedule', 'wizard_generate_eval_schedule_id',
                                                     string='Configurations')
    auxiliar_subject_generate_schedule_ids = fields.One2many('auxiliar.subject.generate.schedule', 'wizard_generate_eval_schedule_id',
                                                     string='Configurations')
    # test_date = fields.Date(string='Test Date', required=True)
    # correction_date = fields.Date(string='Correction Date', required=True)
    # extra_date = fields.Date(string='Extra Date', required=True)

    @api.onchange('evaluation_type_id', 'academic_year_id')
    def _onchange_evaluation_type_id(self):
        evals = []
        mod = False
        if self.evaluation_type_id and self.academic_year_id:
            for config in self.evaluation_type_id.evaluation_configuration_ids:
                if config.get_evaluation_type != 'Modular':
                    evals.append((0, False, {'evaluation_configuration_id': config.id,
                                             'test_date': False,
                                             'correction_date': False,
                                             'extra_date': False}))
                else:
                    for subject in self.course_id.subject_ids:
                        evals.append((0, False, {'subject_id': subject.id,
                                                 'test_date': False,
                                                 'correction_date': False,
                                                 'extra_date': False}))
                        mod = True

        if mod:
            self.auxiliar_subject_generate_schedule_ids = evals
        else:
            self.auxiliar_generate_schedule_ids = evals
        self.evaluation_type_name = self.evaluation_type_id.name

    def do_eval_schedule(self):
        # Here we put the function that create different evaluation schedule by criteria in wizard
        # Buscar todas las admisiones que coincidan con los criterios del wizard
        for config in self.evaluation_type_id.evaluation_configuration_ids:
            if config.get_evaluation_type != 'Modular':
                admissions = self.env['op.admission.register'].search([
                    ('academic_years_id', '=', self.academic_year_id.id)])
                for adm in admissions:
                    if adm.learning_levels_id.evaluation_type_id.id == self.evaluation_type_id.id:                  # Buscar las asignaturas del curso correspondiente a la admision
                        for subject in adm.course_id.subject_ids:
                            # Buscar en la configuracion si se entra valor o se promedia
                            object_exist = self.env['op.evaluation.schedule'].search([
                                        ('name', '=', config.name + '/' + subject.name),
                                        ('evaluation_type_id', '=', self.evaluation_type_id.id),
                                        ('academic_year_id', '=', self.academic_year_id.id),
                                        ('learning_level_id', '=', adm.learning_levels_id.id),
                                        ('course_id', '=', adm.course_id.id),
                                        ('subject_id', '=', subject.id)])
                            if len(object_exist) > 0:
                                for obj in object_exist:
                                    if not self.env['op.evaluation.to.faculties'].search([('evaluation_schedule_id', '=', obj.id)]):
                                        obj.unlink()
                            for co in self.auxiliar_generate_schedule_ids:
                                if co.evaluation_configuration_id.id == config.id:
                                    dict_create = {'name': config.name + '/' + subject.name,
                                                   'evaluation_type_id': self.evaluation_type_id.id,
                                                   'academic_year_id': self.academic_year_id.id,
                                                   'learning_level_id': adm.learning_levels_id.id,
                                                   'course_id': adm.course_id.id,
                                                   'subject_id': subject.id,
                                                   'test_date': co.test_date,
                                                   'correction_date': co.correction_date,
                                                   'extra_date': co.extra_date}
                                    self.env['op.evaluation.schedule'].create(dict_create)
            else:
                admissions = self.env['op.admission.register'].search([
                    ('academic_years_id', '=', self.academic_year_id.id),
                    # ('learning_levels_id', '=', self.learning_level_id.id),
                    ('course_id', '=', self.course_id.id)])
                for adm in admissions:
                    if adm.learning_levels_id.evaluation_type_id.id == self.evaluation_type_id.id:
                        # Buscar las asignaturas del curso correspondiente a la admision
                        for subject in adm.course_id.subject_ids:
                            # Buscar en la configuracion si se entra valor o se promedia
                            object_exist = self.env['op.evaluation.schedule'].search([
                                ('name', '=', config.name + '/' + subject.name),
                                ('academic_year_id', '=', self.academic_year_id.id),
                                ('learning_level_id', '=', adm.learning_levels_id.id),
                                ('course_id', '=', adm.course_id.id),
                                ('subject_id', '=', subject.id)])
                            if len(object_exist) > 0:
                                for obj in object_exist:
                                    if not self.env['op.evaluation.to.faculties'].search([('evaluation_schedule_id', '=', obj.id)]):
                                        obj.unlink()
                            for co in self.auxiliar_subject_generate_schedule_ids:
                                if co.subject_id.id == subject.id:
                                    dict_create = {'name': config.name + '/' + subject.name + '/' + adm.name,
                                                   'academic_year_id': self.academic_year_id.id,
                                                   'evaluation_type_id': self.evaluation_type_id.id,
                                                   'learning_level_id': adm.learning_levels_id.id,
                                                   'course_id': adm.course_id.id,
                                                   'subject_id': subject.id,
                                                   'test_date': co.test_date,
                                                   'correction_date': co.correction_date,
                                                   'extra_date': co.extra_date}
                                    self.env['op.evaluation.schedule'].create(dict_create)

        return True


class AuxiliarGenerateSchedule(models.Model):
    _name = 'auxiliar.generate.schedule'

    evaluation_configuration_id = fields.Many2one('openeducat.evaluation.configuration', string='Configuration')
    test_date = fields.Date(string='Test Date')
    correction_date = fields.Date(string='Correction Date')
    extra_date = fields.Date(string='Extra Date')
    wizard_generate_eval_schedule_id = fields.Many2one('wizard.generate.eval.schedule')


class AuxiliarSubjectGenerateSchedule(models.Model):
    _name = 'auxiliar.subject.generate.schedule'

    subject_id = fields.Many2one('op.subject', string='Subject')
    test_date = fields.Date(string='Test Date')
    correction_date = fields.Date(string='Correction Date')
    extra_date = fields.Date(string='Extra Date')
    wizard_generate_eval_schedule_id = fields.Many2one('wizard.generate.eval.schedule')




