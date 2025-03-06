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
from dateutil.relativedelta import relativedelta

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class OpStudentCourseAux(models.Model):
    _name = "op.student.course.aux"
    # _description = "Student Course Details"
    # _inherit = "mail.thread"
    # _rec_name = 'student_id'
    #
    name = fields.Many2one('op.course', 'Course')
    op_student_id = fields.Many2one('op.student')


class AcademicYearAux(models.Model):
    _name = 'op.academic.year.aux'

    name = fields.Many2one('op.academic.year', 'Academic Year')
    op_student_id = fields.Many2one('op.student')


class OpStudent(models.Model):
    _inherit = "op.student"
    _order = 'last_name ASC'

    academic_year_ids = fields.One2many('op.academic.year.aux', 'op_student_id',
                                        string='Academic Year', compute='_compute_academic_year', search='_value_search')
    course_ids = fields.One2many('op.student.course.aux', 'op_student_id',
                                 string='Course', compute='_compute_course_ids', search='_value_search_course')
    pending_payment_ids = fields.One2many('op.student.fees.details', 'op_student_id', string='Pending Payments', compute='_compute_pending_payments')

    debt = fields.Float(string='Debt', compute='_compute_debt')

    state = fields.Selection([('Al corriente', 'Activo'),
                              ('Baja temporal', 'Baja temporal'),
                              ('Baja definitiva', 'Baja definitiva'),
                              ('Egresado', 'Egresado')], string='State', default='Al corriente')
    payments_ids = fields.One2many('account.payment', 'op_student_id', string='Payments', compute='_compute_payments')
    view_payments = fields.Boolean('View Payments', default=True)
    observations = fields.Text(string='Observations')

    birth_paper = fields.Boolean(string='Acta de nacimiento')
    curp_paper = fields.Boolean(string='Documento Curp')
    certified_high_paper = fields.Boolean(string='Certificado Secundaria')
    certified_prepa_paper = fields.Boolean(string='Certificado Preparatoria')
    letter_valida_certified = fields.Boolean(string='Carta Validacion Certif.')

    # CURP para uso de usuario
    curp = fields.Char('CURP', compute='_compute_curp')

    @api.onchange('letter_valida_certified')
    def _onchange_letter_valida_certified(self):
        if self.gr_no:
            number = self.gr_no[0] + 'D' + self.gr_no[1:]
            admission = self.env['op.admission'].search([('application_number', '=', number)])
            if len(admission) > 0:
                admission.write({'letter_valida_certified': self.letter_valida_certified})

    @api.onchange('birth_paper')
    def _onchange_birth_paper(self):
        if self.gr_no:
            number = self.gr_no[0] + 'D' + self.gr_no[1:]
            admission = self.env['op.admission'].search([('application_number', '=', number)])
            if len(admission) > 0:
                admission.write({'birth_paper': self.birth_paper})

    @api.onchange('curp_paper')
    def _onchange_curp_paper(self):
        if self.gr_no:
            number = self.gr_no[0] + 'D' + self.gr_no[1:]
            admission = self.env['op.admission'].search([('application_number', '=', number)])
            if len(admission) > 0:
                admission.write({'curp_paper': self.curp_paper})

    @api.onchange('certified_high_paper')
    def _onchange_certified_high_paper(self):
        if self.gr_no:
            number = self.gr_no[0] + 'D' + self.gr_no[1:]
            admission = self.env['op.admission'].search([('application_number', '=', number)])
            if len(admission) > 0:
                admission.write({'certified_high_paper': self.certified_high_paper})

    @api.onchange('certified_prepa_paper')
    def _onchange_certified_prepa_paper(self):
        if self.gr_no:
            number = self.gr_no[0] + 'D' + self.gr_no[1:]
            admission = self.env['op.admission'].search([('application_number', '=', number)])
            if len(admission) > 0:
                admission.write({'certified_prepa_paper': self.certified_prepa_paper})

    def _compute_academic_year(self):
        for student in self:
            # academic_years = [(6, False, [])]
            # course_id = [(6, 0, [])]
            ids_academic_years = []
            if student.course_detail_ids:
                for course_detail in student.course_detail_ids:
                    create_id = self.env['op.academic.year.aux'].create({'name': course_detail.academic_years_id.id,
                                                             'op_student_id': student.id})
                    ids_academic_years.append(create_id.id)

            student.academic_year_ids = [(6, False, ids_academic_years)]

    def _compute_course_ids(self):
        for student in self:
            course_detail_ids = []
            if student.course_detail_ids:
                for course_detail in student.course_detail_ids:
                    create_id = self.env['op.student.course.aux'].create({'name': course_detail.batch_id.course_id.id,
                                                                        'op_student_id': student.id})
                    course_detail_ids.append(create_id.id)
                    # course_id.append((0, 0, {'name': course_detail.course_id.id,
                    #                          'op_student_id': student.ids}))
            student.course_ids = [(6, False, course_detail_ids)]

    def _compute_pending_payments(self):
        for student in self:
            pending_payments = []
            if student.fees_detail_ids:
                for fees_detail in student.fees_detail_ids:
                    if fees_detail.invoice_id.payment_state == 'not_paid' and fees_detail.invoice_state not in ['draft', 'cancel']:
                        pending_payments.append(fees_detail.id)
            student.pending_payment_ids = [(6, False, pending_payments)]

    def _compute_payments(self):
        for student in self:
            payments = []
            payments_move = self.env['account.payment'].search([('partner_id', '=', student.partner_id.id),
                                                                ('state', '=', 'posted')],
                                                               order='date DESC')
            for pay in payments_move:
                payments.append(pay.id)
            student.payments_ids = [(6, False, payments)]

