# -*- coding: utf-8 -*-
###############################################################################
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
###############################################################################

from odoo import models, fields


class FeesDetailedDistributionWizard(models.TransientModel):
    _name = "fees.detailed.distribution.wizard"
    _description = "Wizard For Fees Detailed Distribution"

    products_filter_ids = fields.Many2many('product.product', string='Productos', required=True)

    def load_percents(self):
        total = 0.0
        for product in self.products_filter_ids:
            total += product.lst_price

        line_ids = []
        objeto = self.env['op.fees.terms'].search([('id', '=', self.env.context.get('active_id'))])
        objeto.write({'line_ids': [(5, 0, 0)]})
        for prod in self.products_filter_ids:
            percent_rep = round((prod.lst_price * 100 / total), 3)
            fees_element_line = self.env['op.fees.element'].create({'product_id': prod.id,
                                                                    'value': 100})
            fees = self.env['op.fees.terms.line'].create({'due_days': 0,
                                                          'value': percent_rep,
                                                          'percent_affected': False,
                                                          'fees_element_line': [(6, 0, [fees_element_line.id])],
                                                          'fees_id': objeto.id})
            line_ids.append(fees.id)


