# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

from odoo import models, fields


class UpdateTask(models.TransientModel):
    _name = 'update.project'
    select_id = fields.Selection([('users_id','Update Assigned to for Selected Task'),('date','Update Date to for Selected Task'),('tags_ids','Update Tags to for Selected Task'),('stage_id','Update Status to for Selected Task')],string="Action")
    
    user_id = fields.Many2one('res.users',string='Assigned to')
    date_deadline = fields.Date(string='Date')
    tag_ids = fields.Many2many('project.tags',string='Tag')
    stage_id = fields.Many2one('project.task.type',string='Status')
    
    def update_values(self):
        active_id = self._context.get('active_ids')
        for line in self.env['project.task'].browse(active_id):
        	if self.select_id == 'users_id' :
        		line.user_id = self.user_id
        	if self.select_id == 'date':
        		line.date_deadline = self.date_deadline
        	if self.select_id == 'tags_ids':
        		line.tag_ids = [(6,0,self.tag_ids.ids)]
        	if self.select_id == 'stage_id':
        		line.stage_id = self.stage_id     
        
        
     
