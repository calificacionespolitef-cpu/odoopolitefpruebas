from datetime import datetime, timedelta

from odoo import models, fields, api
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DATE_FORMAT
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DATETIME_FORMAT
import logging
_logger = logging.getLogger(__name__)


class ReportStudentsListReporttView(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_students_list_xls'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data,lines):
        domain=[]
        domainAnulados = []
        admission_register = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])])
        report_name = 'Lista Grupo ' + admission_register.name
        sheet = workbook.add_worksheet()
        # move_ids=self.obtain_compras(data.get('date_year'),data.get('date_month'),'done')
        # move_ids_anulados = self.obtain_compras(data.get('date_year'), data.get('date_month'), 'cancel')
        # domain.append(('id','in',move_ids))
        # domain.append(('l10n_latam_document_type_id.code','=','01'))
        # domainAnulados.append(('id', 'in', move_ids_anulados))
        # domainAnulados.append(('to_cancel', '=', 'True'))
        # # inv_obj=self.env['account.move'].search(domain)
        # inv_obj_liq=self.env['account.move'].search(['|','|',('l10n_latam_document_type_id.code','=','01'),('l10n_latam_document_type_id.code','=','02'),('l10n_latam_document_type_id.code','=','03'),('id','in',move_ids)])
        # inv_obj_anulados=self.env['account.retention'].search(domainAnulados)
        # # _logger.info(inv_obj_liq)
        header_row_style = workbook.add_format({'bold': True,
                                                'align': 'center',
                                                'font_size': 10,
                                                'border': True})
        data_row_style = workbook.add_format({'font_size': 10,
                                              'border': True})

        logo = self.env['res.company'].search([('id', '=', self.env.context.get('allowed_company_ids')[0])])
        sheet.merge_range(0, 1, 0, 14, 'INSTITUTO POLITECNICO DE LA FRONTERA', header_row_style)
        # sheet.write(0, 4, logo.logo)
        sheet.merge_range(2, 1, 2, 14, report_name, header_row_style)
        # sheet.write(2, 0, 'MES', header_row_style)
        # sheet.write(2, 1, data.get('date_month'), header_row_style)
        # sheet.merge_range(4,6,4,24,'RETENCION DE IMPUESTOS', header_row_style)
        row = 5
        col = 1
        # #Header
        sheet.set_column(0, 5, 18)
        sheet.set_column(5, 15, 5)
        sheet.write(row, col, 'Num.', header_row_style)
        sheet.write(row, col+1, 'Matricula', header_row_style)
        sheet.merge_range(row, col+2, row, col+3, 'Nombre y Apellidos', header_row_style)
        sheet.write(row, col+4, ' ', header_row_style)
        sheet.write(row, col+5, ' ', header_row_style)
        sheet.write(row, col+6, ' ', header_row_style)
        sheet.write(row, col+7, ' ', header_row_style)
        sheet.write(row, col+8, ' ', header_row_style)
        sheet.write(row, col+9, ' ', header_row_style)
        sheet.write(row, col+10, ' ', header_row_style)
        sheet.write(row, col+11, ' ', header_row_style)
        sheet.write(row, col+12, ' ', header_row_style)
        sheet.write(row, col+13, ' ', header_row_style)

        row += 1

        no = 1
        for admission in admission_register.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
            if admission.state == 'done':
                student_obj = self.env['op.student'].search([('id', '=', admission.student_id.id), ('state', 'not in', ['Egresado', 'Baja definitiva', 'Baja temporal'])])

                if len(student_obj) > 0:
                    sheet.write(row, col, no, data_row_style)
                    sheet.write(row, col+1, student_obj.gr_no, data_row_style)
                    sheet.merge_range(row, col+2, row, col+3, student_obj.name, data_row_style)
                    sheet.write(row, col + 4, ' ', data_row_style)
                    sheet.write(row, col + 5, ' ', data_row_style)
                    sheet.write(row, col + 6, ' ', data_row_style)
                    sheet.write(row, col + 7, ' ', data_row_style)
                    sheet.write(row, col + 8, ' ', data_row_style)
                    sheet.write(row, col + 9, ' ', data_row_style)
                    sheet.write(row, col + 10, ' ', data_row_style)
                    sheet.write(row, col + 11, ' ', data_row_style)
                    sheet.write(row, col + 12, ' ', data_row_style)
                    sheet.write(row, col + 13, ' ', data_row_style)

                    no = no + 1
                    row = row + 1
        #
        # contadores = [0] * 10
        #
        # for inv in inv_obj_liq:
        #     ret_obj=self.env['account.retention'].search(
        #         [('invoice_id', '=', inv.name),('state', '=','posted')])
        #
        #
        #     iva=round(inv.base_imponible_doce *0.12,3)
        #
        #     sheet.write(row,col,inv.partner_id.vat)
        #     sheet.write(row,col+1,inv.partner_id.name)
        #     sheet.write(row,col+2,inv.l10n_latam_document_type_id.name)
        #     if (inv.ref):
        #         sheet.write(row,col+3,inv.ref[0:3])
        #         sheet.write(row,col+4,inv.ref[3:6])
        #         sheet.write(row,col+5,inv.ref[6:])
        #
        #     sheet.write(row,col+6,inv.auth_number_prov)
        #     sheet.write(row,col+7,str(inv.invoice_date))
        #     sheet.write(row,col+8,inv.base_imponible_cero)
        #     sheet.write(row,col+9,inv.base_imponible_doce)
        #     sheet.write(row,col+10,iva)
        #     sheet.write(row,col+11,'0')
        #     sheet.write(row,col+12,inv.amount_total)
        #
        #     contadores[0] += inv.base_imponible_cero
        #     contadores[1] += inv.base_imponible_doce
        #     contadores[2] += iva
        #     contadores[3] += inv.amount_total
        #
        #     if (ret_obj):
        #         valRetBien10, valRetServ20, valorRetBienes, valorRetServicios, valRetServ100 = self._get_ret_iva(ret_obj.tax_ids)
        #         base,codigo,porcentaje,ret = self._get_ret_rent(ret_obj.tax_ids)
        #         sheet.write(row,col+13,valRetBien10)
        #         sheet.write(row,col+14,valorRetBienes)
        #         sheet.write(row,col+15,valorRetServicios)
        #         sheet.write(row,col+16,valRetServ100)
        #         sheet.write(row,col+17,ret_obj.name[0:3])
        #         sheet.write(row,col+18,ret_obj.name[4:7])
        #         sheet.write(row,col+19,ret_obj.name[8:])
        #         sheet.write(row,col+20,ret_obj.sri_authorization.sri_authorization_code)
        #         sheet.write(row,col+21,base)
        #         sheet.write(row,col+22,codigo)
        #         sheet.write(row,col+23,porcentaje)
        #         sheet.write(row,col+24,ret)
        #
        #         contadores[4] += valRetBien10
        #         contadores[5] += valorRetBienes
        #         contadores[6] += valorRetServicios
        #         contadores[7] += valRetServ100
        #         contadores[8] += base
        #         contadores[9] += ret
        #
        #     row+=1
        # row+=1
        # sheet.merge_range(row, col+5, row, col+6, 'TOTAL GENERAL', header_row_style)
        # sheet.write(row, col + 8,contadores[0] , header_row_style)
        # sheet.write(row, col + 9,contadores[1], header_row_style)
        # sheet.write(row, col + 10,contadores[2], header_row_style)
        # sheet.write(row, col + 12,contadores[3], header_row_style)
        # sheet.write(row, col + 13,contadores[4], header_row_style)
        # sheet.write(row, col + 14,contadores[5], header_row_style)
        # sheet.write(row, col + 15,contadores[6], header_row_style)
        # sheet.write(row, col + 16,contadores[7], header_row_style)
        # sheet.write(row, col + 21,contadores[8], header_row_style)
        # sheet.write(row, col + 24,contadores[9], header_row_style)
        #
        # #Anulados
        # row += 2
        # sheet.merge_range(row, 1, row, 9, 'Retenciones Anuladas', header_row_style)
        # row += 1
        # sheet.write(row, col + 1, 'SERIE', header_row_style)
        # sheet.write(row, col + 2, 'SERIE', header_row_style)
        # sheet.write(row, col + 3, 'SECUENCIA', header_row_style)
        # sheet.write(row, col + 4, 'RUC', header_row_style)
        # sheet.write(row, col + 5, 'CLIENTE', header_row_style)
        # sheet.write(row, col + 6, 'AUTORIZACION', header_row_style)
        # sheet.write(row, col + 7, 'FECHA', header_row_style)
        # sheet.write(row, col + 8, 'ESTADO', header_row_style)
        # sheet.write(row, col + 9, 'TIPO DOCUMENTO', header_row_style)
        #
        # for inv in inv_obj_anulados:
        #     sheet.write(row, col + 1, inv.name[0:3])
        #     sheet.write(row, col + 2, inv.name[4:7])
        #     sheet.write(row, col + 3, inv.name[8:])
        #     sheet.write(row, col + 4, inv.partner_id.vat)
        #     sheet.write(row, col + 5, inv.partner_id.name)
        #     sheet.write(row, col + 6, inv.sri_authorization.sri_authorization_code)
        #     sheet.write(row, col + 7, str(inv.invoice_date))
        #     sheet.write(row, col + 8, 'Anulado')
        #     sheet.write(row, col + 9,'VALIDAR')