# Actualizacion, para que el Campo Debt NO muestre Cantidad "0", cuando se realiza un pago parcial

#    def _compute_debt(self):
#        for record in self:
#            if record.fees_detail_ids:
#                debt = 0.0
#                for fees in record.fees_detail_ids:
#                    if fees.invoice_id.payment_state == 'not_paid' and fees.invoice_state not in ['draft', 'cancel']:
#                        if fees.invoice_id.invoice_date_due <= fields.Date().today():
#                            debt += fees.invoice_id.amount_total
#                record.debt = debt
#            else:
#                record.debt = 0.0

# Modificado por Guillermo Sanchez 5 Diciembre 2024

    def _compute_debt(self):
    	for record in self:
        	debt = 0.0
        	if record.fees_detail_ids:
            		for fees in record.fees_detail_ids:
                		invoice = fees.invoice_id
                		# Validar que la factura esté pendiente de pago y vencida
                		if (
	                    	    	invoice 
                    			and invoice.payment_state not in ['paid', 'in_payment']
                    			and invoice.state not in ['draft', 'cancel']
                    			and invoice.invoice_date_due <= fields.Date.today()  # Solo facturas vencidas
                		):
                    			# Sumar el monto restante
                    			debt += invoice.amount_residual
        	record.debt = debt
# Fin 5 Dic 2024 ########################################################################################################################



    def get_debt(self):
        action = self.env.ref('openducat_fees.'
                              'act_op_fees_element_view').read()[0]
        action['domain'] = [('student_id', 'in', self.ids)]
        return action

    def _value_search(self, operator, value):
        recs = self.search([]).filtered(lambda x: x.academic_year_ids)
        if recs:
            domain_id_list = []
            for rec in recs:
                for academic_year in rec.academic_year_ids:
                    academic_year_obj = self.env['op.academic.year'].search([('name', 'like', value)])
                    if academic_year.name.id in academic_year_obj.ids:
                        domain_id_list.append(rec.id)
            domain = [('id', 'in', domain_id_list)]
            return domain

    def _value_search_course(self, operator, value):
        recs = self.search([]).filtered(lambda x: x.course_ids)
        if recs:
            domain_id_list = []
            for rec in recs:
                for academic_year in rec.course_ids:
                    academic_year_obj = self.env['op.course'].search([('name', 'like', value)])
                    if academic_year.name.id in academic_year_obj.ids:
                        domain_id_list.append(rec.id)
            domain = [('id', 'in', domain_id_list)]
            return domain

    def delete_fees(self):
        for x in self.fees_detail_ids:
            if x.invoice_id:
                if x.invoice_id.payment_state == 'not_paid':
                    x.invoice_id.write({'state': 'draft'})
                    x.invoice_id.unlink()
                    x.unlink()

    def _get_name(self):
        name = ''
        if not self.middle_name:
            name = str(self.last_name) + " " + str(
                self.first_name
            )
        else:
            name = str(self.last_name) + " " + str(self.first_name) + " " + str(
                self.middle_name)
        return name

    def _compute_curp(self):
        for record in self:
            curp = ' '
            if len(record.course_detail_ids) > 0:
                admission = self.env['op.admission'].search([('student_id', '=', record.id)], order='id DESC',limit=1)
                for course in admission:
                    curp = course.curp
            record.curp = curp

    def create_student_user(self):
        user_group = self.env.ref("base.group_portal") or False
        users_res = self.env['res.users']
        for record in self:
            if not record.user_id:
                user_id = users_res.create({
                    'name': record.name,
                    'partner_id': record.partner_id.id,
                    'login': record.gr_no,
                    'password': record.curp,
                    'groups_id': user_group,
                    'is_student': True,
                    'tz': self._context.get('tz'),
                })
                record.user_id = user_id
            else:
                record.user_id.write({
                    'name': record.name,
                    'partner_id': record.partner_id.id,
                    'login': record.gr_no,
                    'password': record.curp,
                    'groups_id': user_group,
                    'is_student': True,
                    'tz': self._context.get('tz'),
                })



