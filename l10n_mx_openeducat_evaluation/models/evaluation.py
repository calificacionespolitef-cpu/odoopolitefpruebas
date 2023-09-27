# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError


class OpeneducatEvaluationConfiguration(models.Model):
    _name = 'openeducat.evaluation.configuration'

    name = fields.Char(string='Test Name', required=True)
    get_evaluation_type = fields.Selection([('Introducir', 'Introducir'),
                                            ('Promediar', 'Promediar'),
                                            ('Modular', 'Modular')], string='Get evaluation type')
    active = fields.Boolean(string='Active', default=True)
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type')


class OpeneducatEvaluationType(models.Model):
    _name = 'openeducat.evaluation.type'

    name = fields.Char(string='Evaluation type', required=True)
    evaluation_configuration_ids = fields.One2many('openeducat.evaluation.configuration', 'evaluation_type_id',
                                                   string='Configurations')


class OpenducatEvaluationSchedule(models.Model):
    _name = 'op.evaluation.schedule'

    name = fields.Char(string='Name')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    learning_level_id = fields.Many2one('op.learning.levels', string='Learning level')
    course_id = fields.Many2one('op.course', string='Course')
    # admission_register_id = fields.Many2one('op.admission.register', string='Admission')
    subject_id = fields.Many2one('op.subject', string='Subject')
    test_date = fields.Date(string='Test date')
    correction_date = fields.Date(string='Correction date')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation type', required=True)
    extra_date = fields.Date(string='Extra date')


class OpeneducatSubjectEvaluations(models.Model):
    _name = 'op.subject.evaluation'

    subject_id = fields.Many2one('op.subject', string='Subject', required=True)
    evaluation = fields.Float(string='Evaluation')
    extra = fields.Boolean(string='Extraordinary')
    op_evaluation_id = fields.Many2one('op.evaluation')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Tipo')


class OpeneducatEvaluation(models.Model):
    _inherit = 'op.evaluation'

    op_subject_evaluation_ids = fields.One2many('op.subject.evaluation', 'op_evaluation_id',
                                                string='Subjects evaluation')
    student_id = fields.Many2one('op.student')


class OpLearningLevels(models.Model):
    _inherit = 'op.learning.levels'

    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation Type')


class OpEvaluationToFaculties(models.Model):
    _name = 'op.evaluation.to.faculties'

    def _default_faculty(self):
        faculty = False
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        if len(employee) > 0:
            faculty = self.env['op.faculty'].search([('emp_id', '=', employee.id)])
        return faculty

    faculty_id = fields.Many2one('op.faculty', string='Faculty', required=True,
                                 default=lambda self: self._default_faculty())
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    admission_register_id = fields.Many2one('op.admission.register', string='Admission register', required=True)
    subject_ids = fields.One2many('op.subject', 'op_eval_to_fac_id', string='Subjects', compute='_compute_subjects')
    subject_id = fields.Many2one('op.subject', string='Subject', required=True,
                                 domain="[('id', 'in', admission_register_id.course_id.subject_ids._ids)]")
    evaluation_schedule_id = fields.Many2one('op.evaluation.schedule', string='Eval. Schedule', required=True)
    student_grades_ids = fields.One2many('op.student.grades', 'evaluation_to_faculties_id', string='Student Grades', required=True)

    @api.onchange('admission_register_id')
    def _onchange_admission_register_id(self):
        valores = []
        if self.admission_register_id:
            for student in self.admission_register_id.admission_ids:
                valores.append((0, 0, {'student_id': student.student_id.id,
                                       'grade': 0.0}))
        self.student_grades_ids = valores

    @api.depends('admission_register_id')
    def _compute_subjects(self):
        vals = []
        if self.admission_register_id:
            vals = self.admission_register_id.course_id.subject_ids
        self.subject_ids = vals



class OpStudentGrades(models.Model):
    _name = 'op.student.grades'

    student_id = fields.Many2one('op.student', string='Student', required=True)
    grade = fields.Float(string='Grade', default=0.0)
    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')


class OpSubject(models.Model):
    _inherit = 'op.subject'

    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')


