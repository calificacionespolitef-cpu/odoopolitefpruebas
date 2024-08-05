# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportStudentsList(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_studentslist'
    _description = 'Students List Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))

        # Cargar la informacion que necesito en docs para que salga el reporte, o sea, la lista de estudiantes.

        # total = []
        model = self.env.context.get('active_model')
        # docs = self.env[model].browse(self.env.context.get('active_id'))

        admission_register = self.env['op.admission.register'].search([('id', '=', data['form']['admission_register_id'][0])])

        students_list = []
        admission_data = [{'name': admission_register.name}]
        no = 1
        for admission in admission_register.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
            if admission.state == 'done':
                student_obj = self.env['op.student'].search([('id', '=', admission.student_id.id), ('state', 'not in', ['Egresado', 'Baja definitiva', 'Baja Temporal'])])
                if len(student_obj) > 0:
                    student_dict = {'numero': no,
                                    'matricula': student_obj.gr_no,
                                    'nombre_estudiante': student_obj._get_name()}

                    students_list.append(student_dict)
                    no = no + 1

        docs = students_list
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data['form'],
            'docs_register': admission_data,
            'docs': docs,
        }
