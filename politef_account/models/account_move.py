# -*- coding: utf-8 -*-
import logging

#from l10n_mx_openeducat_core.models import student
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'
    
    partner_id = fields.Many2one('res.partner', readonly=True, tracking=True,
        states={'draft': [('readonly', False)]},
        check_company=True,
        string='Partner', change_default=True)
    
    resp_invoice = fields.Char(string=_('Invoice Manager'))
    curp = fields.Char(string=_('Curp'),compute='_compute_curp')
    cursos_ids = fields.Many2many('op.course', string='Father Courses',domain="allowed_id")
    allowed_id =  fields.Binary(string="tag domain", compute="_compute_allowed_id")
    
    @api.depends('partner_id')
    def _compute_allowed_id(self):
        id_list = []
        for rec in self:
            student = self.get_student(rec.partner_id)
            if student:
                for coures in student.course_detail_ids:
                    id_list.append(coures.course_id.id)
                if id_list:
                    rec.allowed_id = [('id', 'in', id_list)]
                else: 
                    rec.allowed_id = []
            else:
                rec.allowed_id = []
    
    @api.depends('partner_id')
    def _compute_curp(self):
        student = self.env['op.student']
        admision = self.env['op.admission']
        for rec in self:
            if  rec.partner_id:
                student = student.search([('partner_id','=',rec.partner_id.id)])
                if student:
                    admision = admision.search([('student_id','=',student.id)])
                    if  admision:
                        rec.curp = admision.curp
                    else:
                        rec.curp = ""
                else:
                    rec.curp = ""
            else:
                rec.curp = ""
                
    def get_student(self,partner_id):
        student = self.env['op.student']
        admision = self.env['op.admission']
        if partner_id:
            student = student.search([('partner_id','=',partner_id.id)])
        return student
    
