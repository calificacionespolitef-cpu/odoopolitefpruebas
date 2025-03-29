# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError


class OpeneducatEvaluation(models.Model):
    _name = 'op.evaluation'
    _description = 'openeducat_evaluation.openeducat_evaluation'
    _inherit = ['portal.mixin', 'mail.thread']

    name = fields.Char()
    course_id = fields.Many2one(
        comodel_name='op.course',
        string='Course',
        required=False)
    batch_id = fields.Many2one(
        comodel_name='op.batch',
        string='Batch',
        required=False)

    admission_register_ids = fields.Many2many(
        comodel_name='op.admission.register',
        string='Admission Register ',
        required=False)

    description = fields.Text('Description', required=True)
    state = fields.Selection([
        ('draft', 'Draft'), ('publish', 'Published'),
        ('cancel', 'Cancel'),
    ], 'State', required=True, default='draft', tracking=True)
    subject_ids = fields.One2many(
        comodel_name='op.subject',
        inverse_name='eval_id',
        string='Subjects',
        readonly=True,
        required=False)
    faculty_id = fields.Many2one(
        'op.faculty', 'Faculty', default=lambda self: self.env[
            'op.faculty'].search([('user_id', '=', self.env.uid)]),
        required=True)
    eval_lines = fields.One2many(
        comodel_name='evaluation.lines',
        inverse_name='course_id',
        string='Lines',
        required=False)

    subject_eval_ids = fields.One2many(
        comodel_name='subject.eval',
        inverse_name='object_evaluation_id',
        string='Subject eval',
        required=False)

    academic_year_id = fields.Many2one(
        comodel_name='op.academic.year',
        string='Academic Year',
        required=False)
    type = fields.Selection(
        string='Type',
        selection=[('by_course', 'By Course'),
                   ('by_subjects', 'By Subjects'), ],
        default='by_subjects',
        required=True, )

    @api.onchange('course_id')
    def onchange_course_id(self):
        self.subject_ids = self.course_id.subject_ids

    def act_load_students(self):
        if self.type == 'by_course':
            if self.eval_lines:
                raise UserError(_('The students to be evaluated for the selected course have already been loaded'))
            else:
                obj_eval_lines = self.env['evaluation.lines']
                for admissions in self.admission_register_ids:
                    for admission in admissions.admission_ids:
                        obj_eval_lines.create({'course_id': self.id, 'student_id': admission.student_id.id})
        else:
            if self.subject_eval_ids:
                raise UserError(_('The students to be evaluated for the selected course have already been loaded'))
            else:
                obj_subject_eval_lines = self.env['subject.eval']
                for admissions in self.admission_register_ids:
                    for subject in self.subject_ids:
                        for admission in admissions.admission_ids:
                            obj_subject_eval_lines.create(
                                {'object_evaluation_id': self.id, 'student_id': admission.student_id.id,
                                 'subject_id': subject.id})

    def act_publish(self):
        result = self.state = 'publish'
        return result and result or False

    def act_finish(self):
        result = self.state = 'finish'
        return result and result or False

    def act_cancel(self):
        self.state = 'cancel'

    def act_set_to_draft(self):
        self.state = 'draft'


class EvaluationLines(models.Model):
    _name = 'evaluation.lines'
    _description = 'EvaluationLines'

    course_id = fields.Many2one(
        comodel_name='op.evaluation',
        string='Evaluation',
        required=False)

    student_id = fields.Many2one(
        comodel_name='op.student',
        string='Student',
        required=False)

    subject_ids = fields.One2many(related='course_id.subject_ids', string="Subjects")

    course_evaluation = fields.Float(
        string='Course Evaluation',
        required=False)
    state = fields.Selection([
        ('draft', 'Draft'), ('publish', 'Published'),
        ('cancel', 'Cancel'),
    ], 'State', required=True, default='draft', tracking=True)


class SubjectEval(models.Model):
    _name = 'subject.eval'
    _description = 'SobjectEval'

    course_id = fields.Many2one(
        comodel_name='op.evaluation',
        string='Evaluation',
        required=False)

    student_id = fields.Many2one(
        comodel_name='op.student',
        string='Student',
        required=False)

    subject_id = fields.Many2one(
        comodel_name='op.subject',
        string='Subject',
        required=False)

    eval = fields.Float(
        string=' Evaluation',
        required=False)

    object_evaluation_id = fields.Many2one(
        comodel_name='op.evaluation',
        string='Oject Evaluation',
        required=False)

    state = fields.Selection([
        ('draft', 'Draft'), ('publish', 'Published'),
        ('cancel', 'Cancel'),
    ], 'State', required=True, default='draft', tracking=True)


class Subject(models.Model):
    _inherit = 'op.subject'

    eval_id = fields.Many2one(
        comodel_name='op.evaluation',
        string='Evaluation',
        required=False)