class AccountPayment(models.Model):
    _inherit = 'account.payment'

    op_student_id = fields.Many2one('op.student')

    def action_get_payment(self):
        value = True
        if self.id:
            form_view = self.env.ref('account.view_account_payment_form')
            tree_view = self.env.ref('account.view_account_payment_tree')
            value = {
                'domain': str([('id', '=', self.id)]),
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'account.payment',
                'view_id': False,
                'views': [(form_view and form_view.id or False, 'form'),
                          (tree_view and tree_view.id or False, 'tree')],
                'type': 'ir.actions.act_window',
                'res_id': self.id,
                'target': 'current',
                'nodestroy': True
            }
        return value

    def action_get_report_template(self):
        return self.env.ref('account.action_report_payment_receipt').with_context(
            landscape=True).report_action(self)
        # template = self.env.ref('account.action_report_payment_receipt', raise_if_not_found=False)
        #
        # return template.id if template else False


class OpStudentFeesDetails(models.Model):
    _inherit = "op.student.fees.details"
    _order = 'date ASC'

    op_student_id = fields.Many2one('op.student')
    invoice_payment_state = fields.Selection(related="invoice_id.payment_state",
                                             string='Payment Status',
                                             readonly=True)
    x_id = fields.Many2one('wizard.op.student.multi.invoice')
    before_payment_reference = fields.Char(string='Reference to pay')
    admission_register_id = fields.Many2one('op.admission.register', string='Admission')

    def get_invoice(self):
        """ Create invoice for fee payment process of student """
        inv_obj = self.env['account.move']
        partner_id = self.student_id.partner_id
        # student = self.student_id
        account_id = False
        product = self.product_id
        date = fields.Date().from_string(self.date) - relativedelta(days=15)
        if product.property_account_income_id:
            account_id = product.property_account_income_id.id
        if not account_id:
            account_id = product.categ_id.property_account_income_categ_id.id
        if not account_id:
            raise UserError(
                _('There is no income account defined for this product: "%s".'
                  'You may have to install a chart of account from Accounting'
                  ' app, settings menu.') % product.name)
        if self.amount <= 0.00:
            raise UserError(
                _('The value of the deposit amount must be positive.'))
        else:
            amount = self.amount
            name = product.name
        invoice = inv_obj.create({
            # 'partner_id': student.name,
            'move_type': 'out_invoice',
            'partner_id': partner_id.id,

        })
        element_id = self.env['op.fees.element'].search([
            ('fees_terms_line_id', '=', self.fees_line_id.id)])
        for records in element_id:
            if records:
                discount = False
                date = records.fees_terms_line_id.due_date
                if self.fees_line_id.percent_affected:
                    discount = self.discount
                line_values = {'name': records.product_id.name,
                               'account_id': account_id,
                               'price_unit': records.value * self.amount / 100,
                               'quantity': 1.0,
                               'discount': discount,
                               'product_uom_id': records.product_id.uom_id.id,
                               'product_id': records.product_id.id, }
                invoice.write({'invoice_line_ids': [(0, 0, line_values)]})

        if not element_id:
            discount = False
            if self.fees_line_id.percent_affected:
                discount = (self.amount / 100) * self.discount/100
            line_values = {'name': name,
                           # 'origin': student.gr_no,
                           'account_id': account_id,
                           'price_unit': amount,
                           'quantity': 1.0,
                           'discount': self.discount or False,
                           'product_uom_id': product.uom_id.id,
                           'product_id': product.id}
            invoice.write({'invoice_line_ids': [(0, 0, line_values)]})

        invoice._compute_invoice_taxes_by_group()
        # invoice.write({'amount_interest': 0.0})
        self.state = 'invoice'
        invoice.write({'invoice_date': self.date})
        invoice.write({'invoice_date_due': self.date})
        invoice.write({'before_payment_reference': self.before_payment_reference})
        invoice.write({'state': 'posted'})
        self.invoice_id = invoice.id
        return True

    def action_invoice_sent(self):
        return self.env.ref('account.account_invoices').with_context(
            landscape=True).report_action(self.invoice_id)

    def _compute_invoice_description(self):
        for detail in self:
            description = ''
            obj_invoice_line = detail.invoice_id.invoice_line_ids
            count = 0
            for line in obj_invoice_line:
                if count < 2:
                    description = description + '-' + line.product_id.name
                count += 1
            detail.invoice_description = description


