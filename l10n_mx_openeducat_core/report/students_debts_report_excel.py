from datetime import datetime, timedelta

from odoo import models, fields, api
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DATE_FORMAT
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DATETIME_FORMAT
import logging
_logger = logging.getLogger(__name__)


class ReportStudentsDebtsReporttView(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_students_debts_xls'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data,lines):
        report_name = 'Students Debts'
        sheet = workbook.add_worksheet()

        academic_year = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register = self.env['op.admission.register'].search([('id', 'in', data['admission_id'])])
        # admission_register = self.env['op.admission.register'].search([('id', '=', data['admission_id'])])
        admission_name = ''
        for adm_name in admission_register:
            admission_name += adm_name.name + '/'

        header_row_style = workbook.add_format({'bold': True,
                                                'align': 'center',
                                                'font_size': 10,
                                                'border': True})
        data_row_style = workbook.add_format({'font_size': 10,
                                              'border': True})

        sheet.merge_range(0, 1, 0, 5, 'INSTITUTO POLITECNICO DE LA FRONTERA', header_row_style)
        sheet.merge_range(1, 1, 1, 3, 'GRUPO: ' + admission_name, header_row_style)
        sheet.merge_range(1, 4, 1, 5, 'REPORTE DE ADEUDO', header_row_style)

        sheet.write(4, 1, 'Nombre Completo', header_row_style)
        sheet.write(4, 2, 'Matr.', header_row_style)
        sheet.write(4, 3, 'Curso/Admision', header_row_style)
        sheet.write(4, 4, 'Adeudo', header_row_style)
        sheet.write(4, 5, 'Telef. Celular', header_row_style)

        row = 5
        col = 1
        students_list = []

        states_list = []
        if data['state_active']:
            states_list.append('Al corriente')
        if data['state_baja_temporal']:
            states_list.append('Baja temporal')
        if data['state_baja_definitiva']:
            states_list.append('Baja definitiva')

        for adm_obj in admission_register:
            for ar in adm_obj.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                student = self.env['op.student'].search([('state', 'in', states_list),
                                                         ('id', '=', ar.student_id.id)])
                if len(student) > 0:
                    for student_course in student.course_detail_ids:
                        if student_course.course_id.id in data['parent_course_ids']:
                            if len(student.pending_payment_ids) > 0:
                                adeudo = 0.00
                                for pending in student.pending_payment_ids:
                                    if pending.product_id.id == adm_obj.product_id.id:
                                        adeudo += pending.invoice_id.amount_total
                                if adeudo > 0.0:
                                    sheet.write(row, col, student.name, data_row_style)
                                    sheet.write(row, col+1, student.gr_no, data_row_style)
                                    sheet.write(row, col+2, adm_obj.name, data_row_style)
                                    sheet.write(row, col+3, adeudo, data_row_style)
                                    sheet.write(row, col+4, student.mobile, data_row_style)
                                    row += 1
                        elif len(data['parent_course_ids']) == 0:
                            if len(student.pending_payment_ids) > 0:
                                adeudo = 0.00
                                for pending in student.pending_payment_ids:
                                    if pending.product_id.id == adm_obj.product_id.id:
                                        adeudo += pending.invoice_id.amount_total
                                if adeudo > 0.0:
                                    sheet.write(row, col, student.name, data_row_style)
                                    sheet.write(row, col+1, student.gr_no, data_row_style)
                                    sheet.write(row, col+2, adm_obj.name, data_row_style)
                                    sheet.write(row, col+3, adeudo, data_row_style)
                                    sheet.write(row, col+4, student.mobile, data_row_style)
                                    row += 1
