# -*- coding: utf-8 -*-

import base64
import codecs
import json
import logging
from io import BytesIO

from odoo import api, fields, models, _

try:
    import xlwt
except ImportError:
    xlwt = None

BOM_MAP = {
    'utf-16le': codecs.BOM_UTF16_LE,
    'utf-16be': codecs.BOM_UTF16_BE,
    'utf-32le': codecs.BOM_UTF32_LE,
    'utf-32be': codecs.BOM_UTF32_BE,
}

try:
    import xlrd
    try:
        from xlrd import xlsx
    except ImportError:
        xlsx = None
except ImportError:
    xlrd = xlsx = None

try:
    from . import odf_ods_reader
except ImportError:
    odf_ods_reader = None

FILE_TYPE_DICT = {
    'text/csv': ('csv', True, None),
    'application/vnd.ms-excel': ('xls', xlrd, 'xlrd'),
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ('xlsx', xlsx, 'xlrd >= 1.0.0'),
    'application/vnd.oasis.opendocument.spreadsheet': ('ods', odf_ods_reader, 'odfpy')
}
EXTENSIONS = {
    '.' + ext: handler
    for mime, (ext, handler, req) in FILE_TYPE_DICT.items()
}
_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    before_payment_reference = fields.Char(string='Reference to Payment', index=True, copy=False,
                                           help="The reference to realize payments at the Bank.")

    @api.model_create_single
    def create(self, vals):
        valor = super(AccountMove, self).create(vals)
        if valor.move_type == 'out_invoice':
            partner = self.env['res.partner'].search([('id', '=', valor.partner_id.id)])
            if len(self.env['op.student'].search([('partner_id', '=', partner.id)])) > 0:
                # Agregar fee al historico de Pagos
                if len(valor.invoice_line_ids) > 0:
                    search_fee = self.env['op.student.fees.details'].search([('amount', '=', valor.amount_total),
                                                                             ('product_id', '=', valor.invoice_line_ids[0].product_id.id),
                                                                             ('student_id', '=', self.env['op.student'].search([('partner_id', '=', partner.id)]).id),
                                                                             ('state', '=', 'invoice')])
                    if len(search_fee) == 0:
                        if valor.invoice_date != False:
                            self.env['op.student.fees.details'].create({'invoice_id': valor.id,
                                                                        'amount': valor.amount_total,
                                                                        'date': valor.invoice_date,
                                                                        'product_id': valor.invoice_line_ids[0].product_id.id,
                                                                        'student_id': self.env['op.student'].search([('partner_id', '=', partner.id)]).id,
                                                                        'state': 'invoice'})
        return valor

    def write(self, vals):
        write = super(AccountMove, self).write(vals)
        if 'line_ids' in vals:
            if self.move_type == 'out_invoice':
                partner = self.env['res.partner'].search([('id', '=', self.partner_id.id)])
                if len(self.env['op.student'].search([('partner_id', '=', partner.id)])) > 0:
                    #Buscar si existe el fee
                    fee = self.env['op.student.fees.details'].search([('invoice_id', '=', self.id)])
                    # Agregar fee al historico de Pagos
                    if len(self.invoice_line_ids) > 0 and len(fee) == 0:
                        if self.invoice_date != False:
                            self.env['op.student.fees.details'].create({'invoice_id': self.id,
                                                                        'amount': self.amount_total,
                                                                        'date': self.invoice_date,
                                                                        'product_id': self.invoice_line_ids[
                                                                            0].product_id.id,
                                                                        'student_id': self.env['op.student'].search(
                                                                            [('partner_id', '=', partner.id)]).id,
                                                                        'state': 'invoice'})
        return write


class Product(models.Model):
    _inherit = "product.product"

    code_for_payment = fields.Char(string='Payment Code', related='product_tmpl_id.code_for_payment')


class ProductTemplate(models.Model):
    _inherit = "product.template"

    code_for_payment = fields.Char(string='Payment Code')


