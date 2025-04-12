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

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class WizardAppLateInterest(models.TransientModel):
    _name = 'wizard.app.late.interest'
    _description = "Aplicacion Interes de Demora"

    # admission_register_id = fields.Many2one('op.admission.register', string='Course/Admission')
    academic_year_id = fields.Many2one('op.academic.year', string='Año Acádemico', required=True)
    # admission_register_id = fields.Many2one('op.admission.register', string='Admision')
    admission_register_ids = fields.Many2many('op.admission.register', string='Admision')
    vencida_desde = fields.Date(string='Vencida desde', required=True)
    vencida_hasta = fields.Date(string='Vencida hasta', required=True)
    # learning_level_id = fields.Many2one('op.learning.levels', string='Nivel de enseñanza')
    # tipo_seleccion = fields.Selection([('admission', 'admission'), ('academic_year', 'academic_year'), ('learning_level', 'learning_level')], string='Tipo eleccion')

    def actualizar_interes(self):
        admissions_process = self.env['op.admission.register'].search([('academic_years_id', '=', self.academic_year_id.id)])
        if len(self.admission_register_ids) > 0:
            admissions_process = self.env['op.admission.register'].search([('id', 'in', self.admission_register_ids.ids)])

        for adm in admissions_process:
            if adm.fees_term_id.percentage_interest == 'Tiene':
                for app in adm.admission_ids:
                    if app.student_id.state == 'Al corriente' or app.student_id.state == 'Baja temporal':
                        # Buscar las deudas del estudiante
                        for fact in app.student_id.pending_payment_ids:
                            if fields.Date().from_string(self.vencida_desde) <= fields.Date().from_string(fact.invoice_id.invoice_date_due) <= fields.Date().from_string(self.vencida_hasta):
                                amount_interest = 0.0
                                count_invoice_line = 0
                                for line in fact.invoice_id.invoice_line_ids:
                                    for fees_term in adm.fees_term_id.line_ids:
                                        if fees_term.product_id.id == line.product_id.id:
                                            amount_interest = fees_term.late_interest
                                    if line.product_id.name == 'Interes de demora':
                                        count_invoice_line += 1
                                        if line.price_unit == 0.0 and amount_interest > 0.00:
                                            fact.invoice_id.write({'state': 'draft'})
                                            line.unlink()
                                            line_elements = []
                                            product = self.env['product.product'].search(
                                                [('name', '=', 'Interes de demora')])
                                            account_id = False
                                            if product.property_account_income_id:
                                                account_id = product.property_account_income_id.id
                                            if not account_id:
                                                account_id = product.categ_id.property_account_income_categ_id.id
                                            if not account_id:
                                                raise UserError(
                                                    _('There is no income account defined for this product: "%s".'
                                                      'You may have to install a chart of account from Accounting'
                                                      ' app, settings menu.') % product.name)
                                            line_values = {'name': product.name,
                                                           'account_id': account_id,
                                                           'price_unit': amount_interest,
                                                           'quantity': 1.0,
                                                           'discount': False,
                                                           'product_uom_id': product.uom_id.id,
                                                           'product_id': product.id}
                                            line_elements.append((0, 0, line_values))
                                            fact.invoice_id.write({'state': 'posted'})
                                # Create an invoice line with the required product Interes de demora
                                product = self.env['product.product'].search(
                                    [('name', '=', 'Interes de demora')])
                                account_id = False
                                if product.property_account_income_id:
                                    account_id = product.property_account_income_id.id
                                if not account_id:
                                    account_id = product.categ_id.property_account_income_categ_id.id
                                if not account_id:
                                    raise UserError(
                                        _('There is no income account defined for this product: "%s".'
                                          'You may have to install a chart of account from Accounting'
                                          ' app, settings menu.') % product.name)
                                # Add one line per month late
                                invoice_date_due = fields.Date().from_string(fact.invoice_id.invoice_date_due)
                                today = fields.Date().from_string(fields.Date().today())
                                diff_months = today - invoice_date_due

                                if (diff_months.days / 30) - count_invoice_line > 0:
                                    x = int(diff_months.days / 30) - count_invoice_line
                                    if (float(diff_months.days / 30) - count_invoice_line) > 0.0:
                                        x = x + 1
                                    line_elements = []
                                    while x >= 1:
                                        line_values = {'name': product.name,
                                                       # 'origin': student.gr_no,
                                                       'account_id': account_id,
                                                       'price_unit': amount_interest,
                                                       'quantity': 1.0,
                                                       'discount': False,
                                                       'product_uom_id': product.uom_id.id,
                                                       'product_id': product.id}
                                        line_elements.append((0, 0, line_values))
                                        x = x - 1
                                    fact.invoice_id.write({'state': 'draft'})
                                    fact.invoice_id.write({'invoice_line_ids': line_elements})
                                    fact.invoice_id.write({'state': 'posted'})



