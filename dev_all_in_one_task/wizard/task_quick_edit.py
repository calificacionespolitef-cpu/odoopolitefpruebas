# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################
from odoo import models, api,fields

class task_quick_edit(models.TransientModel):
    _name = "task.quick.edit"
    _description = "Task Quick Edit"
    
    @api.model
    def default_get(self, fields):
        vals = super(task_quick_edit, self).default_get(fields)
        active_id = self._context.get('active_id') 
        task_id = self.env['project.task'].browse(active_id)
        vals.update({'name':task_id.name or '',
                     'user_id':task_id.user_id.id or False,
                     'tag_ids':task_id.tag_ids.ids or False,
                     'date_deadline':task_id.date_deadline or ''
                   })
        return vals
  
    name = fields.Char('Task',required="1")
    user_id = fields.Many2one('res.users',string="Assigned to")
    tag_ids = fields.Many2many('project.tags',string="Tags")
    date_deadline = fields.Date(string="Deadline")

    def confirm_task(self):
        active_id = self._context.get('active_id') 
        task_id = self.env['project.task'].browse(active_id)
        task_id.write({'name':self.name,
                      'user_id':self.user_id.id or False,
                      'tag_ids': [(6, 0, self.tag_ids.ids)] or False,
                      'date_deadline':self.date_deadline or '',
                      })
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
