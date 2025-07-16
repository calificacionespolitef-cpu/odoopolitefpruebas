# -*- coding: utf-8 -*-

import base64
import codecs
import json
import logging
from io import BytesIO

from odoo import api, fields, models, _
from odoo.exceptions import UserError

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

        # 1. Mejorar el procesamiento del Excel
        for item in list_of_sheetindex:
            sheet = workbook.sheet_by_name(item)
            for row in range(15, sheet.nrows):
                try:
                    # Validar que la fila tenga datos válidos
                    if not sheet.cell_value(row, 0) or not sheet.cell_value(row, 1):
                        continue

                    date = xlrd.xldate_as_datetime(sheet.cell_value(row, 0), 0)
                    reference = str(sheet.cell_value(row, 1)).strip()
                    amount = float(sheet.cell_value(row, 2))

                    rows.append({
                        'date': date,
                        'reference': reference,
                        'amount': amount,
                        'original_row': row  # Guardar para referencia en errores
                    })
                except Exception as e:
                    _logger.error(f"Error procesando fila {row}: {str(e)}")
                    continue

        # 2. Variables para el resultado
        result = {
            'new_lines': 0,
            'updated_lines': 0,
            'error_lines': 0,
            'state_model_ids': [],
            'rows_new': [],
            'rows_updated': [],
            'rows_no': []
        }

        # 3. Procesar cada registro del archivo
        for row_data in rows:
            try:
                # Extraer la referencia base (antes del primer espacio)
                referencia_base = row_data['reference'].split(' ')[0]
                date = row_data['date']
                amount = row_data['amount']

                # Buscar facturas con esta referencia
                invoices = self.env['account.move'].search([('before_payment_reference', '=', referencia_base)])

                if not invoices:
                    self._handle_no_invoice_found(result, row_data, referencia_base)
                    continue

                # Procesar cada factura encontrada (puede haber más de una con misma referencia)
                for invoice in invoices:
                    student = self.env['op.student'].search([('partner_id', '=', invoice.partner_id.id)], limit=1)

                    if invoice.payment_state == 'paid':
                        self._handle_already_paid_invoice(result, row_data, invoice, student, referencia_base)
                        continue

                    # Preparar valores del pago
                    journal_bank = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
                    payment_vals = {
                        'amount': amount,
                        'currency_id': invoice.currency_id.id,
                        'journal_id': journal_bank.id,
                        'company_id': invoice.company_id.id,
                        'date': date,
                        'ref': invoice.name,
                        'partner_id': invoice.partner_id.id,
                        'payment_type': 'inbound',
                        'partner_type': 'customer',
                    }

                    # Verificar si ya existe un pago idéntico
                    existing_payment = self._find_existing_payment(payment_vals)

                    if existing_payment:
                        self._handle_existing_payment(result, row_data, invoice, student, referencia_base,
                                                      existing_payment)
                        continue

                    # Caso para pagos nuevos o adicionales
                    self._handle_new_payment(result, row_data, invoice, student, referencia_base, payment_vals)

            except Exception as e:
                _logger.error(f"Error procesando registro: {str(e)}")
                self._handle_processing_error(result, row_data, str(e))
                continue

        # 4. Actualizar valores finales
        vals.update({
            'new_lines': result['new_lines'],
            'updated_lines': result['updated_lines'],
            'error_lines': result['error_lines'],
            'state_model_ids': [(6, False, result['state_model_ids'])],
        })

        return super(LoadPaymentBankFile, self).create(vals)

    # --- Métodos auxiliares para mejor organización ---

    def _handle_new_payment(self, result, row_data, invoice, student, referencia, payment_vals):
        """Crea y procesa nuevos pagos con conciliación automática"""
        try:
            # Crear el pago
            payment = self.env['account.payment'].create(payment_vals)
            payment.action_post()

            # Registrar el estado
            state = 'Nuevo' if invoice.payment_state == 'not_paid' else 'Adicional'
            result['new_lines'] += 1
            result['rows_new'].append(row_data)

            # Conciliación automática mejorada
            self._reconcile_payment_to_invoice(invoice, payment)

            state_model = self.env['load.payment.bank.state.model'].create({
                'student_id': student.id if student else False,
                'state': state,
                'date': row_data['date'],
                'reference': referencia,
                'amount': row_data['amount'],
                'load_payment_bank_file_id': False,
                'payment_id': payment.id,
                'notes': f"{state} pago para factura {invoice.name} - Conciliado automáticamente"
            })
            result['state_model_ids'].append(state_model.id)

        except Exception as e:
            _logger.error(f"Error al crear pago: {str(e)}")
            self._handle_processing_error(result, row_data, f"Error al crear pago: {str(e)}")

    # def _reconcile_payment_to_invoice(self, invoice, payment):
    #     """Método mejorado para conciliar automáticamente el pago con la factura"""
    #     # Obtener las líneas de asiento contable que deben conciliarse
    #     account_move_lines_to_reconcile = self.env['account.move.line']
    #
    #     # Línea del pago (haber)
    #     payment_move_line = payment.move_id.line_ids.filtered(
    #         lambda l: l.account_id == invoice.account_id and not l.reconciled
    #     )
    #
    #     # Línea de la factura (debe)
    #     invoice_move_line = invoice.line_ids.filtered(
    #         lambda l: l.account_id == invoice.account_id and not l.reconciled
    #     )
    #
    #     if payment_move_line and invoice_move_line:
    #         # Verificar si el pago cubre completamente el saldo residual
    #         if payment.amount >= invoice.amount_residual:
    #             # Conciliación completa
    #             (invoice_move_line + payment_move_line).reconcile()
    #             invoice.write({'payment_state': 'paid'})
    #         else:
    #             # Conciliación parcial
    #             (invoice_move_line + payment_move_line).reconcile()
    #
    #             # Actualizar estado de pago de la factura
    #             if invoice.amount_residual > 0:
    #                 invoice.write({'payment_state': 'partial'})
    #             else:
    #                 invoice.write({'payment_state': 'paid'})
    #     else:
    #         raise UserError("No se encontraron líneas contables para conciliar")

    # def _reconcile_payment_to_invoice(self, invoice, payment):
    #     """Método mejorado para conciliar automáticamente el pago con la factura"""
    #     # Obtener las líneas de asiento contable que deben conciliarse
    #     AccountMoveLine = self.env['account.move.line']
    #
    #     # Línea del pago (haber) - Buscamos la línea de la cuenta a cobrar del cliente
    #     payment_move_line = payment.move_id.line_ids.filtered(
    #         lambda l: l.account_id.internal_type == 'receivable' and not l.reconciled
    #     )
    #
    #     # Línea de la factura (debe) - Buscamos la línea de la cuenta a cobrar del cliente
    #     invoice_move_line = invoice.line_ids.filtered(
    #         lambda l: l.account_id.internal_type == 'receivable' and not l.reconciled
    #     )
    #
    #     if not payment_move_line:
    #         raise UserError("No se encontró la línea contable del pago para conciliar (cuenta por cobrar)")
    #
    #     if not invoice_move_line:
    #         raise UserError("No se encontró la línea contable de la factura para conciliar (cuenta por cobrar)")
    #
    #     try:
    #         # Verificar si el pago cubre completamente el saldo residual
    #         if payment.amount >= invoice.amount_residual:
    #             # Conciliación completa
    #             (invoice_move_line + payment_move_line).reconcile()
    #             invoice.write({'payment_state': 'paid'})
    #         else:
    #             # Conciliación parcial
    #             (invoice_move_line + payment_move_line).reconcile()
    #
    #             # Actualizar estado de pago de la factura
    #             if invoice.amount_residual > 0:
    #                 invoice.write({'payment_state': 'partial'})
    #             else:
    #                 invoice.write({'payment_state': 'paid'})
    #
    #         # Forzar actualización de los estados
    #         invoice._compute_payments_widget_to_reconcile_info()
    #         invoice._compute_amount()
    #         invoice._compute_payment_state()
    #
    #     except Exception as e:
    #         error_msg = f"Error al conciliar: {str(e)}"
    #         _logger.error(error_msg)
    #         raise UserError(error_msg)

    def _reconcile_payment_to_invoice(self, invoice, payment):
        """Método robusto para conciliar automáticamente el pago con la factura en Odoo 14"""
        try:
            # Obtener las líneas de asiento contable que deben conciliarse
            AccountMoveLine = self.env['account.move.line']

            # 1. Identificar la línea del pago (cuenta por cobrar)
            payment_move_line = payment.move_id.line_ids.filtered(
                lambda l: l.account_id.internal_type == 'receivable' and not l.reconciled
            )

            if not payment_move_line:
                raise UserError("No se encontró la línea contable del pago (cuenta por cobrar)")

            # 2. Identificar la línea de la factura (cuenta por cobrar)
            invoice_move_line = invoice.line_ids.filtered(
                lambda l: l.account_id.internal_type == 'receivable' and not l.reconciled
            )

            if not invoice_move_line:
                raise UserError("No se encontró la línea contable de la factura (cuenta por cobrar)")

            # 3. Realizar la conciliación
            (invoice_move_line + payment_move_line).reconcile()

            # 4. Actualizar estados en Odoo 14 (métodos correctos para esta versión)
            invoice._compute_amount()
            invoice._compute_payments_widget_to_reconcile_info()

            # En Odoo 14 usamos _compute_payment_state() en lugar de _compute_payment_state
            if hasattr(invoice, '_compute_payment_state'):
                invoice._compute_payment_state()
            elif hasattr(invoice, '_get_outstanding_info'):
                # Método alternativo para Odoo 14
                invoice._get_outstanding_info()

            # Forzar la actualización del cache
            invoice.invalidate_cache()

            # 5. Verificar el resultado
            if invoice.amount_residual == 0:
                invoice.write({'payment_state': 'paid'})
            elif invoice.amount_residual < invoice.amount_total:
                invoice.write({'payment_state': 'partial'})

            return True

        except Exception as e:
            error_msg = f"Error al conciliar pago {payment.name} con factura {invoice.name}: {str(e)}"
            _logger.error(error_msg)
            raise UserError(error_msg)

    def _handle_existing_payment(self, result, row_data, invoice, student, referencia, existing_payment):
        """Maneja pagos existentes con conciliación automática si no está conciliado"""
        try:
            # Verificar si el pago ya está conciliado con esta factura
            reconciled_lines = existing_payment.move_id.line_ids.filtered(lambda l: l.reconciled)
            already_reconciled = any(
                line.matched_credit_ids.debit_move_id.move_id == invoice
                or line.matched_debit_ids.credit_move_id.move_id == invoice
                for line in reconciled_lines
            )

            if not already_reconciled:
                # Intentar conciliar si no está conciliado
                self._reconcile_payment_to_invoice(invoice, existing_payment)
                note = "Pago existente conciliado automáticamente"
            else:
                note = "Pago ya conciliado con esta factura"

            result['updated_lines'] += 1
            result['rows_updated'].append(row_data)

            state_model = self.env['load.payment.bank.state.model'].create({
                'student_id': student.id if student else False,
                'state': 'Pago existente',
                'date': row_data['date'],
                'reference': referencia,
                'amount': row_data['amount'],
                'load_payment_bank_file_id': False,
                'payment_id': existing_payment.id,
                'notes': note
            })
            result['state_model_ids'].append(state_model.id)

        except Exception as e:
            _logger.error(f"Error al conciliar pago existente: {str(e)}")
            self._handle_processing_error(result, row_data, f"Error al conciliar pago existente: {str(e)}")

    def _handle_no_invoice_found(self, result, row_data, referencia):
        """Maneja casos donde no se encuentra la factura de referencia"""
        result['error_lines'] += 1
        result['rows_no'].append(row_data)

        state_model = self.env['load.payment.bank.state.model'].create({
            'student_id': False,
            'state': 'Error',
            'date': row_data['date'],
            'reference': referencia,
            'amount': row_data['amount'],
            'load_payment_bank_file_id': False,
            'payment_id': False,
            'notes': f"No se encontró factura con referencia {referencia}"
        })
        result['state_model_ids'].append(state_model.id)

    def _handle_already_paid_invoice(self, result, row_data, invoice, student, referencia):
        """Maneja facturas ya pagadas completamente"""
        result['error_lines'] += 1
        result['rows_no'].append(row_data)

        state_model = self.env['load.payment.bank.state.model'].create({
            'student_id': student.id if student else False,
            'state': 'Ya conciliado',
            'date': row_data['date'],
            'reference': referencia,
            'amount': row_data['amount'],
            'load_payment_bank_file_id': False,
            'payment_id': False,
            'notes': f"Factura {invoice.name} ya está pagada completamente"
        })
        result['state_model_ids'].append(state_model.id)

    def _find_existing_payment(self, payment_vals):
        """Busca pagos existentes con los mismos valores"""
        return self.env['account.payment'].search([
            ('amount', '=', payment_vals['amount']),
            ('ref', '=', payment_vals['ref']),
            ('partner_id', '=', payment_vals['partner_id']),
            ('date', '=', payment_vals['date']),
            ('state', '=', 'posted')
        ], limit=1)

    # def _handle_existing_payment(self, result, row_data, invoice, student, referencia, existing_payment):
    #     """Maneja pagos que ya existen"""
    #     result['updated_lines'] += 1
    #     result['rows_updated'].append(row_data)
    #
    #     state_model = self.env['load.payment.bank.state.model'].create({
    #         'student_id': student.id if student else False,
    #         'state': 'Pago existente',
    #         'date': row_data['date'],
    #         'reference': referencia,
    #         'amount': row_data['amount'],
    #         'load_payment_bank_file_id': False,
    #         'payment_id': existing_payment.id,
    #         'notes': f"Pago ya existente: {existing_payment.name}"
    #     })
    #     result['state_model_ids'].append(state_model.id)

    # def _handle_new_payment(self, result, row_data, invoice, student, referencia, payment_vals):
    #     """Crea y procesa nuevos pagos"""
    #     # Crear el pago
    #     payment = self.env['account.payment'].create(payment_vals)
    #     payment.action_post()
    #
    #     # Registrar el estado
    #     state = 'Nuevo' if invoice.payment_state == 'not_paid' else 'Adicional'
    #     result['new_lines'] += 1
    #     result['rows_new'].append(row_data)
    #
    #     state_model = self.env['load.payment.bank.state.model'].create({
    #         'student_id': student.id if student else False,
    #         'state': state,
    #         'date': row_data['date'],
    #         'reference': referencia,
    #         'amount': row_data['amount'],
    #         'load_payment_bank_file_id': False,
    #         'payment_id': payment.id,
    #         'notes': f"{state} pago para factura {invoice.name}"
    #     })
    #     result['state_model_ids'].append(state_model.id)
    #
    #     # Conciliar el pago
    #     self._reconcile_payment(invoice, payment)

    def _reconcile_payment(self, invoice, payment):
        """Maneja la conciliación del pago con la factura"""
        if invoice.payment_state == 'not_paid' and payment.amount == invoice.amount_residual:
            # Pago completo
            invoice.js_assign_outstanding_line(payment.move_id.line_ids.filtered(
                lambda l: l.account_id == invoice.account_id).id)
        elif invoice.payment_state in ['not_paid', 'partial']:
            # Pago parcial o adicional
            invoice.js_assign_outstanding_line(payment.move_id.line_ids.filtered(
                lambda l: l.account_id == invoice.account_id).id)

    def _handle_processing_error(self, result, row_data, error_msg):
        """Maneja errores generales de procesamiento"""
        result['error_lines'] += 1
        result['rows_no'].append(row_data)

        state_model = self.env['load.payment.bank.state.model'].create({
            'student_id': False,
            'state': 'Error',
            'date': row_data['date'],
            'reference': row_data.get('reference', ''),
            'amount': row_data['amount'],
            'load_payment_bank_file_id': False,
            'payment_id': False,
            'notes': f"Error de procesamiento: {error_msg}"
        })
        result['state_model_ids'].append(state_model.id)

    # @api.model_create_single
    # def create(self, vals):
    #     file_data = base64.b64decode(vals['file_upload'])
    #     workbook = xlrd.open_workbook(file_contents=file_data)
    #     list_of_sheetindex = workbook.sheet_names()
    #     rows = []
    #     for item in list_of_sheetindex:
    #         sheet = workbook.sheet_by_name(item)
    #         # for rowx, row in enumerate(map(sheet.row, range(sheet.nrows)), 1):
    #         for row in range(15, sheet.nrows):
    #             values = []
    #             for colx in range(0, 3):
    #                 if colx == 0:
    #                     values.append(int(sheet.cell_value(row, colx)))
    #                 if colx == 1:
    #                     values.append(str(sheet.cell_value(row, colx)))
    #                 if colx == 2:
    #                     values.append(float(sheet.cell_value(row, colx)))
    #             rows.append(values)
    #
    #     # Read the rows array to add in model
    #     new_lines = 0
    #     modified_lines = 0
    #     no_reference_lines = 0
    #     rows_new = []
    #     rows_updated = []
    #     rows_no = []
    #     campos_show = []
    #     for r in rows:
    #         # Tomar la referencia del excel
    #         referencia_column = r[1].split(' ')
    #         date = xlrd.xldate_as_datetime(r[0], 0)
    #         # Buscar invoice
    #         invoice = self.env['account.move'].search([('before_payment_reference', '=', referencia_column[0])])
    #
    #         student = False
    #         if len(invoice) == 0:
    #                 no_reference_lines += 1
    #                 state_model = self.env['load.payment.bank.state.model'].create({'student_id': student,
    #                                                                                 'state': 'Error',
    #                                                                                 'date': date,
    #                                                                                 'reference': referencia_column[0],
    #                                                                                 'amount': r[2],
    #                                                                                 'load_payment_bank_file_id': False,
    #                                                                                 'payment_id': False})
    #                 campos_show.append(state_model.id)
    #                 rows_no.append(r)
    #         else:
    #             if len(invoice._get_reconciled_invoices_partials()) > 0:
    #                 student = self.env['op.student'].search([('partner_id', '=', invoice.partner_id.id)])
    #                 no_reference_lines += 1
    #
    #                 state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
    #                                                                                 'state': 'Ya conciliado',
    #                                                                                 'date': date,
    #                                                                                 'reference': referencia_column[0],
    #                                                                                 'amount': r[2],
    #                                                                                 'load_payment_bank_file_id': False,
    #                                                                                 'payment_id': False})
    #                 campos_show.append(state_model.id)
    #                 rows_no.append(r)
    #                 if invoice.payment_state == 'partial':
    #                     journal_bank = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
    #                     valores = {
    #                         'amount': r[2],
    #                         'currency_id': invoice.currency_id.id,
    #                         'journal_id': journal_bank.id,
    #                         'company_id': invoice.company_id.id,
    #                         'date': date,
    #                         'ref': invoice.name,
    #                         'partner_id': invoice.partner_id.id,
    #                     }
    #                     # Verificar si existe el pago
    #                     payment_existe = self.env['account.payment'].search([
    #                         ('amount', '=', valores['amount']),
    #                         ('ref', '=', valores['ref']),
    #                         ('partner_id', '=', valores['partner_id']),
    #                         ('date', '=', valores['date'])])
    #                     # Verificar si existe un pago con esa referencia para ese partner, pero no con el mismo valor.
    #                     payment_similar = self.env['account.payment'].search([
    #                         ('ref', '=', valores['ref']),
    #                         ('partner_id', '=', valores['partner_id'])])
    #
    #                     if len(payment_existe) == 0 and len(payment_similar) > 0:
    #                         # Agregar otro pago y verificar si entre todos cubren la factura que debe estar partially_paid
    #                         modified_lines += 1
    #                         no_reference_lines -= 1
    #                         rows_updated.append(r)
    #                         payment = self.env['account.payment'].create(valores)
    #                         state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
    #                                                                                         'state': 'Actualizado',
    #                                                                                         'date': date,
    #                                                                                         'reference': referencia_column[0],
    #                                                                                         'amount': r[2],
    #                                                                                         'load_payment_bank_file_id': False,
    #                                                                                         'payment_id': payment.id})
    #                         campos_show.append(state_model.id)
    #                         # aux_payment = payment.amount
    #                         if payment:
    #                             if invoice.payment_state == 'partial':
    #                                 payment.action_post()
    #                                 to_reconcile_payments_widget_vals = json.loads(
    #                                     invoice.invoice_outstanding_credits_debits_widget)
    #                                 if to_reconcile_payments_widget_vals['outstanding']:
    #                                     for c in to_reconcile_payments_widget_vals['content']:
    #                                         if c['amount'] < invoice.amount_total:
    #                                             invoice.js_assign_outstanding_line(c['id'])
    #
    #             else:
    #                 student = self.env['op.student'].search([('partner_id', '=', invoice.partner_id.id)])
    #                 journal_bank = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
    #                 valores = {
    #                     'amount': r[2],
    #                     'currency_id': invoice.currency_id.id,
    #                     'journal_id': journal_bank.id,
    #                     'company_id': invoice.company_id.id,
    #                     'date': date,
    #                     'ref': invoice.name,
    #                     'partner_id': invoice.partner_id.id,
    #                 }
    #                 # Verificar si existe el pago
    #                 payment_existe = self.env['account.payment'].search([
    #                     ('amount', '=', valores['amount']),
    #                     ('ref', '=', valores['ref']),
    #                     ('partner_id', '=', valores['partner_id']),
    #                     ('date', '=', valores['date'])])
    #                 # Verificar si existe un pago con esa referencia para ese partner, pero no con el mismo valor.
    #                 payment_similar = self.env['account.payment'].search([
    #                     ('ref', '=', valores['ref']),
    #                     ('partner_id', '=', valores['partner_id'])])
    #
    #                 if len(payment_existe) == 0 and len(payment_similar) == 0:
    #                     # SI no existe el pago. Verificar si existe un pago anterior asociado a esa factura.
    #                     new_lines += 1
    #                     rows_new.append(r)
    #                     payment = self.env['account.payment'].create(valores)
    #
    #                     state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
    #                                                                                     'state': 'Nuevo',
    #                                                                                     'date': date,
    #                                                                                     'reference': referencia_column[0],
    #                                                                                     'amount': r[2],
    #                                                                                     'load_payment_bank_file_id': False,
    #                                                                                     'payment_id': payment.id})
    #                     campos_show.append(state_model.id)
    #                     aux_payment = payment.amount
    #                     if payment:
    #                         # Montar idem al de abajo, para que haga los pagos parciales
    #                         # counter = 0
    #                         if invoice.payment_state == 'not_paid':
    #                             payment.action_post()
    #                             # template = payment.env.ref('account.mail_template_data_payment_receipt',
    #                             #                            raise_if_not_found=False)
    #                             # template.sudo().send_mail(payment.id, force_send=True)
    #                             if payment.amount == invoice.amount_total:
    #                                 invoice.write({'payment_id': payment.id,
    #                                                'payment_state': 'paid'})
    #                                 to_reconcile_payments_widget_vals = json.loads(
    #                                     invoice.invoice_outstanding_credits_debits_widget)
    #                                 if to_reconcile_payments_widget_vals['outstanding']:
    #                                     for c in to_reconcile_payments_widget_vals['content']:
    #                                         if c['amount'] == invoice.amount_total:
    #                                             invoice.js_assign_outstanding_line(c['id'])
    #
    #                             elif payment.amount < invoice.amount_total and invoice.payment_state == 'not_paid':
    #                                 invoice.write({'payment_id': payment.id,
    #                                                'payment_state': 'partial'})
    #                                 to_reconcile_payments_widget_vals = json.loads(
    #                                     invoice.invoice_outstanding_credits_debits_widget)
    #                                 if to_reconcile_payments_widget_vals['outstanding']:
    #                                     for c in to_reconcile_payments_widget_vals['content']:
    #                                         if c['amount'] < invoice.amount_total:
    #                                             invoice.js_assign_outstanding_line(c['id'])
    #
    #                 if len(payment_existe) == 0 and len(payment_similar) > 0:
    #                     # Agregar otro pago y verificar si entre todos cubren la factura que debe estar partially_paid
    #                     modified_lines += 1
    #                     rows_updated.append(r)
    #                     payment = self.env['account.payment'].create(valores)
    #                     state_model = self.env['load.payment.bank.state.model'].create({'student_id': student.id,
    #                                                                                     'state': 'Actualizado',
    #                                                                                     'date': date,
    #                                                                                     'reference': referencia_column[0],
    #                                                                                     'amount': r[2],
    #                                                                                     'load_payment_bank_file_id': False,
    #                                                                                     'payment_id': payment.id})
    #                     campos_show.append(state_model.id)
    #                     # aux_payment = payment.amount
    #                     if payment:
    #                         if invoice.payment_state == 'partial':
    #                             payment.action_post()
    #                             to_reconcile_payments_widget_vals = json.loads(
    #                                 invoice.invoice_outstanding_credits_debits_widget)
    #                             if to_reconcile_payments_widget_vals['outstanding']:
    #                                 for c in to_reconcile_payments_widget_vals['content']:
    #                                     if c['amount'] < invoice.amount_total:
    #                                         invoice.js_assign_outstanding_line(c['id'])
    #
    #     # Aqui se carga el archivo y se contabilizan los valores para almacenar.
    #     # Se adjunta archivo al modelo como en las facturas xml.
    #     vals['new_lines'] = new_lines
    #     vals['updated_lines'] = modified_lines
    #     vals['error_lines'] = no_reference_lines
    #     vals['state_model_ids'] = [(6, False, campos_show)]

        # return super(LoadPaymentBankFile, self).create(vals)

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
    state = fields.Selection([('Nuevo', 'Nuevo'), ('Actualizado', 'Actualizado'), ('Error', 'Error'), ('Ya conciliado', 'Ya conciliado'), ('Pago existente', 'Pago existente'), ('Adicional', 'Adicional')])
    date = fields.Date(string='Payment Date')
    reference = fields.Char('Reference')
    amount = fields.Float('Amount')
    payment_id = fields.Many2one('account.payment', string='Pago')
    notes = fields.Char(string='Notes')
    load_payment_bank_file_id = fields.Many2one('load.payment.bank.file')
