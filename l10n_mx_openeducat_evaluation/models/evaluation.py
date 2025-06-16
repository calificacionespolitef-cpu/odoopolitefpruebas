# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
import re
from datetime import date


class OpeneducatEvaluationConfiguration(models.Model):
    _name = 'openeducat.evaluation.configuration'
    name = fields.Char(string='Test Name', required=True)
    get_evaluation_type = fields.Selection([('Introducir', 'Introducir'), ('Promediar', 'Promediar'), ('Modular', 'Modular')], string='Get evaluation type')
    active = fields.Boolean(string='Active', default=True)
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type')


class OpeneducatEvaluationType(models.Model):
    _name = 'openeducat.evaluation.type'
    name = fields.Char(string='Evaluation type', required=True)
    evaluation_configuration_ids = fields.One2many('openeducat.evaluation.configuration', 'evaluation_type_id', string='Configurations')


class OpenducatEvaluationSchedule(models.Model):
    _name = 'op.evaluation.schedule'

    name = fields.Char(string='Name', required=True)
    admission_register_id = fields.Many2one('op.admission.register', string='Admission', required=True, ondelete='cascade', index=True)
    subject_id = fields.Many2one('op.subject', string='Subject', required=True, index=True)
    
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    learning_level_id = fields.Many2one('op.learning.levels', string='Learning level')
    course_id = fields.Many2one('op.course', string='Course')
    test_date = fields.Date(string='Test date')
    correction_date = fields.Date(string='Correction date')
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation type', required=True)
    extra_date = fields.Date(string='Extra date')
    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')

    es_ultimo_parcial = fields.Boolean(string="Es Último Parcial", compute='_compute_es_ultimo_parcial', store=True)

    def _extraer_numero_parcial(self, nombre_parcial):
        if not nombre_parcial: return 0
        match = re.search(r'\d+', nombre_parcial)
        return int(match.group(0)) if match else 0

    @api.depends('admission_register_id', 'subject_id', 'name', 'test_date')
    def _compute_es_ultimo_parcial(self):
        keys_to_recalc = set(self.filtered(lambda r: r.admission_register_id and r.subject_id).mapped(lambda r: (r.admission_register_id.id, r.subject_id.id)))
        
        for ar_id, sub_id in keys_to_recalc:
            group_members = self.with_context(active_test=False).search([
                ('admission_register_id', '=', ar_id),
                ('subject_id', '=', sub_id)
            ])
            if group_members:
                latest_rec = max(group_members, key=lambda r: (self._extraer_numero_parcial(r.name), r.test_date or date.min, r.id))
                if not latest_rec.es_ultimo_parcial:
                    latest_rec.es_ultimo_parcial = True
                (group_members - latest_rec).filtered(lambda r: r.es_ultimo_parcial).write({'es_ultimo_parcial': False})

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
    op_subject_evaluation_ids = fields.One2many('op.subject.evaluation', 'op_evaluation_id', string='Subjects evaluation')
    student_id = fields.Many2one('op.student')

    @api.model_create_single
    def create(self, vals_list):
        if 'description' in vals_list and not vals_list['description']:
            vals_list['description'] = 'A mano'
        elif 'description' not in vals_list:
            vals_list['description'] = 'A mano'
        return super(OpeneducatEvaluation, self).create(vals_list)


class OpLearningLevels(models.Model):
    _inherit = 'op.learning.levels'
    evaluation_type_id = fields.Many2one('openeducat.evaluation.type', string='Evaluation Type')


