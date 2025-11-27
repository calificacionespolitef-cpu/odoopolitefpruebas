# -*- coding: utf-8 -*-

from datetime import date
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
    subject_id = fields.Many2one('op.subject', string='Subject')
    test_date = fields.Date(string='Test date')
    correction_date = fields.Date(string='Correction date')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation type', required=True)
    extra_date = fields.Date(string='Extra date')
    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')
    is_latest = fields.Boolean(string='Is Latest', default=False, copy=False)
    
    # CAMPOS PARA CONTROL DE VIGENCIA (14 días)
    expiration_date = fields.Date(
        string='Expiration Date',
        compute='_compute_expiration_date',
        store=True,
        help='Fecha de expiración (test_date + 14 días). Después de esta fecha el schedule no estará activo.'
    )

    @api.depends('test_date')
    def _compute_expiration_date(self):
        """
        Calcula la fecha de expiración (test_date + 14 días).
        Este campo SÍ se guarda en BD, por lo que se puede buscar eficientemente.
        """
        for schedule in self:
            if schedule.test_date:
                from datetime import timedelta
                schedule.expiration_date = schedule.test_date + timedelta(days=14)
            else:
                schedule.expiration_date = False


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
    
    # ============================================================================
    # ⭐ CAMPO AGREGADO: Para rastrear la admisión cuando se creó la evaluación
    # ============================================================================
    admission_register_id = fields.Many2one(
        'op.admission.register',
        string='Admission Register',
        help='Admission register when this evaluation was created'
    )
    # ============================================================================

    @api.model_create_single
    def create(self, vals_list):
        if 'description' in vals_list:
            if not vals_list['description']:
                vals_list['description'] = 'A mano'
        else:
            vals_list['description'] = 'A mano'
        evaluation = super(OpeneducatEvaluation, self).create(vals_list)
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
            return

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
                                                                           ('correction_date', '=', today),
                                                                           ('extra_date', '=', today)])
        self.evaluation_schedule_ids = evaluation_schedules
        if len(evaluation_schedules) > 0:
            self.state = 'En Fecha'
        else:
            self.state = 'Fuera de Fecha'

    @api.onchange('faculty_id')
    def _onchange_faculty_id(self):
        """
        FILTRO 1: AÑO ACADÉMICO
        Filtra los años académicos para mostrar solo aquellos asignados al profesor
        y que contengan al menos un horario de evaluación marcado como 'is_latest'.
        """
        if self.faculty_id:
            latest_schedules = self.env['op.evaluation.schedule'].search(
                [('is_latest', '=', True)])
            
            academic_year_ids_with_flag = latest_schedules.mapped('academic_year_id').ids

            domain = [
                ('id', 'in', academic_year_ids_with_flag),
                ('faculty_ids', 'in', self.faculty_id.id),
            ]
            
            if self.academic_year_id and self.academic_year_id.id not in self.env['op.academic.year'].search(domain).ids:
                self.academic_year_id = False
                
            return {'domain': {'academic_year_id': domain}}
        else:
            return {'domain': {'academic_year_id': []}}
    
    @api.onchange('academic_year_id', 'faculty_id')
    def _onchange_academic_year_faculty(self):
        if self.academic_year_id and self.faculty_id:
            admissions = self.env['op.admission.register'].search([
                ('academic_years_id', '=', self.academic_year_id.id)
            ])

            valid_admissions = []
            for adm in admissions:
                admission_auth = self.env['op.registry.faculties.subjects'].search([
                    ('op_admission_register_id', '=', adm.id)
                ])
                if admission_auth:
                    for line in admission_auth.faculties_subject_assignment_ids:
                        if line.faculty_id.id == self.faculty_id.id:
                            valid_admissions.append(adm.id)
                            break

            return {'domain': {'admission_register_id': [('id', 'in', valid_admissions)]}}

        return {'domain': {'admission_register_id': []}}
 
    @api.model
    def create(self, vals_list):
        # ============================================================================
        # ⭐ VALIDACIÓN AGREGADA: Bloquear calificaciones inválidas ANTES de crear
        # ============================================================================
        if 'student_grades_ids' in vals_list:
            for grade_data in vals_list['student_grades_ids']:
                if isinstance(grade_data, tuple) and len(grade_data) == 3:
                    grade_value = grade_data[2].get('grade', 0)
                    if grade_value not in [0, 5, 6, 7, 8, 9, 10]:
                        raise ValidationError(_(
                            '❌ NO SE PUEDE GUARDAR\n\n'
                            'Calificación inválida: %s\n\n'
                            '✓ Solo se permiten: 5, 6, 7, 8, 9, 10\n'
                            '✓ Use 0 solo para "Sin calificar"\n\n'
                            'Por favor corrija los valores antes de guardar.'
                        ) % grade_value)
        # ============================================================================
        # FIN VALIDACIÓN AGREGADA
        # ============================================================================
        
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
                    dict_op_subject_evaluation = {
                        'subject_id': value.evaluation_schedule_id.subject_id.id,
                        'evaluation': student.grade,
                        'extra': False,
                        'evaluation_type_id': value.evaluation_schedule_id.evaluation_type_id.id,
                        'op_evaluation_id': evalua.id}
                    self.env['op.subject.evaluation'].create(dict_op_subject_evaluation)
            else:
                dict_op_subject_evaluation = {'subject_id': value.evaluation_schedule_id.subject_id.id,
                                              'evaluation': student.grade,
                                              'extra': False,
                                              'evaluation_type_id': value.evaluation_schedule_id.evaluation_type_id.id}
                object_op_subject_evaluation = self.env['op.subject.evaluation'].create(dict_op_subject_evaluation)
                
                # ============================================================================
                # ⭐ MODIFICACIÓN: Agregar admission_register_id al crear la evaluación
                # ============================================================================
                dict_create = {'name': eval_name,
                               'student_id': student.student_id.id,
                               'course_id': value.evaluation_schedule_id.course_id.id,
                               'academic_year_id': value.evaluation_schedule_id.academic_year_id.id,
                               'faculty_id': value.faculty_id.id,
                               'admission_register_ids': [(6, False, [value.admission_register_id.id])],
                               'admission_register_id': value.admission_register_id.id,  # ← NUEVO CAMPO
                               'op_subject_evaluation_ids': [(6, False, object_op_subject_evaluation.id)],
                               'description': 'Autogenerada'}
                # ============================================================================
                
                self.env['op.evaluation'].create(dict_create)

        return value

    def write(self, vals):
        # ============================================================================
        # ⭐ VALIDACIÓN AGREGADA: Bloquear calificaciones inválidas ANTES de actualizar
        # ============================================================================
        if 'student_grades_ids' in vals:
            for grade_data in vals['student_grades_ids']:
                if isinstance(grade_data, tuple) and len(grade_data) >= 3:
                    if grade_data[0] in [0, 1]:  # 0=create, 1=update
                        grade_value = grade_data[2].get('grade')
                        if grade_value is not None and grade_value not in [0, 5, 6, 7, 8, 9, 10]:
                            raise ValidationError(_(
                                '❌ NO SE PUEDE GUARDAR\n\n'
                                'Calificación inválida: %s\n\n'
                                '✓ Solo se permiten: 5, 6, 7, 8, 9, 10\n'
                                '✓ Use 0 solo para "Sin calificar"\n\n'
                                'Por favor corrija los valores antes de guardar.'
                            ) % grade_value)
        # ============================================================================
        # FIN VALIDACIÓN AGREGADA
        # ============================================================================
        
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
        """
        Sobrescribe search para filtrar automáticamente por schedules vigentes
        cuando se accede desde la vista de maestros.
        """
        # Solo aplicar el filtro si viene desde el menú de maestros
        if self.env.context.get('filter_active_schedules'):
            from datetime import date
            today = date.today()
            
            # Agregar condición de vigencia al dominio
            args = args + [('evaluation_schedule_id.expiration_date', '>=', today)]
        
        return super(OpEvaluationToFaculties, self).search(args, offset, limit, order, count)