class LoadPaymentBankFile(models.Model):
    _name = 'load.payment.bank.file'
    _inherit = ['mail.thread', 'report.report_xlsx.abstract']
    _order = 'create_date DESC'

    file_upload = fields.Binary(string='Upload account state file')
    new_lines = fields.Integer(string='New Lines')
    updated_lines = fields.Integer(string='Updated Lines')
    error_lines = fields.Integer(string='Error Lines')
    # state_file = fields.Binary(string='Result state file')
    state_model_ids = fields.One2many('load.payment.bank.state.model', 'load_payment_bank_file_id',
                                      string='Result State')

    @api.model_create_single
    def create(self, vals):
        file_data = base64.b64decode(vals['file_upload'])
        workbook = xlrd.open_workbook(file_contents=file_data)
        list_of_sheetindex = workbook.sheet_names()
        rows = []
        for item in list_of_sheetindex:
            sheet = workbook.sheet_by_name(item)
            # for rowx, row in enumerate(map(sheet.row, range(sheet.nrows)), 1):
            for row in range(15, sheet.nrows):
                values = []
                for colx in range(0, 3):
                    if colx == 0:
                        values.append(int(sheet.cell_value(row, colx)))
                    if colx == 1:
                        values.append(str(sheet.cell_value(row, colx)))
                    if colx == 2:
                        values.append(float(sheet.cell_value(row, colx)))
                rows.append(values)

        # Read the rows array to add in model
        new_lines = 0
        modified_lines = 0
        no_reference_lines = 0
        rows_new = []
        rows_updated = []
        rows_no = []
        campos_show = []
        for r in rows:
            # Tomar la referencia del excel
            referencia_column = r[1].split(' ')
            date = xlrd.xldate_as_datetime(r[0], 0)
            # Buscar invoice
            invoice = self.env['account.move'].search([('before_payment_reference', '=', referencia_column[0])])

            student = False
            if len(invoice) == 0:
                    no_reference_lines += 1
                    state_model = self.env['load.payment.bank.state.model'].create({'student_id': student,
                                                                                    'state': 'Error',
                                                                                    'date': date,
                                                                                    'reference': referencia_column[0],
                                                                                    'amount': r[2],
                                                                                    'load_payment_bank_file_id': False,
                                                                                    'payment_id': False})
                    campos_show.append(state_model.id)
                    rows_no.append(r)
            else:
                if len(invoice._get_reconciled_invoices_partials()) > 0:
                    student = self.env['op.student'].search([('partner_id', '=', invoice.partner_id.id)])
                    no_reference_lines += 1

                    state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
                                                                                    'state': 'Ya conciliado',
                                                                                    'date': date,
                                                                                    'reference': referencia_column[0],
                                                                                    'amount': r[2],
                                                                                    'load_payment_bank_file_id': False,
                                                                                    'payment_id': False})
                    campos_show.append(state_model.id)
                    rows_no.append(r)
                    if invoice.payment_state == 'partial':
                        journal_bank = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
                        valores = {
                            'amount': r[2],
                            'currency_id': invoice.currency_id.id,
                            'journal_id': journal_bank.id,
                            'company_id': invoice.company_id.id,
                            'date': date,
                            'ref': invoice.name,
                            'partner_id': invoice.partner_id.id,
                        }
                        # Verificar si existe el pago
                        payment_existe = self.env['account.payment'].search([
                            ('amount', '=', valores['amount']),
                            ('ref', '=', valores['ref']),
                            ('partner_id', '=', valores['partner_id']),
                            ('date', '=', valores['date'])])
                        # Verificar si existe un pago con esa referencia para ese partner, pero no con el mismo valor.
                        payment_similar = self.env['account.payment'].search([
                            ('ref', '=', valores['ref']),
                            ('partner_id', '=', valores['partner_id'])])

                        if len(payment_existe) == 0 and len(payment_similar) > 0:
                            # Agregar otro pago y verificar si entre todos cubren la factura que debe estar partially_paid
                            modified_lines += 1
                            no_reference_lines -= 1
                            rows_updated.append(r)
                            payment = self.env['account.payment'].create(valores)
                            state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
                                                                                            'state': 'Actualizado',
                                                                                            'date': date,
                                                                                            'reference': referencia_column[0],
                                                                                            'amount': r[2],
                                                                                            'load_payment_bank_file_id': False,
                                                                                            'payment_id': payment.id})
                            campos_show.append(state_model.id)
                            # aux_payment = payment.amount
                            if payment:
                                if invoice.payment_state == 'partial':
                                    payment.action_post()
                                    to_reconcile_payments_widget_vals = json.loads(
                                        invoice.invoice_outstanding_credits_debits_widget)
                                    if to_reconcile_payments_widget_vals['outstanding']:
                                        for c in to_reconcile_payments_widget_vals['content']:
                                            if c['amount'] < invoice.amount_total:
                                                invoice.js_assign_outstanding_line(c['id'])

                else:
                    student = self.env['op.student'].search([('partner_id', '=', invoice.partner_id.id)])
                    journal_bank = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
                    valores = {
                        'amount': r[2],
                        'currency_id': invoice.currency_id.id,
                        'journal_id': journal_bank.id,
                        'company_id': invoice.company_id.id,
                        'date': date,
                        'ref': invoice.name,
                        'partner_id': invoice.partner_id.id,
                    }
                    # Verificar si existe el pago
                    payment_existe = self.env['account.payment'].search([
                        ('amount', '=', valores['amount']),
                        ('ref', '=', valores['ref']),
                        ('partner_id', '=', valores['partner_id']),
                        ('date', '=', valores['date'])])
                    # Verificar si existe un pago con esa referencia para ese partner, pero no con el mismo valor.
                    payment_similar = self.env['account.payment'].search([
                        ('ref', '=', valores['ref']),
                        ('partner_id', '=', valores['partner_id'])])

                    if len(payment_existe) == 0 and len(payment_similar) == 0:
                        # SI no existe el pago. Verificar si existe un pago anterior asociado a esa factura.
                        new_lines += 1
                        rows_new.append(r)
                        payment = self.env['account.payment'].create(valores)

                        state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
                                                                                        'state': 'Nuevo',
                                                                                        'date': date,
                                                                                        'reference': referencia_column[0],
                                                                                        'amount': r[2],
                                                                                        'load_payment_bank_file_id': False,
                                                                                        'payment_id': payment.id})
                        campos_show.append(state_model.id)
                        aux_payment = payment.amount
                        if payment:
                            # Montar idem al de abajo, para que haga los pagos parciales
                            # counter = 0
                            if invoice.payment_state == 'not_paid':
                                payment.action_post()
                                # template = payment.env.ref('account.mail_template_data_payment_receipt',
                                #                            raise_if_not_found=False)
                                # template.sudo().send_mail(payment.id, force_send=True)
                                if payment.amount == invoice.amount_total:
                                    invoice.write({'payment_id': payment.id,
                                                   'payment_state': 'paid'})
                                    to_reconcile_payments_widget_vals = json.loads(
                                        invoice.invoice_outstanding_credits_debits_widget)
                                    if to_reconcile_payments_widget_vals['outstanding']:
                                        for c in to_reconcile_payments_widget_vals['content']:
                                            if c['amount'] == invoice.amount_total:
                                                invoice.js_assign_outstanding_line(c['id'])

                                elif payment.amount < invoice.amount_total and invoice.payment_state == 'not_paid':
                                    invoice.write({'payment_id': payment.id,
                                                   'payment_state': 'partial'})
                                    to_reconcile_payments_widget_vals = json.loads(
                                        invoice.invoice_outstanding_credits_debits_widget)
                                    if to_reconcile_payments_widget_vals['outstanding']:
                                        for c in to_reconcile_payments_widget_vals['content']:
                                            if c['amount'] < invoice.amount_total:
                                                invoice.js_assign_outstanding_line(c['id'])

                    if len(payment_existe) == 0 and len(payment_similar) > 0:
                        # Agregar otro pago y verificar si entre todos cubren la factura que debe estar partially_paid
                        modified_lines += 1
                        rows_updated.append(r)
                        payment = self.env['account.payment'].create(valores)
                        state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
                                                                                        'state': 'Actualizado',
                                                                                        'date': date,
                                                                                        'reference': referencia_column[0],
                                                                                        'amount': r[2],
                                                                                        'load_payment_bank_file_id': False,
                                                                                        'payment_id': payment.id})
                        campos_show.append(state_model.id)
                        # aux_payment = payment.amount
                        if payment:
                            if invoice.payment_state == 'partial':
                                payment.action_post()
                                to_reconcile_payments_widget_vals = json.loads(
                                    invoice.invoice_outstanding_credits_debits_widget)
                                if to_reconcile_payments_widget_vals['outstanding']:
                                    for c in to_reconcile_payments_widget_vals['content']:
                                        if c['amount'] < invoice.amount_total:
                                            invoice.js_assign_outstanding_line(c['id'])

        # Aqui se carga el archivo y se contabilizan los valores para almacenar.
        # Se adjunta archivo al modelo como en las facturas xml.
        vals['new_lines'] = new_lines
        vals['updated_lines'] = modified_lines
        vals['error_lines'] = no_reference_lines
        vals['state_model_ids'] = [(6, False, campos_show)]

        return super(LoadPaymentBankFile, self).create(vals)

    def action_send_notification(self):
        for state_id in self.state_model_ids:
            template = state_id.payment_id.env.ref('account.mail_template_data_payment_receipt',
                                                    raise_if_not_found=False)
            template.sudo().send_mail(state_id.payment_id.id, force_send=True)

    # Review Attach and Send

    # def add_attachment(self, xml_element, auth, id_guia):
    #     buf = BytesIO()
    #     buf.write(xml_element.encode('utf-8'))
    #     document = base64.encodebytes(buf.getvalue())
    #     buf.close()
    #     ctx = self.env.context.copy()
    #     ctx.pop('default_type', False)
    #     attach = self.env['ir.attachment'].with_context(ctx).create(
    #         {
    #             'name': '{0}.xml'.format(auth['numeroAutorizacion']),
    #             'datas': document,
    #             'db_datas': document,
    #             'res_model': self._name,
    #             'res_id': id_guia,
    #             'type': 'binary'
    #         },
    #     )
    #     return attach
    #
    # def action_send_guide(self):
    #     for obj in self:
    #         if obj.picking_type_id.code == 'outgoing':
    #             continue
    #     to_process = self.env['sri.authorization'].search([
    #         ('guia_id', '=', self.id)
    #     ])
    #     for data in to_process:
    #         ambientepp = str(data.sri_authorization_code[23])
    #         if not data.processed:
    #             xml = DocumentXML()
    #             id_guia = data.guia_id.id
    #             auth, m = xml.request_authorization(data.sri_authorization_code)
    #             if not auth:
    #                 msg = ' '.join(list(itertools.chain(*m)))
    #                 raise UserError(msg)
    #             data.write({'sri_authorization_date': auth['fechaAutorizacion']})
    #             data.write({'processed': True})
    #             auth_document = self.render_authorized_document(auth)
    #             attach = self.add_attachment(auth_document, auth, id_guia)
    #             message = """
    #                     DOCUMENTO ELECTRONICO GENERADO <br><br>
    #                     CLAVE DE ACCESO: %s <br>
    #                     NUMERO DE AUTORIZACION %s <br>
    #                     FECHA AUTORIZACION: %s <br>
    #                     ESTADO DE AUTORIZACION: %s <br>
    #                     AMBIENTE: %s <br>
    #                     """ % (
    #                 auth['numeroAutorizacion'],
    #                 auth['numeroAutorizacion'],
    #                 auth['fechaAutorizacion'],
    #                 auth['estado'],
    #                 'PRUEBAS' if ambientepp == '1' else 'PRODUCCION'
    #             )
    #             data.guia_id.message_post(body=message, attachments=[str(auth)])
    #         else:
    #             inv_name = str(data.sri_authorization_code) + '.xml'
    #             attach = self.env['ir.attachment'].search([('name', '=',
    #                                                         inv_name)], limit=1)
    #
    #         template_id = self.env.ref('l10n_ec_einvoice_picking.email_template_erefguide').id
    #         template = self.env['mail.template'].browse(template_id)
    #         template.attachment_ids = [(6, 0, [attach.id])]
    #         if template.send_mail(self.id, force_send=True):
    #             view = self.env.ref('sh_message.sh_message_wizard')
    #             view_id = view and view.id or False
    #             context = dict(self._context or {})
    #             context['message'] = "Correo enviado satisfactoriamente"
    #             return {
    #                 'name': 'Comunicado',
    #                 'type': 'ir.actions.act_window',
    #                 'view_type': 'form',
    #                 'view_mode': 'form',
    #                 'res_model': 'sh.message.wizard',
    #                 'views': [(view.id, 'form')],
    #                 'view_id': view.id,
    #                 'target': 'new',
    #                 'context': context,
    #             }


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    available_partner_bank_ids = fields.Many2many('res.partner.bank')


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    available_partner_bank_ids = fields.Many2many('res.partner.bank')


class LoadPaymentBankStateModel(models.Model):
    _name = 'load.payment.bank.state.model'

    student_id = fields.Many2one('op.student', string='Student')
    state = fields.Selection([('Nuevo', 'Nuevo'), ('Actualizado', 'Actualizado'), ('Error', 'Error'), ('Ya conciliado', 'Ya conciliado')])
    date = fields.Date(string='Payment Date')
    reference = fields.Char('Reference')
    amount = fields.Float('Amount')
    payment_id = fields.Many2one('account.payment', string='Pago')
    load_payment_bank_file_id = fields.Many2one('load.payment.bank.file')
