# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

from odoo import fields, models, api, _


class CreateSubTasks(models.TransientModel):
    _name = 'create.sub.tasks'
    _description = 'Create Subtask'

    def create_sub_tasks(self):
        for line_id in self.subtask_line_ids:
            self.task_id.copy({'name': line_id.name,
                               'user_id': line_id.user_id and line_id.user_id.id or False,
                               'description': line_id.description or '',
                               'date_deadline': line_id.deadline or False,
                               'parent_id': self.task_id and self.task_id.id or False})
        return self.task_id.action_subtask()

    subtask_line_ids = fields.One2many('create.sub.tasks.lines', 'parent_id', string='Subtask Lines')
    task_id = fields.Many2one('project.task', string='Task')


class CreateSubTasksLines(models.TransientModel):
    _name = 'create.sub.tasks.lines'
    _description = 'Create Subtask Lines'

    name = fields.Char(string='Name', required=True)
    user_id = fields.Many2one('res.users', string='Assign To', required=True)
    description = fields.Text(string='Description')
    deadline = fields.Date(string='Deadline')
    parent_id = fields.Many2one('create.sub.tasks', string='Parent')

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
