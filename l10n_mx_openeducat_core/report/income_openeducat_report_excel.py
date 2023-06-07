from datetime import datetime, timedelta

from odoo import models, fields, api
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DATE_FORMAT
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DATETIME_FORMAT
import logging
_logger = logging.getLogger(__name__)


class ReportIncomeOpeneducatReporttView(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_income_openeducat_xls'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, lines):
        report_name = 'Income Openeducat'
        sheet = workbook.add_worksheet()

        start_date = fields.Date().from_string(data['start_date'])
        end_date = fields.Date().from_string(data['end_date'])
        user = self.env['res.users'].search([('id', '=', data['user_id'])])
        payment_form = self.env['account.journal'].search([('id', '=', data['payment_form'])])

        company = self.env.context.get('allowed_company_ids')

        start_date_show = str(start_date.day) + '/' + str(start_date.month) + '/' + str(start_date.year)
        end_date_show = str(end_date.day) + '/' + str(end_date.month) + '/' + str(end_date.year)

        username = ''
        if len(user) > 0:
            username = user.name

        header_row_style = workbook.add_format({'bold': True,
                                                'align': 'center',
                                                'font_size': 10,
                                                'border': True})
        data_row_style = workbook.add_format({'font_size': 10,
                                              'border': True})



        # docs = [{'start_date': str(start_date.day) + '/' + str(start_date.month) + '/' + str(start_date.year),
        #          'end_date': str(end_date.day) + '/' + str(end_date.month) + '/' + str(end_date.year),
        #          'user': user.name,
        #          'payment_form': payment_form.name}]

        sheet.merge_range(0, 1, 0, 8, 'INSTITUTO POLITECNICO DE LA FRONTERA', header_row_style)
        sheet.merge_range(1, 1, 1, 4, 'Reporte de Ingresos', header_row_style)
        sheet.merge_range(1, 5, 1, 8, 'Desde ' + start_date_show + ' hasta ' + end_date_show, header_row_style)
        sheet.merge_range(2, 1, 2, 4, 'Registrado por: ' + username, header_row_style)
        sheet.merge_range(2, 5, 2, 8, 'Forma de Pago: ' + payment_form.name, header_row_style)
        sheet.write(4, 1, 'Nombre', header_row_style)
        sheet.write(4, 2, 'Matricula', header_row_style)
        sheet.write(4, 3, 'Cuenta/Diario Contable', header_row_style)
        sheet.write(4, 4, 'Año', header_row_style)
        sheet.write(4, 5, 'Mes', header_row_style)
        sheet.write(4, 6, 'Dia', header_row_style)
        sheet.write(4, 7, 'Folio/No. Fact.', header_row_style)
        sheet.write(4, 8, 'Concepto', header_row_style)
        sheet.write(4, 9, 'Precio/Cantidad', header_row_style)
        row = 5
        col = 1
        # #Header
        # sheet.set_column(0,5,18)
        # sheet.write(row,col,'RUC',header_row_style)
        # sheet.write(row,col+1,'RAZON SOCIAL',header_row_style)
        # sheet.write(row,col+2,'DOC',header_row_style)
        # sheet.write(row,col+3,'SERIE',header_row_style)
        # sheet.write(row,col+4,'SERIE',header_row_style)
        # sheet.write(row,col+5,'NUMERO',header_row_style)
        # sheet.write(row,col+6,'AUTORIZACION',header_row_style)
        # sheet.write(row,col+7,'FECHA',header_row_style)
        # sheet.write(row,col+8,'TARIFA 0%',header_row_style)
        # sheet.write(row,col+9,'TARIFA 12%',header_row_style)
        # sheet.write(row,col+10,'IVA',header_row_style)
        # sheet.write(row,col+11,'RISE',header_row_style)
        # sheet.write(row,col+12,'TOTAL',header_row_style)
        # sheet.write(row,col+13,'RET 10%',header_row_style)
        # sheet.write(row,col+14,'RET 30%',header_row_style)
        # sheet.write(row,col+15,'RET 70%',header_row_style)
        # sheet.write(row,col+16,'RET 100%',header_row_style)
        # sheet.write(row,col+17,'SERIE',header_row_style)
        # sheet.write(row,col+18,'SERIE',header_row_style)
        # sheet.write(row,col+19,'NUMERO',header_row_style)
        # sheet.write(row,col+20,'AUTORIZACION',header_row_style)
        # sheet.write(row,col+21,'BASE',header_row_style)
        # sheet.write(row,col+22,'CODIGO',header_row_style)
        # sheet.write(row,col+23,'%',header_row_style)
        # sheet.write(row,col+24,'RET',header_row_style)
        # row+=2

        # Buscar todos los estudiantes y recorrer los fees pagados
        students = self.env['op.student'].search([], order='name ASC')
        lista_valores = []
        for student in students:
            for fees in student.fees_detail_ids:
                if fees.invoice_payment_state == 'paid' and fees.company_id in company:
                        # Buscar el pago correspondiente
                        pago = self.env['account.payment'].search([('ref', '=', fees.invoice_id.payment_reference)],
                                                                  order='id DESC', limit=1)
                        if len(user) > 0:
                            pago = self.env['account.payment'].search([('ref', '=', fees.invoice_id.payment_reference),
                                                                       ('create_uid', '=', user.id)], order='id DESC',
                                                                      limit=1)
                        if len(pago) > 0:
                            if pago.journal_id.id == payment_form.journal_id.id:
                                if start_date <= fields.Date().from_string(pago.date) <= end_date:
                                    student_mat = 'No GR.'
                                    if student.gr_no:
                                        student_mat = student.gr_no

                                    sheet.write(row,col, student.name, data_row_style)
                                    sheet.write(row,col+1, student_mat, data_row_style)
                                    sheet.write(row,col+2,pago.destination_account_id.name + '/' + fees.invoice_id.journal_id.name,data_row_style)
                                    sheet.write(row,col+3,fields.Date().from_string(pago.date).year,data_row_style)
                                    sheet.write(row,col+4,fields.Date().from_string(pago.date).month,data_row_style)
                                    sheet.write(row,col+5,fields.Date().from_string(pago.date).day,data_row_style)
                                    sheet.write(row,col+6,fees.invoice_id.name,data_row_style)
                                    sheet.write(row,col+7,fees.invoice_description,data_row_style)
                                    sheet.write(row,col+8,pago.amount,data_row_style)
                                    row += 1
