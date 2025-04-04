# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError


class OpeneducatEvaluationConfiguration(models.Model):
    _name = 'openeducat.evaluation.configuration'

    name = fields.Char(string='Test Name', required=True)
    get_evaluation_type = fields.Selection([('Introducir', 'Introducir'),
                                            ('Promediar', 'Promediar'),
                                            ('Modular', 'Modular')], string='Get evaluation type')
    active = fields.Boolean(string='Active', default=True)
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type')


class OpeneducatEvaluationType(models.Model):
    _name = 'openeducat.evaluation.type'

    name = fields.Char(string='Evaluation type', required=True)
    evaluation_configuration_ids = fields.One2many('openeducat.evaluation.configuration', 'evaluation_type_id',
                                                   string='Configurations')


class OpenducatEvaluationSchedule(models.Model):
    _name = 'op.evaluation.schedule'

    name = fields.Char(string='Name')
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    learning_level_id = fields.Many2one('op.learning.levels', string='Learning level')
    course_id = fields.Many2one('op.course', string='Course')
    # admission_register_id = fields.Many2one('op.admission.register', string='Admission')
    subject_id = fields.Many2one('op.subject', string='Subject')
    test_date = fields.Date(string='Test date')
    correction_date = fields.Date(string='Correction date')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation type', required=True)
    extra_date = fields.Date(string='Extra date')
    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')


class OpeneducatSubjectEvaluations(models.Model):
    _name = 'op.subject.evaluation'

    subject_id = fields.Many2one('op.subject', string='Subject', required=True)
    evaluation = fields.Integer(string='Evaluation', digits=2)
    extra = fields.Boolean(string='Extraordinary')
    op_evaluation_id = fields.Many2one('op.evaluation')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Tipo')
    sent = fields.Boolean(default=False)


class OpeneducatEvaluation(models.Model):
    _inherit = 'op.evaluation'

    op_subject_evaluation_ids = fields.One2many('op.subject.evaluation', 'op_evaluation_id',
                                                string='Subjects evaluation')
    student_id = fields.Many2one('op.student')

    @api.model_create_single
    def create(self, vals_list):
        if 'description' in vals_list:
            if not vals_list['description']:
                vals_list['description'] = 'A mano'
        else:
            vals_list['description'] = 'A mano'
        evaluation = super(OpeneducatEvaluation, self).create(vals_list)
        # Check at Home
        # mail_server_id = self.env['ir.mail.server'].search([], limit=1)
        # for subject in evaluation.op_subject_evaluation_ids:
        #     if not subject.sent:
        #         mail_values = {
        #             'email_from': self.env.user.mail,
        #             'reply_to': self.env.user.mail,
        #             'email_to': self.student_id.email,
        #             'subject': 'Registro de Notas',
        #             'body_html': '<p>Se ha registrado una nota correspondiente a la asignatura %s, el registro es de %s.</p>' % (subject.subject_id.name, subject.evaluation),
        #             'notification': True,
        #             'auto_delete': True,
        #             'mail_server_id': mail_server_id.id,
        #         }
        #         mail = self.env['mail.mail'].sudo().create(mail_values)
        #         mail.send()
        #         subject.sent = True
        # # Crear los archivos analogos en la evaluacion para profesores.
        # existe_eval_profesor = self.env['op.evaluation.to.faculties'].search([
        #     ('faculty_id', '=', evaluation.faculty_id.id),
        #     ('academic_year_id', '=', evaluation.academic_year_id.id),
        #     ('admission_register_id', 'in', evaluation.admission_register_ids._ids)])
        # if len(existe_eval_profesor) > 0:
        #     # Comprobar que coincida la asignatura, para realizar las modificaciones
        #     for eva in evaluation.op_subject_evaluation_ids:
        #         for x in existe_eval_profesor:
        #             for s in x.student_grades_ids:
        #                 if x.subject_id.id == eva.subject_id.id and evaluation.student_id.id == s.student_id.id:
        #                     s.grade = eva.evaluation
        # else:
        #     # Crear student_grades para agregar
        #     student_grade_array = []
        #     subject = ''
        #     for eva in evaluation.op_subject_evaluation_ids:
        #         student_grade = self.env['op.student.grades'].create({'student_id': evaluation.student_id.id,
        #                                                               'grade': eva.evaluation})
        #         subject = eva.subject_id.id
        #         student_grade_array.append(student_grade.id)
        #     # Buscar schedule
        #     schedule = self.env['op.evaluation.schedule'].search([
        #         ('academic_year_id', '=', evaluation.academic_year_id.id),
        #         ('course_id', '=', evaluation.course_id.id),
        #         ('subject_id', '=', subject)])
        #     # Crear objeto profesor
        #     self.env['op.evaluation.to.faculties'].create({'faculty_id': evaluation.faculty_id.id,
        #                                                    'academic_year_id': evaluation.academic_year_id.id,
        #                                                    'admission_register_id': evaluation.admission_register_ids.id,
        #                                                    'subject_id': subject,
        #                                                    'evaluation_schedule_id': False,
        #                                                    'student_grades_ids': [(6, False, student_grade_array)]})

        return evaluation


