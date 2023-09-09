from datetime import datetime, timedelta

from odoo import models, fields, api
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DATE_FORMAT
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DATETIME_FORMAT
import logging
_logger = logging.getLogger(__name__)


class ReportTemplateEvaluationReporttView(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_evaluation.report_tmpl_evaluation_xls'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, lines):
        evaluation_name = self.env['op.evaluation.schedule'].search([('id', '=', data['evaluation_id'])])
        learning_level = self.env['op.learning.levels'].search([('id', '=', data['learning_level_id'])])
        report_name = evaluation_name.name + ' - ' + learning_level.name

        header_row_style = workbook.add_format({'bold': True,
                                                'align': 'center',
                                                'font_size': 10,
                                                'border': True})
        data_row_style = workbook.add_format({'font_size': 10,
                                              'border': True})

        # las sheet van a depender de la lista de admisiones
        admisiones = self.env['op.admission.register'].search([('id', 'in', data['admission_ids'])])
        for adm in admisiones:
            adm_name_sheet = adm.name.split(' - ')
            sheet = workbook.add_worksheet(adm_name_sheet[1])
            sheet.set_column(0,1,35)
            sheet.merge_range(0, 0, 0, 1, report_name, header_row_style)
            sheet.write(2, 0, 'Nombre', header_row_style)
            sheet.write(2, 1, 'Evaluacion', header_row_style)
            fila = 3
            for applica in adm.admission_ids:
                sheet.write(fila, 0, applica.student_id.name, data_row_style)
                sheet.write(fila, 1, 0.00, data_row_style)
                fila += 1