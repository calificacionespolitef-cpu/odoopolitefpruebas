from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import date
import logging

_logger = logging.getLogger(__name__)


class CreditManagementWizard(models.Model):
    _name = 'credit.management.wizard'
    _description = 'Wizard para gestión de créditos pendientes'

    date_from = fields.Date(
        string='Desde',
        required=True,
        default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(
        string='Hasta',
        required=True,
        default=lambda self: date.today())
    credit_line_ids = fields.One2many(
        'credit.management.wizard.line',
        'wizard_id',
        string='Líneas de crédito')

    @api.onchange('date_from', 'date_to')
    def _onchange_dates(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise UserError('La fecha "Desde" no puede ser mayor que la fecha "Hasta"')
            self._load_credit_lines()

    def _load_credit_lines(self):
        self.ensure_one()
        # Limpiar líneas existentes
        self.credit_line_ids = [(5, 0, 0)]

        # Buscar pagos pendientes en el rango de fechas (Odoo 14)
        pending_payments = self.env['account.payment'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('state', '=', 'posted'),
            ('is_reconciled', '=', False),
            ('payment_type', '=', 'inbound'),
        ])

        # Crear líneas del wizard
        lines = []
        for payment in pending_payments:
            # Obtener factura relacionada (método Odoo 14)
            payment_move_line = payment.move_id.line_ids.filtered(
                lambda l: l.account_id.internal_type in ('receivable', 'payable'))

            invoice = False
            if payment_move_line:
                # Buscar facturas abiertas relacionadas con esta línea contable
                invoice = self.env['account.move'].search([
                    ('line_ids', 'in', payment_move_line.id),
                    ('partner_id', '=', payment.partner_id.id),
                    ('payment_state', 'in', ['not_paid', 'partial']),
                    ('move_type', 'in', ['out_invoice', 'out_refund']),  # Ajustar según necesidad
                    ('amount_total', '>=', payment.amount - 0.01),  # Tolerancia pequeña
                    ('amount_total', '<=', payment.amount + 0.01),
                ], limit=1)

            lines.append((0, 0, {
                'payment_id': payment.id,
                'invoice_id': invoice.id if invoice else False,
                'amount': payment.amount,
                'currency_id': payment.currency_id.id,
                'payment_date': payment.date,
                'wizard_id': self.id
            }))

            self.env['credit.management.wizard.line'].create({
                'payment_id': payment.id,
                'invoice_id': invoice.id if invoice else False,
                'amount': payment.amount,
                'currency_id': payment.currency_id.id,
                'payment_date': payment.date,
                'wizard_id': self.id
            })

        # self.credit_line_ids = lines

    def action_delete_selected(self):
        self.ensure_one()
        selected_lines = self.credit_line_ids.filtered(lambda l: l.selected)
        if not selected_lines:
            raise UserError('No hay líneas seleccionadas para eliminar.')

        for sel in selected_lines:
            payments_to_delete = self.env['account.payment'].search([('id', 'in', sel.payment_id.ids)])
            payments_to_delete.action_draft()
            payments_to_delete.unlink()
        self._load_credit_lines()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Éxito',
                'message': f'Se eliminaron {len(payments_to_delete)} pagos correctamente.',
                'sticky': False,
                'type': 'success',
            }
        }

    def action_assign_invoices(self):
        self.ensure_one()
        selected_lines = self.credit_line_ids.filtered(
            # lambda l: l.selected and l.payment_id and l.invoice_id)
            lambda l: l.selected and l.payment_id)
        if not selected_lines:
            raise UserError('No hay líneas válidas seleccionadas para asignar.')

        for line in selected_lines:
            try:
                if len(line.invoice_id) > 0:
                    if line.invoice_id.state == 'open':
                        # Obtener la línea contable del pago
                        payment_move_line = line.payment_id.move_id.filtered(
                            lambda l: l.account_id.internal_type in ('receivable', 'payable'))
                        # Obtener la línea contable de la factura
                        invoice_move_line = line.invoice_id.move_id.line_id.filtered(
                            lambda l: l.account_id.internal_type in ('receivable', 'payable'))

                        if payment_move_line and invoice_move_line:
                            (payment_move_line + invoice_move_line).reconcile()
                else:
                    invoice = self.env['account.move'].search([('name', '=', line.payment_id.move_id.id)])
                    if len(invoice) > 0:
                            if invoice.payment_state in ['not_paid', 'partial']:
                                self._reconcile_payment(invoice, line.payment_id)
                    else:
                            raise UserError(
                                f"Error al conciliar pago. El pago se genero con la factura {line.payment_id.move_id.name} sin embargo en su descripcion aparece la factura {invoice.name}")

            except Exception as e:
                _logger.error(f"Error conciliando pago {line.payment_id.id} con factura {line.invoice_id.id}: {str(e)}")
                raise UserError(f"Error al conciliar pago {line.payment_id.name} con factura {invoice.name}")

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Éxito',
                'message': f'Se asignaron {len(selected_lines)} pagos a sus facturas correctamente.',
                'sticky': False,
                'type': 'success',
            }
        }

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


class CreditManagementWizardLine(models.Model):
    _name = 'credit.management.wizard.line'
    _description = 'Líneas del wizard de gestión de créditos'

    wizard_id = fields.Many2one('credit.management.wizard', string='Wizard')
    selected = fields.Boolean(string='Seleccionar')
    payment_id = fields.Many2one('account.payment', string='Pago', readonly=True)
    invoice_id = fields.Many2one('account.move', string='Factura', readonly=True)
    amount = fields.Monetary(string='Monto', readonly=True)
    currency_id = fields.Many2one('res.currency', string='Moneda', readonly=True)
    payment_date = fields.Date(string='Fecha de pago', readonly=True)