class OpEvaluationToFaculties(models.Model):
    _name = 'op.evaluation.to.faculties'

    def _default_faculty(self):
        return self.env['op.faculty'].search([('emp_id.user_id', '=', self.env.uid)], limit=1)

    faculty_id = fields.Many2one('op.faculty', string='Faculty', required=True, default=lambda self: self._default_faculty())
    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    admission_register_id = fields.Many2one('op.admission.register', string='Admission register', required=True)
    subject_id = fields.Many2one('op.subject', string='Subject', required=True, domain="[('id', 'in', admission_register_id.course_id.subject_ids._ids)]")
    
    # --- CAMBIO 1: ELIMINAMOS EL DOMAIN DE AQUÍ ---
    evaluation_schedule_id = fields.Many2one('op.evaluation.schedule', string='Eval. Schedule', required=True)

    is_latest_partial_record = fields.Boolean(related='evaluation_schedule_id.es_ultimo_parcial', store=True, readonly=True)

    admission_register_ids = fields.One2many('op.admission.register', 'evaluation_to_faculties_id', string='Admission registers')
    subject_ids = fields.One2many('op.subject', 'op_eval_to_fac_id', string='Subjects', compute='_compute_subjects')
    student_grades_ids = fields.One2many('op.student.grades', 'evaluation_to_faculties_id', string='Student Grades', required=True)
    evaluation_schedule_ids = fields.One2many('op.evaluation.schedule', 'op_eval_to_fac_id', string='Ready', compute='compute_schedule_ids')
    state = fields.Selection([('En Fecha', 'En Fecha'), ('Fuera de Fecha', 'Fuera de Fecha')])

    _sql_constraints = [('_unique_admission_subject', 'unique (admission_register_id, subject_id, faculty_id, evaluation_schedule_id)', "No puede duplicar una Evaluacion ya registrada por usted mismo")]
    
    # --- CAMBIO 2: AÑADIMOS ESTA NUEVA FUNCIÓN ONCHANGE ---
    @api.onchange('admission_register_id', 'subject_id')
    def _onchange_filter_schedules(self):
        """
        Esta función actualiza dinámicamente el dominio del campo `evaluation_schedule_id`
        cada vez que el usuario cambia el registro de admisión o la materia.
        """
        # Limpiamos el valor anterior para forzar al usuario a re-seleccionar
        self.evaluation_schedule_id = False
        
        if self.admission_register_id and self.subject_id:
            domain = [
                ('es_ultimo_parcial', '=', True),
                ('admission_register_id', '=', self.admission_register_id.id),
                ('subject_id', '=', self.subject_id.id)
            ]
            return {'domain': {'evaluation_schedule_id': domain}}
        else:
            # Si no hay suficiente información, no mostramos ninguna opción.
            return {'domain': {'evaluation_schedule_id': [('id', '=', 0)]}}

    @api.onchange('admission_register_id')
    def _onchange_admission_register_id(self):
        if self.student_grades_ids: return
        valores = []
        if self.admission_register_id:
            students = sorted(self.admission_register_id.admission_ids, key=lambda s: s.student_id.name or '')
            for student in students:
                if student.student_id.state in ['Al corriente', 'Baja temporal']:
                    valores.append((0, 0, {'student_id': student.student_id.id, 'grade': 0.0}))
        self.student_grades_ids = valores

    @api.depends('admission_register_id')
    def _compute_subjects(self):
        vals = []
        if self.admission_register_id:
            admission_auth = self.env['op.registry.faculties.subjects'].search([('op_admission_register_id', '=', self.admission_register_id.id)])
            for adm in self.admission_register_id.course_id.subject_ids:
                duplicate = self.env['op.evaluation.to.faculties'].search([('admission_register_id', '=', self.admission_register_id.id), ('subject_id', '=', adm.id), ('faculty_id', '=', self.faculty_id.id)])
                if len(admission_auth) > 0:
                    for line in admission_auth.faculties_subject_assignment_ids:
                        if line.faculty_id.id == self.faculty_id.id and line.subject_id.id == adm.id:
                            if adm.id not in vals:
                                vals.append(adm.id)
        self.subject_ids = self.env['op.subject'].search([('id', 'in', vals)])

    def compute_schedule_ids(self):
        today = fields.Date.to_string(fields.Date.today())
        evaluation_schedules = self.env['op.evaluation.schedule'].search(['|', ('test_date', '=', today), ('correction_date', '=', today)])
        self.evaluation_schedule_ids = evaluation_schedules
        if len(evaluation_schedules) > 0:
            self.state = 'En Fecha'
        else:
            self.state = 'Fuera de Fecha'

    @api.onchange('faculty_id')
    def _onchange_faculty_id(self):
        if self.faculty_id:
            academic_years = self.env['op.academic.year'].search([('faculty_ids', 'in', self.faculty_id.id)])
            return {'domain': {'academic_year_id': [('id', 'in', academic_years.ids)]}}
        return {'domain': {'academic_year_id': []}}
    
    @api.onchange('academic_year_id', 'faculty_id')
    def _onchange_academic_year_faculty(self):
        if self.academic_year_id and self.faculty_id:
            admissions = self.env['op.admission.register'].search([('academic_years_id', '=', self.academic_year_id.id)])
            valid_admissions = []
            for adm in admissions:
                admission_auth = self.env['op.registry.faculties.subjects'].search([('op_admission_register_id', '=', adm.id)])
                if admission_auth:
                    for line in admission_auth.faculties_subject_assignment_ids:
                        if line.faculty_id.id == self.faculty_id.id:
                            valid_admissions.append(adm.id)
                            break
            return {'domain': {'admission_register_id': [('id', 'in', valid_admissions)]}}
        return {'domain': {'admission_register_id': []}}

    @api.model
    def create(self, vals):
        return super(OpEvaluationToFaculties, self).create(vals)

    def write(self, vals):
        return super(OpEvaluationToFaculties, self).write(vals)

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        if self.env.user.has_group('openeducat_core.group_op_back_office_admin') or self.env.user.has_group('openeducat_core.group_op_back_office'):
            return super(OpEvaluationToFaculties, self).search(args, offset, limit, order, count)
        else:
            faculty = self._default_faculty()
            if faculty:
                args = [('faculty_id', '=', faculty.id)] + args
            else:
                args = [('id', '=', 0)] + args
            return super(OpEvaluationToFaculties, self).search(args, offset, limit, order, count)

    def read(self, fields=None, load='_classic_read'):
        res = super(OpEvaluationToFaculties, self).read(fields, load)
        self.load_missing_students()
        return res

    def load_missing_students(self):
        for record in self:
            if not record.admission_register_id: continue
            existing_student_ids = record.student_grades_ids.mapped('student_id.id')
            new_vals = []
            for student_adm in sorted(record.admission_register_id.admission_ids, key=lambda s: s.student_id.name or ''):
                if student_adm.student_id.state in ['Al corriente', 'Baja temporal'] and student_adm.student_id.id not in existing_student_ids:
                    new_vals.append((0, 0, {'student_id': student_adm.student_id.id, 'grade': 0.0}))
            if new_vals:
                record.student_grades_ids = new_vals


class OpStudentGrades(models.Model):
    _name = 'op.student.grades'
    _order = 'last_name ASC'

    student_id = fields.Many2one('op.student', string='Student', required=True)
    last_name = fields.Char(related='student_id.last_name', store=True)
    state = fields.Selection(related='student_id.state', string='Status', store=True)
    grade = fields.Integer(string='Grade', digits=2) 
    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')

    @api.onchange('grade')
    def _onchange_grade(self):
        if self.grade and self.grade > 100:
            raise UserError(_('Grades can not be bigger than 100'))

    @api.onchange('student_id')
    def _onchange_student_id(self):
        if self.student_id and self._origin:
            raise UserError(_('Usted no puede modificar el estudiante, solo su nota.'))


class OpSubject(models.Model):
    _inherit = 'op.subject'
    op_eval_to_fac_id = fields.Many2one('op.evaluation.to.faculties')
    abreviatura = fields.Char(string='Abreviatura', size=4, required=True)


class OpAdmissionRegister(models.Model):
    _inherit = 'op.admission.register'
    evaluation_to_faculties_id = fields.Many2one('op.evaluation.to.faculties')