class OpLearningLevels(models.Model):
    _inherit = 'op.learning.levels'

    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation Type')


class OpEvaluationToFaculties(models.Model):
    _name = 'op.evaluation.to.faculties'

    def _default_faculty(self):
        faculty = False
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        if len(employee) > 0:
            faculty = self.env['op.faculty'].search([('emp_id', '=', employee.id)])
        return faculty

    

    faculty_id = fields.Many2one('op.faculty', string='Faculty', required=True,
                                 default=lambda self: self._default_faculty())
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    admission_register_id = fields.Many2one('op.admission.register', string='Admission register', required=True)
    admission_register_ids = fields.One2many('op.admission.register', 'evaluation_to_faculties_id',
                                             string='Admission registers')
    subject_ids = fields.One2many('op.subject', 'op_eval_to_fac_id', string='Subjects', compute='_compute_subjects')
    subject_id = fields.Many2one('op.subject', string='Subject', required=True,
                                 domain="[('id', 'in', admission_register_id.course_id.subject_ids._ids)]")
    evaluation_schedule_id = fields.Many2one('op.evaluation.schedule', string='Eval. Schedule', required=True)
    student_grades_ids = fields.One2many('op.student.grades', 'evaluation_to_faculties_id', string='Student Grades', required=True)
    evaluation_schedule_ids = fields.One2many('op.evaluation.schedule', 'op_eval_to_fac_id', string='Ready', compute='compute_schedule_ids')
    state = fields.Selection([('En Fecha', 'En Fecha'), ('Fuera de Fecha', 'Fuera de Fecha')])

    _sql_constraints = [
        ('_unique_admission_subject', 'unique (admission_register_id, subject_id, faculty_id, evaluation_schedule_id)',
         "No puede duplicar una Evaluacion ya registrada por usted mismo"),
    ]
    
    

    @api.onchange('admission_register_id')
    def _onchange_admission_register_id(self):
        if self.student_grades_ids:
            return  # Evita borrar si ya hay estudiantes

        valores = []
        if self.admission_register_id:
            students = sorted(self.admission_register_id.admission_ids, key=lambda s: s.student_id.name)
            for student in students:
                if student.student_id.state in ['Al corriente', 'Baja temporal']:
                    valores.append((0, 0, {'student_id': student.student_id.id,'grade': 0.0}))

                                             
        self.student_grades_ids = valores

    @api.depends('admission_register_id')
    def _compute_subjects(self):
        vals = []
        if self.admission_register_id:
            admission_auth = self.env['op.registry.faculties.subjects'].search([
                ('op_admission_register_id', '=', self.admission_register_id.id)])
            for adm in self.admission_register_id.course_id.subject_ids:
                # Buscar si ya existe el registro de admision con esa asignatura
                duplicate = self.env['op.evaluation.to.faculties'].search([
                    ('admission_register_id', '=', self.admission_register_id.id),
                    ('subject_id', '=', adm.id),
                    ('faculty_id', '=', self.faculty_id.id)])
                if len(admission_auth) > 0:
                    for line in admission_auth.faculties_subject_assignment_ids:
                        if line.faculty_id.id == self.faculty_id.id and line.subject_id.id == adm.id:
                            if adm.id not in vals:
                                vals.append(adm.id)
        self.subject_ids = self.env['op.subject'].search([('id', 'in', vals)])

    def compute_schedule_ids(self):
        today = fields.Date().to_string(fields.Date().today())
        evaluation_schedules = self.env['op.evaluation.schedule'].search(['|', ('test_date', '=', today),
                                                                          ('correction_date', '=', today)])
        self.evaluation_schedule_ids = evaluation_schedules
        if len(evaluation_schedules) > 0:
            self.state = 'En Fecha'
        else:
            self.state = 'Fuera de Fecha'

    @api.onchange('faculty_id')
    def _onchange_faculty_id(self):
        if self.faculty_id:
            academic_years = self.env['op.academic.year'].search([
                ('faculty_ids', 'in', self.faculty_id.id)
            ])
            return {'domain': {'academic_year_id': [('id', 'in', academic_years.ids)]}}
        else:
            return {'domain': {'academic_year_id': []}}
    
    @api.onchange('academic_year_id', 'faculty_id')
    def _onchange_academic_year_faculty(self):
        if self.academic_year_id and self.faculty_id:
            # Buscar los registros de admisión asociados al año académico seleccionado
            admissions = self.env['op.admission.register'].search([
                ('academic_years_id', '=', self.academic_year_id.id)
            ])

            valid_admissions = []
            for adm in admissions:
                # Comprobamos si el faculty tiene relación con el register (asignaturas impartidas por ese faculty)
                admission_auth = self.env['op.registry.faculties.subjects'].search([
                    ('op_admission_register_id', '=', adm.id)
                ])
                if admission_auth:
                    for line in admission_auth.faculties_subject_assignment_ids:
                        if line.faculty_id.id == self.faculty_id.id:
                            valid_admissions.append(adm.id)
                            break

            # Establecemos el dominio en el campo Admission Register
            return {'domain': {'admission_register_id': [('id', 'in', valid_admissions)]}}

        # Si falta alguno de los dos campos, limpiamos el dominio
        return {'domain': {'admission_register_id': []}}
    
    # @api.onchange('academic_year_id', 'faculty_id')
    # def _onchange_admission_register_ids(self):
    #    vals = []
    #    if self.academic_year_id and self.faculty_id:
    #        # Buscar los admission register que pertenecen a ese academic_year
    #        admissions = self.env['op.admission.register'].search([
    #            ('academic_years_id', '=', self.academic_year_id.id)])
    #        if len(admissions) > 0:
    #            for adm in admissions:
    #                admission_auth = self.env['op.registry.faculties.subjects'].search([
    #                    ('op_admission_register_id', '=', adm.id)])
    #                if len(admission_auth) > 0:
    #                    for line in admission_auth.faculties_subject_assignment_ids:
    #                        if line.faculty_id.id == self.faculty_id.id and admission_auth.id not in vals:
    #                            vals.append(adm.id)
    #
    #    self.admission_register_ids = [(5, 0, 0)]
    #    self.admission_register_ids = self.env['op.admission.register'].search([('id', 'in', vals)])
 
    @api.model
    def create(self, vals_list):
        value = super(OpEvaluationToFaculties, self).create(vals_list)
        name_schedule = value.evaluation_schedule_id.name
        eval_name_out = ''
        for config_obj in value.evaluation_schedule_id.evaluation_type_id.evaluation_configuration_ids:
            if config_obj.name == name_schedule.split('/')[0]:
                eval_name_out += config_obj.name

        for student in value.student_grades_ids:
            eval_name = eval_name_out
            if student.student_id.gr_no:
                eval_name += '/' + student.student_id.gr_no
            else:
                eval_name += '/' + student.student_id.name

            evalua = self.env['op.evaluation'].search([('name', '=', eval_name),
                                                       ('academic_year_id', '=', value.academic_year_id.id),
                                                       ('course_id', '=', value.evaluation_schedule_id.course_id.id),
                                                       ('student_id', '=', student.student_id.id)])
            if len(evalua) > 0:
                existe_asignatura = False
                for subject in evalua.op_subject_evaluation_ids:
                    if subject == value.subject_id.id:
                        existe_asignatura = True
                        subject.write({'evaluation': student.grade})
                if not existe_asignatura:
                    # agregar en esa evaluacion la asignatura que me falta.
                    dict_op_subject_evaluation = {
                        'subject_id': value.evaluation_schedule_id.subject_id.id,
                        'evaluation': student.grade,
                        'extra': False,
                        'evaluation_type_id': value.evaluation_schedule_id.evaluation_type_id.id,
                        'op_evaluation_id': evalua.id}
                    self.env['op.subject.evaluation'].create(dict_op_subject_evaluation)
            else:
                # Crear el registro
                dict_op_subject_evaluation = {'subject_id': value.evaluation_schedule_id.subject_id.id,
                                              'evaluation': student.grade,
                                              'extra': False,
                                              'evaluation_type_id': value.evaluation_schedule_id.evaluation_type_id.id}
                object_op_subject_evaluation = self.env['op.subject.evaluation'].create(dict_op_subject_evaluation)
                dict_create = {'name': eval_name,
                               'student_id': student.student_id.id,
                               'course_id': value.evaluation_schedule_id.course_id.id,
                               'academic_year_id': value.evaluation_schedule_id.academic_year_id.id,
                               'faculty_id': value.faculty_id.id,
                               'admission_register_ids': [(6, False, [value.admission_register_id.id])],
                               'op_subject_evaluation_ids': [(6, False, object_op_subject_evaluation.id)],
                               'description': 'Autogenerada'}
                self.env['op.evaluation'].create(dict_create)

        return value

    def write(self, vals):
        value = super(OpEvaluationToFaculties, self).write(vals)
        if 'student_grades_ids' in vals:
            name_schedule = self.evaluation_schedule_id.name
            eval_name_out = ''
            for config_obj in self.evaluation_schedule_id.evaluation_type_id.evaluation_configuration_ids:
                if config_obj.name == name_schedule.split('/')[0]:
                    eval_name_out += config_obj.name

            for student in self.student_grades_ids:
                eval_name = eval_name_out
                if student.student_id.gr_no:
                    eval_name += '/' + student.student_id.gr_no
                else:
                    eval_name += '/' + student.student_id.name

                evalua = self.env['op.evaluation'].search([('name', '=', eval_name),
                                                           ('academic_year_id', '=', self.academic_year_id.id),
                                                           ('course_id', '=', self.evaluation_schedule_id.course_id.id),
                                                           ('student_id', '=', student.student_id.id)])
                if len(evalua) > 0:
                    for calificacion in evalua.op_subject_evaluation_ids:
                        if calificacion.subject_id.id == self.subject_id.id:
                            calificacion.write({'evaluation': student.grade})
        return value

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        if self.env.user.has_group('openeducat_core.group_op_back_office_admin') or self.env.user.has_group('openeducat_core.group_op_back_office'):
            return super(OpEvaluationToFaculties, self).search(args, offset, limit, order, count)
        else:
            return super(OpEvaluationToFaculties, self).search([('faculty_id', '=', self._default_faculty().id)], offset, limit, order, count)

    def read(self, fields=None, load='_classic_read'):
        res = super(OpEvaluationToFaculties, self).read(fields, load)
        for record in self:
            record.load_missing_students()
        return res    

    @api.model
    def load_missing_students(self):
        for record in self:
            existing_student_ids = record.student_grades_ids.mapped('student_id.id')
            students = sorted(record.admission_register_id.admission_ids, key=lambda s: s.student_id.name or '')
            new_vals = []

            for student in students:
                if student.student_id.state in ['Al corriente', 'Baja temporal'] and student.student_id.id not in existing_student_ids:
                    new_vals.append((0, 0, {
                        'student_id': student.student_id.id,'grade': 0.0}))

            if new_vals:
                record.student_grades_ids = [(4, sg.id) for sg in record.student_grades_ids] + new_vals



    # @api.model
    # def _get_faculties_domain(self):
    #    """Si el usuario es admin, muestra todo; si no, solo su información"""
    #    if self.env.user.has_group('base.group_system'):
    #        return []  # Sin restricciones para administradores
    #    return ['|', ('faculty_id.user_id', '=', self.env.uid), ('faculty_id.user_id', '=', False)]

