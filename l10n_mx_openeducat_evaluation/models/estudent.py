# -*- coding: utf-8 -*-

from odoo import models, fields, api


class OpStudent(models.Model):
    _inherit = 'op.student'

    op_evaluation_ids = fields.One2many('op.evaluation', 'student_id', string='Evaluations')
