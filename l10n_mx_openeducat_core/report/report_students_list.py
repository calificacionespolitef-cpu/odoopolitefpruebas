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

        admission_register = ''
        academic_year = ''
        learning_level = ''
        if data.get('tipo_seleccion') == 'admission':
            admission_register = self.env['op.admission.register'].search([('id', '=', data['form']['admission_register_id'][0])])
        elif data.get('tipo_seleccion') == 'academic_year':
            academic_year = self.env['op.academic.year'].search([('id', '=', data['form']['academic_year_id'][0])])
            admission_register = self.env['op.admission.register'].search([('academic_years_id', '=', academic_year.id)])
        elif data.get('tipo_seleccion') == 'learning_level':
            learning_level = self.env['op.learning.levels'].search([('id', '=', data['form']['learning_level_id'][0])])
            admission_register = self.env['op.admission.register'].search(
                [('learning_levels_id', '=', learning_level.id)])

        students_list = []
        for adm in admission_register:
            lista_student = []
            admission_data = {'name': adm.name,
                              'students': []}
            no = 1
            for admission in adm.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                if admission.state == 'done':
                    student_obj = self.env['op.student'].search([('id', '=', admission.student_id.id), ('state', 'not in', ['Egresado', 'Baja definitiva', 'Baja Temporal'])])
                    if len(student_obj) > 0:
                        student_dict = {'numero': no,
                                        'matricula': student_obj.gr_no,
                                        'nombre_estudiante': student_obj._get_name()}

                        lista_student.append(student_dict)
                        no = no + 1

            admission_data['students'] = lista_student
            students_list.append(admission_data)

        docs = students_list
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data['form'],
            # 'docs_register': admission_data,
            'docs': docs,
        }
