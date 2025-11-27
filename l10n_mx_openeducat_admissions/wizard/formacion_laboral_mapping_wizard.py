# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class FormacionLaboralMappingWizard(models.TransientModel):
    _name = 'formacion.laboral.mapping.wizard'
    _description = 'Wizard para mapear Formaciones Laborales'

    admission_id = fields.Many2one('op.admission', string='Admisión', required=True)
    old_register_id = fields.Many2one('op.admission.register', string='Registro Origen', required=True)
    new_register_id = fields.Many2one('op.admission.register', string='Registro Destino', required=True)
    mapping_line_ids = fields.One2many(
        'formacion.laboral.mapping.line', 
        'wizard_id', 
        string='Mapeo de Formaciones'
    )
    is_from_merge = fields.Boolean(string='Viene del Wizard de Fusión', default=False)
    merge_wizard_id = fields.Integer(string='ID del Wizard de Fusión')

    def action_confirm_mapping(self):
        """
        Aplica el mapeo y continúa con el movimiento de calificaciones
        """
        self.ensure_one()
        
        _logger.info("")
        _logger.info("="*70)
        _logger.info("[MAPEO FORMACION] Aplicando mapeo de formaciones laborales")
        _logger.info("[MAPEO FORMACION] Alumno: %s" % self.admission_id.student_id.name)
        
        # Crear diccionario de mapeo: {old_subject_id: new_subject_id}
        subject_mapping = {}
        for line in self.mapping_line_ids:
            if line.new_subject_id:
                subject_mapping[line.old_subject_id.id] = line.new_subject_id.id
                _logger.info("[MAPEO FORMACION] %s → %s" % (
                    line.old_subject_id.name, 
                    line.new_subject_id.name
                ))
        
        # Guardar el mapeo en el contexto para que lo use el método de movimiento
        context = dict(self.env.context)
        context['formacion_laboral_mapping'] = subject_mapping
        
        if self.is_from_merge:
            # Si viene del wizard de fusión, continuar con el proceso de fusión
            _logger.info("[MAPEO FORMACION] Continuando con wizard de fusión...")
            merge_wizard = self.env['merge.admission.wizard'].browse(self.merge_wizard_id)
            return merge_wizard.with_context(context).action_merge_registers_with_mapping()
        else:
            # Si viene del hook, aplicar el cambio de registro
            _logger.info("[MAPEO FORMACION] Aplicando cambio de registro...")
            self.admission_id.with_context(context).write({'register_id': self.new_register_id.id})
            return {'type': 'ir.actions.act_window_close'}


class FormacionLaboralMappingLine(models.TransientModel):
    _name = 'formacion.laboral.mapping.line'
    _description = 'Línea de Mapeo de Formación Laboral'

    wizard_id = fields.Many2one('formacion.laboral.mapping.wizard', string='Wizard', required=True, ondelete='cascade')
    old_subject_id = fields.Many2one('op.subject', string='Formación Origen', required=True)
    new_subject_id = fields.Many2one('op.subject', string='Formación Destino', required=True)
    available_subject_ids = fields.Many2many(
        'op.subject', 
        string='Formaciones Disponibles',
        compute='_compute_available_subjects'
    )
    schedule_name = fields.Char(string='Evaluación', readonly=True)

    @api.depends('wizard_id.new_register_id')
    def _compute_available_subjects(self):
        """
        Obtiene las formaciones laborales disponibles en el registro destino
        """
        for line in self:
            if line.wizard_id.new_register_id:
                # Buscar todas las materias de formación laboral en el nuevo registro
                faculty_evals = self.env['op.evaluation.to.faculties'].search([
                    ('admission_register_id', '=', line.wizard_id.new_register_id.id),
                    ('subject_id.name', 'ilike', 'FORMACION LABORAL BASICO')
                ])
                
                subject_ids = faculty_evals.mapped('subject_id')
                line.available_subject_ids = [(6, 0, subject_ids.ids)]
            else:
                line.available_subject_ids = [(6, 0, [])]