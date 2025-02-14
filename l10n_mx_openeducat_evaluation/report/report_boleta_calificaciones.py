# -*- coding: utf-8 -*-

import time
from odoo import fields, api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportBoletaCalif(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_evaluation.report_boletacalif'
    _description = 'Boleta de Calificaciones'

    @api.model
    def _get_report_values(self, docids, data=None):
        # if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
        #     raise UserError(_("Form content is missing, this report cannot be printed."))

        # total = []
        model = self.env.context.get('active_model')
        company = self.env.context.get('allowed_company_ids')

        # docs = self.env[model].browse(self.env.context.get('active_id'))
        academic_year_id = self.env['op.academic.year'].search([('id', '=', data['academic_year_id'])])
        admission_register_id = self.env['op.admission.register'].search([('id', '=', data['admission_register_id'])])
        evaluation_config_id = data['evaluation_config_id']
        docs = []
        if len(admission_register_id) == 0:
            admission_register_ids = self.env['op.admission.register'].search([
                ('academic_years_id', '=', academic_year_id.id)])
            for admission_register_id in admission_register_ids:
                course = self.env['op.course'].search([('id', '=', admission_register_id.course_id.id)])

                asignaturas = []
                for asigna in course.subject_ids:
                    asignaturas.append({'nombre': asigna.abreviatura})

                today = fields.Date().from_string(fields.Date().today())
                # docs = [{'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year),
                #          'evaluation_config': evaluation_config_id,
                #          'grupo': admission_register_id.name,
                #          'asignaturas': asignaturas}]

                # Buscar todos los estudiantes y recorrer los fees pagados
                # students = self.env['op.student'].search([], order='name ASC')
                lista_valores = []
                no = 1
                for adm in admission_register_id.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                    if adm.student_id.state == 'Al corriente':
                        student_dict = {'no': no,
                                        'student_name': adm.student_id._get_name(),
                                        'matricula': adm.student_id.gr_no,
                                        'materias': [],
                                        'evaluado': False}
                        eval_name = evaluation_config_id + '/' + adm.student_id.gr_no

                        # evaluations = self.env['op.evaluation'].search(
                        #    [('student_id', '=', adm.student_id.id), ('name', '=', eval_name)])

                        # if len(evaluations) == 1:
                        #    for asigna in course.subject_ids:
                        #        for asig in evaluations.op_subject_evaluation_ids:
                        #            if asigna.id == asig.subject_id.id:
                        #                materia_dict = {'materia': asig.subject_id.abreviatura,
                        #                                'eval': asig.evaluation}
                        #                student_dict['materias'].append(materia_dict)
                        #        if len(student_dict['materias']) > 0:
                        #            student_dict['evaluado'] = True
                        # elif len(evaluations) == 0:
                        #    for asig in course.subject_ids:
                        #        student_dict['materias'].append({'materia': asig.abreviatura,
                        #                                         'eval': 'N/E'})
                        evaluations = self.env['op.evaluation'].search([
                            ('student_id', '=', adm.student_id.id),
                            ('name', 'ilike', evaluation_config_id)
                        ])

                        subject_evaluations = self.env['op.subject.evaluation'].search([
                            ('op_evaluation_id', 'in', evaluations.ids)
                        ])

                        # Creamos un diccionario con las materias para facilitar la asignación exacta en el orden correcto
                        materias_dict = {asigna.id: {'materia': asigna.abreviatura, 'eval': 'N/E'} for asigna in course.subject_ids}

                        subject_evaluations = []
                        for asigna in course.subject_ids:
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
                        student_dict['materias'] = [materias_dict[asigna.id] for asigna in course.subject_ids]
             
                        lista_valores.append(student_dict)
                        no += 1

                docs.append({'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year),
                             'evaluation_config': evaluation_config_id,
                             'grupo': admission_register_id.name,
                             'asignaturas': asignaturas,
                             'lista_valores': lista_valores})

        else:
            course = self.env['op.course'].search([('id', '=', admission_register_id.course_id.id)])

            asignaturas = []
            for asigna in course.subject_ids:
                asignaturas.append({'nombre': asigna.abreviatura})

            today = fields.Date().from_string(fields.Date().today())

            # Buscar todos los estudiantes y recorrer los fees pagados
            # students = self.env['op.student'].search([], order='name ASC')
            lista_valores = []
            no = 1
            for adm in admission_register_id.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                if adm.student_id.state == 'Al corriente':
                    student_dict = {'no': no,
                                    'student_name': adm.student_id._get_name(),
                                    'matricula': adm.student_id.gr_no,
                                    'materias': [],
                                    'evaluado': False}
                    eval_name = evaluation_config_id + '/' + adm.student_id.gr_no
                    # evaluations = self.env['op.evaluation'].search(
                    #     [('student_id', '=', adm.student_id.id), ('name', '=', eval_name)])

                    # evaluations = self.env['op.evaluation'].search(
                    #    [('student_id', '=', adm.student_id.id)])


                    # if len(evaluations) == 1:
                    #    for asigna in course.subject_ids:
                    #        for asig in evaluations.op_subject_evaluation_ids:
                    #            if asigna.id == asig.subject_id.id:
                    #                materia_dict = {'materia': asig.subject_id.abreviatura,
                    #                                'eval': asig.evaluation}
                    #                student_dict['materias'].append(materia_dict)
                    #        if len(student_dict['materias']) > 0:
                    #            student_dict['evaluado'] = True
                    # elif len(evaluations) == 0:
                    #    for asig in course.subject_ids:
                    #        student_dict['materias'].append({'materia': asig.abreviatura,
                    #                                         'eval': 'N/E'})
                    
                    evaluations = self.env['op.evaluation'].search([
                        ('student_id', '=', adm.student_id.id),
                        ('name', 'ilike', evaluation_config_id)
                    ])

                    subject_evaluations = self.env['op.subject.evaluation'].search([
                        ('op_evaluation_id', 'in', evaluations.ids)
                    ])

                    # Creamos un diccionario con las materias para facilitar la asignación exacta en el orden correcto
                    materias_dict = {asigna.id: {'materia': asigna.abreviatura, 'eval': 'N/E'} for asigna in course.subject_ids}

                    subject_evaluations = []
                    for asigna in course.subject_ids:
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
                    student_dict['materias'] = [materias_dict[asigna.id] for asigna in course.subject_ids]


                    lista_valores.append(student_dict)
                    no += 1

            docs.append({'fecha': str(today.day) + '/' + str(today.month) + '/' + str(today.year),
                         'evaluation_config': evaluation_config_id,
                         'grupo': admission_register_id.name,
                         'asignaturas': asignaturas,
                         'lista_valores': lista_valores})

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data,
            # 'docs_lista': lista_valores,
            'docs': docs,
            'time': time,
        }
