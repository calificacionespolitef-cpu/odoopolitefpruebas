# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

from odoo import models, api

class MailComposer(models.TransientModel):
    _inherit = 'mail.compose.message'

    @api.onchange('template_id')
    def onchange_template_id_wrapper(self):
        res = super(MailComposer, self).onchange_template_id_wrapper()
        model = self._context.get('default_model')
        if model == 'project.task':
            rec_id = self._context.get('default_res_id')
            if model and rec_id:
                attachment_ids = self.env['ir.attachment'].search([('res_id', '=', int(rec_id)), ('res_model', '=', str(model))])
                if attachment_ids:
                    all_attachments = self.attachment_ids.ids
                    for attachment in attachment_ids:
                        all_attachments.append(attachment.id)
                    all_attachments = list(set(all_attachments))
                    self.attachment_ids = all_attachments
        return res

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4: