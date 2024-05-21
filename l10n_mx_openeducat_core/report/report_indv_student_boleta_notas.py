# -*- coding: utf-8 -*-

import time
from odoo import api, models, fields, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportStudentBoletaNotas(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_studentboleta_notas'
    _description = 'Boleta de Notas Individual'

    @api.model
    def _get_report_values(self, docids, data=None):
        model = self.env.context.get('active_model')
        students = self.env['op.student'].search([('id', '=', data['student_id'])])
        docs_data = []
        data['company_name'] = self.env.user.company_id.name

        academic_year_id = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register_id = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])])
        evaluation_config_id = data['evaluation_type']

        today = fields.Date().from_string(fields.Date().today())
        docs = [{'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year),
                 'evaluation_config': evaluation_config_id}]

        # Buscar todos los estudiantes y recorrer los fees pagados
        # students = self.env['op.student'].search([], order='name ASC')
        lista_valores = []
        for adm in admission_register_id.admission_ids:
            if adm.student_id.id == students.id:
                student_dict = {'student_name': adm.student_id.name,
                                'matricula': adm.student_id.gr_no,
                                'ciclo_escolar': admission_register_id.learning_levels_id.name,
                                'materias': [],
                                'evaluado': False}
                eval_name = evaluation_config_id.upper() + '/' + adm.student_id.gr_no
                evaluations = self.env['op.evaluation'].search(
                    [('student_id', '=', adm.student_id.id), ('name', '=', eval_name)])
                if len(evaluations) == 1:
                    for asig in evaluations.op_subject_evaluation_ids:
                        materia_dict = {'materia': asig.subject_id.name,
                                        'eval': asig.evaluation}
                        student_dict['materias'].append(materia_dict)
                    if len(student_dict['materias']) > 0:
                        student_dict['evaluado'] = True
                lista_valores.append(student_dict)

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs_lista': lista_valores,
            'docs': docs,
            'time': time,
        }

