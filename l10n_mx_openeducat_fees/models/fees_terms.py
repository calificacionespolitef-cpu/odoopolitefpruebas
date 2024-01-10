# -*- coding: utf-8 -*-
##############################################################################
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
##############################################################################

from odoo import models, api, fields, exceptions, _


# class OpFeesTermsLine(models.Model):
#     _name = "op.fees.terms.line"
#     _rec_name = "due_days"
#     _description = "Fees Details Line"
#
#     due_days = fields.Integer('Due Days')
#     due_date = fields.Date('Due Date')
#     value = fields.Float('Value (%)')
#     fees_element_line = fields.One2many("op.fees.element",
#                                         "fees_terms_line_id", "Fees Elements")
#     fees_id = fields.Many2one('op.fees.terms', 'Fees')


class OpFeesTerms(models.Model):
    _inherit = "op.fees.terms"

    # name = fields.Char('Fees Terms', required=True)
    # active = fields.Boolean('Active', default=True)
    # fees_terms = fields.Selection([('fixed_days', 'Fixed Fees of Days'),
    #                                ('fixed_date', 'Fixed Fees of Dates')],
    #                               string='Term Type', default='fixed_days')
    # note = fields.Text('Description')
    # company_id = fields.Many2one('res.company', 'Company', required=True,
    #                              default=lambda s: s.env.user.company_id)
    # no_days = fields.Integer('No of Days')
    # day_type = fields.Selection([('before', 'Before'), ('after', 'After')],
    #                             'Type')
    # line_ids = fields.One2many('op.fees.terms.line', 'fees_id', 'Terms')
    # discount = fields.Float(string='Discount (%)',
    #                         digits='Discount', default=0.0)

    def calculate_fees_term_line(self):
        fees_element_line = self.env['op.fees.element'].create({'product_id': 1,
                                                                'value': 100})
        line = self.env['op.fees.terms.line'].create({'due_days': 0,
                                                     'value': 100,
                                                     'percent_affected': False,
                                                     'fees_element_line': [(6, 0, [fees_element_line.id])]})
        self.line_ids = [(6, False, [line.id])]

        return {
            'type': 'ir.actions.act_window',
            'name': _('Distribucion Porcentual'),
            'res_model': 'fees.detailed.distribution.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_id': self.id},
            'views': [[False, 'form']]
        }


    @api.model
    def create(self, vals):
        res = super(OpFeesTerms, self).create(vals)
        if not res.line_ids:
            raise exceptions.AccessError(_("Fees Terms must be Required!"))
        total = 0.0
        for line in res.line_ids:
            if line.value:
                total += line.value
        if total != 100.0:
            raise exceptions.AccessError(
                _("Fees terms must be divided as such sum up in 100%"))
        return res


# class OpStudentCourseInherit(models.Model):
#     _inherit = "op.student.course"
#
#     fees_term_id = fields.Many2one('op.fees.terms', string='Fees Term')
#     fees_start_date = fields.Date('Fees Start Date')