class OpStudentGrades(models.Model):
    _name = 'op.student.grades'
    _order = 'last_name ASC'

    student_id = fields.Many2one('op.student', string='Student', required=True)
    last_name = fields.Char(related='student_id.last_name')
    state = fields.Selection(related='student_id.state', string='Status', store=True)
    grade = fields.Integer(string='Grade', digits=2) 
    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')

    # ============================================================================
    # ⭐ VALIDACIÓN AGREGADA: Constrains para bloquear valores inválidos
    # ============================================================================
    @api.constrains('grade')
    def _check_grade_value(self):
        """
        Validación ESTRICTA que se ejecuta SIEMPRE al crear o modificar
        """
        valid_grades = [0, 5, 6, 7, 8, 9, 10]
        
        for record in self:
            if record.grade is not False and record.grade not in valid_grades:
                raise ValidationError(_(
                    '❌ CALIFICACIÓN INVÁLIDA\n\n'
                    'Solo se permiten los siguientes valores:\n'
                    '✓ 5, 6, 7, 8, 9, 10\n'
                    '✓ 0 (solo para "Sin calificar")\n\n'
                    '❌ NO se permiten:\n'
                    '  • Valores de 1 a 4\n'
                    '  • Valores mayores a 10 (como 70, 80, 100)\n'
                    '  • Números negativos\n'
                    '  • Decimales (7.5, 8.6, etc.)\n\n'
                    'Valor ingresado: %s\n'
                    'Por favor, use solo la escala 5-10.'
                ) % record.grade)
    # ============================================================================
    # FIN VALIDACIÓN AGREGADA
    # ============================================================================

    @api.onchange('grade')
    def _onchange_grade(self):
        # ============================================================================
        # ⭐ VALIDACIÓN MEJORADA: Mensajes más claros y completos
        # ============================================================================
        if self.grade is not False:
            valid_grades = [0, 5, 6, 7, 8, 9, 10]
            
            # Validación para valores mayores a 100 (mantener compatibilidad)
            if self.grade > 100:
                raise UserError(_('Grades can not be bigger than 100'))
            
            # Validación para escala 5-10
            if self.grade not in valid_grades:
                if self.grade < 0:
                    msg = 'No se permiten números negativos.'
                elif self.grade in [1, 2, 3, 4]:
                    msg = 'Valores menores a 5 no son válidos (excepto 0).'
                elif self.grade > 10:
                    msg = f'El valor {self.grade} es demasiado alto. Use escala 5-10.'
                else:
                    msg = 'Solo se permiten: 0, 5, 6, 7, 8, 9, 10'
                
                return {
                    'warning': {
                        'title': _('⚠️ Calificación Inválida'),
                        'message': _(msg + '\n\nNo podrá guardar hasta corregir este valor.')
                    }
                }
        # ============================================================================
        # FIN VALIDACIÓN MEJORADA
        # ============================================================================

    @api.onchange('student_id')
    def _onchange_student_id(self):
        if self.student_id:
            return UserError(_('Usted no puede modificar el estudiante, solo su nota.'))


class OpSubject(models.Model):
    _inherit = 'op.subject'

    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')
    abreviatura = fields.Char(string='Abreviatura', size=4, required=True)


class OpAdmissionRegister(models.Model):
    _inherit = 'op.admission.register'

    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')