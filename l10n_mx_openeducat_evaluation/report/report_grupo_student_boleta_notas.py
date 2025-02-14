# -*- coding: utf-8 -*-

import time
from odoo import api, models, fields, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportBoletaEstCalifica(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_evaluation.report_boletaestcalifica'

    @api.model
    def _get_report_values(self, docids, data=None):
        model = self.env.context.get('active_model')
        # students = self.env['op.student'].search([('id', '=', data['student_id'])])
        docs_data = []
        data['company_name'] = self.env.user.company_id.name

        academic_year_id = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register_id = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])])
        evaluation_config_id = data['evaluation_config_id']

        today = fields.Date().from_string(fields.Date().today())
        docs = [{'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year),
                 'evaluation_config': evaluation_config_id}]

        # Buscar todos los estudiantes y recorrer los fees pagados
        # students = self.env['op.student'].search([], order='name ASC')
        lista_valores = []
        for adm in admission_register_id.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                student_dict = {'student_name': adm.student_id._get_name(),
                                'matricula': adm.student_id.gr_no,
                                'ciclo_escolar': admission_register_id.learning_levels_id.name,
                                'materias': [],
                                'evaluado': False}

                # Creamos un diccionario con las materias para facilitar la asignación exacta en el orden correcto
                # materias_dict = {asigna.id: {'materia': asigna.abreviatura, 'eval': 'N/E'} for asigna in admission_register_id.course_id.subject_ids}
                materias_dict = {asigna.id: {'materia': asigna.name, 'eval': 'N/E'} for asigna in admission_register_id.course_id.subject_ids}

                # Buscar las últimas evaluaciones por materia para el estudiante y evaluación seleccionada
                subject_evaluations = []
                for asigna in admission_register_id.course_id.subject_ids:
                    last_evaluation = self.env['op.subject.evaluation'].search([
                        ('op_evaluation_id.student_id', '=', adm.student_id.id),
                        ('op_evaluation_id.academic_year_id', '=', academic_year_id.id),
                        ('op_evaluation_id.name', 'ilike', evaluation_config_id),
                        ('subject_id', '=', asigna.id),
                    ], order='write_date desc', limit=1)

                    if last_evaluation:
                        subject_evaluations.append(last_evaluation)

                # Asignamos las calificaciones encontradas al diccionario
                for se in subject_evaluations:
                    if se.subject_id.id in materias_dict:
                        materias_dict[se.subject_id.id]['eval'] = se.evaluation
                        student_dict['evaluado'] = True

                # Pasamos las materias en el orden correcto al estudiante
                student_dict['materias'] = [materias_dict[asigna.id] for asigna in admission_register_id.course_id.subject_ids]

                lista_valores.append(student_dict)

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            'docs_lista': lista_valores,
            'docs': docs,
            'time': time,
        }

