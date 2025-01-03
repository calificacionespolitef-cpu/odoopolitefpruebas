from odoo import models, fields

class TransferenciasRegistro(models.Model):
    _name = 'transferencias.registro'
    _description = 'Registro de Transferencias'

    fecha = fields.Text(string='Fecha')
    importe = fields.Float(string='Importe')
    descripcion = fields.Text(string='Descripción')
    conciliado = fields.Boolean(string='Conciliado')