class OpStudentGrades(models.Model):
    _name = 'op.student.grades'
    _order = 'last_name ASC'

    student_id = fields.Many2one('op.student', string='Student', required=True)
    last_name = fields.Char(related='student_id.last_name')
    state = fields.Selection(related='student_id.state', string='Status', store=True)
    grade = fields.Integer(string='Grade', digits=2) 
    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')

    @api.onchange('grade')
    def _onchange_grade(self):
        if self.grade:
            if self.grade > 100:
                raise UserError(_('Grades can not be bigger than 100'))

    @api.onchange('student_id')
    def _onchange_student_id(self):
        if self.student_id:
            return UserError(_('Usted no puede modificar el estudiante, solo su nota.'))


# class OpSubjectEvaluationLimits(models.Model):
#     _name = 'op.subject.evaluation.limits'
#
#     course_id = fields.Many2one('op.course', string='Course', required=True)
#     subject_id = fields.Many2one('op.subject', string='Subject', required=True)
#     limit = fields.Integer(string='Limit', required=True)
#     active = fields.Boolean(string='Active', default=True)
#     subject_ids = fields.One2many('op.subject', 'subject_eval_limit_id')
#
#     @api.onchange('course_id')
#     def _onchange_course_id(self):
#         if self.course_id:
#             self.subject_ids = self.course_id.subject_ids
#
#     @api.model_create_single
#     def create(self, vals_list):
#         duplicate = self.search([('course_id', '=', vals_list['course_id']),
#                                  ('subject_id', '=', vals_list['subject_id'])])
#         if len(duplicate) > 0:
#             raise ValidationError(_('You can not duplicate the configuration limits for a subject in a course.'))
#
#         return super(OpSubjectEvaluationLimits, self).create(vals_list)


class OpSubject(models.Model):
    _inherit = 'op.subject'

    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')
    abreviatura = fields.Char(string='Abreviatura', size=4, required=True)
    # subject_eval_limit_id = fields.Many2one('op.subject.evaluation.limits')


class OpAdmissionRegister(models.Model):
    _inherit = 'op.admission.register'

    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')