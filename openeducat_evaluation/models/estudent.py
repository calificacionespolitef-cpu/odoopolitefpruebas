# -*- coding: utf-8 -*-

from odoo import models, fields, api


class OpeneducatEstudent(models.Model):
    _inherit = 'op.student'

    course_id = fields.Many2one(
        comodel_name='op.course',
        string='Course',
        required=False)
    batch_id = fields.Many2one(
        comodel_name='op.batch',
        string='Batch',
        required=False)
    course_evaluation_ids = fields.One2many(
        comodel_name='evaluation.lines',
        inverse_name='student_id',
        string='Evaluations',
        required=False)