class OpFeesTerms(models.Model):
    _inherit = "op.fees.terms"

    # percentage_interest = fields.Float('Interest (%)')
    percentage_interest = fields.Selection([('Tiene', 'Tiene'), ('No tiene', 'No tiene')], string='Interés')
    product_id = fields.Many2one(
        'product.product', 'Precio del curso', required=True,
        domain=[('type', '=', 'service')])
    op_fees_terms_category_id = fields.Many2one('op.fees.terms.category', string='Categoria')


class OpFeesTermsCategory(models.Model):
    _name = 'op.fees.terms.category'

    name = fields.Char(string='Categoria')


class OpFeesTermsLine(models.Model):
    _inherit = "op.fees.terms.line"
    _description = "Fees Details Line"

    percent_affected = fields.Boolean(string='Percent affected')


class AccountEdiDocument(models.Model):
    _inherit = 'account.edi.document'

    def action_export_xml(self):
        return


class AccountMove(models.Model):
    _inherit = 'account.move'

    interest = fields.Boolean('Interest', default=False)
    interest_store = fields.Boolean('Interest Store', default=False)

    def _compute_interest(self):
        if self.invoice_date_due:
            if self.invoice_date_due < fields.Date().today() and self.payment_state != 'paid' and not self.interest_store:
                amount_interest = 0.0
                for invoice_line in self.invoice_line_ids:
                    product_id = invoice_line.product_id.id
                    fees_terms = self.env['op.fees.terms'].search([('percentage_interest', '=', 'Tiene')])
                    for term in fees_terms:
                        for line in term.line_ids:
                            for fees_line in line.fees_element_line:
                                if fees_line.product_id.id == product_id:
                                    # amount_interest = invoice_line.price_unit * term.percentage_interest/100
                                    amount_interest = line.late_interest
                # Create an invoice line with the required product Interes de demora
                product = self.env['product.product'].search([('name', '=', 'Interes de demora')])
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
                invoice_date_due = fields.Date().from_string(self.invoice_date_due)
                today = fields.Date().from_string(fields.Date().today())
                diff_months = today - invoice_date_due
                if diff_months.days/30 > 0.0:
                    x = int(diff_months.days / 30)
                    if diff_months.days/30 > 0.0:
                        x = int((diff_months.days/30) + 1)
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
                    self.write({'invoice_line_ids': line_elements})
                self.interest = True
                self.interest_store = True
            elif self.interest_store:
                self.interest = True
                # Buscar la diferencia entre los productos ya puestos y el tiempo que hace del vencimiento
                # para incorporar los nuevos productos INTERES DE DEMORA.
                if self.invoice_date_due < fields.Date().today() and self.payment_state != 'paid':
                    amount_interest = 0.0
                    count_invoice_line = 0
                    for invoice_line in self.invoice_line_ids:
                        product_id = invoice_line.product_id.id
                        fees_terms = self.env['op.fees.terms'].search([('percentage_interest', '=', 'Tiene')])
                        for term in fees_terms:
                            for line in term.line_ids:
                                for fees_line in line.fees_element_line:
                                    if fees_line.product_id.id == product_id:
                                        amount_interest = line.late_interest
                                        # amount_interest = invoice_line.price_unit * term.percentage_interest / 100

                        if invoice_line.product_id.name == 'Interes de demora':
                            count_invoice_line += 1
                    # Create an invoice line with the required product Interes de demora
                    product = self.env['product.product'].search([('name', '=', 'Interes de demora')])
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

                    invoice_date_due = fields.Date().from_string(self.invoice_date_due)
                    today = fields.Date().from_string(fields.Date().today())
                    diff_months = today - invoice_date_due

                    if (diff_months.days/30) - count_invoice_line > 0:
                        x = int(diff_months.days / 30) - count_invoice_line
                        if (float(diff_months.days/30) - count_invoice_line) > 0.0:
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
                        self.write({'invoice_line_ids': line_elements})
            else:
                self.interest = False

    def _cron_interest_amount(self):
        accounts = self.search([('move_type', '=', 'out_invoice'),
                                ('state', '=', 'posted'),
                                ('payment_state', 'in', ['not_paid']),
                                ('invoice_date_due', '<=', fields.Date().today())], order='id DESC', limit=100)
        for record in accounts:
            if record.invoice_date_due and not record.interest_store:
                if fields.Date().from_string(record.invoice_date_due) <= fields.Date().from_string(fields.Date().today()) and record.payment_state != 'paid':
                    amount_interest = 0.0
                    for invoice_line in record.invoice_line_ids:
                        product_id = invoice_line.product_id.id
                        fees_terms = record.env['op.fees.terms'].search([('percentage_interest', '=', 'Tiene')])
                        for term in fees_terms:
                            for line in term.line_ids:
                                for fees_line in line.fees_element_line:
                                    if fees_line.product_id.id == product_id:
                                        # amount_interest = invoice_line.price_unit * term.percentage_interest/100
                                        amount_interest = line.late_interest
                    # Create an invoice line with the required product Interes de demora
                    product = self.env['product.product'].search([('name', '=', 'Interes de demora')])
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
                    invoice_date_due = fields.Date().from_string(record.invoice_date_due)
                    today = fields.Date().from_string(fields.Date().today())
                    diff_months = today - invoice_date_due
                    if diff_months.days/30 > 0.0:
                        x = int(diff_months.days / 30)
                        if diff_months.days/30 > 0.0:
                            x = int((diff_months.days/30) + 1)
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
                        record.write({'state': 'draft'})
                        record.write({'invoice_line_ids': line_elements})
                        record.write({'state': 'posted'})
                    record.interest = True
                    record.interest_store = True
                elif record.interest_store:
                    record.interest = True
                    # Buscar la diferencia entre los productos ya puestos y el tiempo que hace del vencimiento
                    # para incorporar los nuevos productos INTERES DE DEMORA.
                    if record.invoice_date_due <= fields.Date().today() and record.payment_state != 'paid':
                        amount_interest = 0.0
                        count_invoice_line = 0
                        for invoice_line in record.invoice_line_ids:
                            product_id = invoice_line.product_id.id
                            fees_terms = self.env['op.fees.terms'].search([('percentage_interest', '=', 'Tiene')])
                            for term in fees_terms:
                                for line in term.line_ids:
                                    for fees_line in line.fees_element_line:
                                        if fees_line.product_id.id == product_id:
                                            amount_interest = line.late_interest
                                            # amount_interest = invoice_line.price_unit * term.percentage_interest / 100

                            if invoice_line.product_id.name == 'Interes de demora':
                                count_invoice_line += 1
                        # Create an invoice line with the required product Interes de demora
                        product = self.env['product.product'].search([('name', '=', 'Interes de demora')])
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

                        invoice_date_due = fields.Date().from_string(record.invoice_date_due)
                        today = fields.Date().from_string(fields.Date().today())
                        diff_months = today - invoice_date_due

                        if (diff_months.days/30) - count_invoice_line > 0:
                            x = int(diff_months.days / 30) - count_invoice_line
                            if (float(diff_months.days/30) - count_invoice_line) > 0.0:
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
                            record.write({'state': 'draft'})
                            record.write({'invoice_line_ids': line_elements})
                            record.write({'state': 'posted'})
                else:
                    record.interest = False




