# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class FormacionLaboralMappingWizard(models.TransientModel):
    _name = 'formacion.laboral.mapping.wizard'
    _description = 'Wizard para mapear formaciones laborales entre registros'

    admission_id = fields.Many2one('op.admission', string='Admisión', required=True)
    old_register_id = fields.Many2one('op.admission.register', string='Registro Origen', required=True)
    new_register_id = fields.Many2one('op.admission.register', string='Registro Destino', required=True)
    mapping_line_ids = fields.One2many('formacion.laboral.mapping.line', 'wizard_id', string='Mapeos')
    is_from_merge = fields.Boolean(string='Viene del wizard de fusión', default=False)
    merge_wizard_id = fields.Integer(string='ID del wizard de fusión')

    def action_confirm_mapping(self):
        """Confirmar el mapeo y ejecutar el cambio de registro"""
        _logger.info("[WIZARD CONFIRM] Confirmando mapeo de formaciones...")
        
        # Validar que todas las líneas tengan una formación destino seleccionada
        empty_lines = self.mapping_line_ids.filtered(lambda l: not l.new_subject_id)
        if empty_lines:
            raise ValidationError(
                "Debe seleccionar una Formación Destino para todas las líneas.\n\n"
                "Líneas sin seleccionar:\n" + 
                "\n".join([f"- {line.old_subject_id.name} ({line.schedule_name})" for line in empty_lines])
            )
        
        # Construir el diccionario de mapeo: {old_subject_id: new_subject_id}
        # ✅ IGUAL QUE EL MERGE
        subject_mapping = {}
        for line in self.mapping_line_ids:
            subject_mapping[line.old_subject_id.id] = line.new_subject_id.id
            _logger.info("[WIZARD CONFIRM] Mapeo: %s → %s" % (
                line.old_subject_id.id,
                line.new_subject_id.id
            ))
        
        _logger.info("[WIZARD CONFIRM] Total mapeos: %s" % len(subject_mapping))
        
        # Si viene del wizard de fusión, retornar al wizard de fusión con el mapeo
        if self.is_from_merge and self.merge_wizard_id:
            _logger.info("[WIZARD CONFIRM] Retornando al wizard de fusión...")
            merge_wizard = self.env['merge.admission.wizard'].browse(self.merge_wizard_id)
            
            # Ejecutar la fusión con el mapeo
            return merge_wizard.with_context(formacion_laboral_mapping=subject_mapping).action_merge_registers_with_mapping()
        else:
            # ✅ Ejecutar enroll_student SALTANDO la parte de fees
            _logger.info("[WIZARD CONFIRM] Ejecutando enroll_student con mapeo (sin fees)...")
            
            # Llamar a enroll_student con skip_fees=True para evitar error de producto
            result = self.admission_id.with_context(formacion_laboral_mapping=subject_mapping).enroll_student(skip_fees=True)
            
            # Cerrar el wizard y volver a la admisión
            return {'type': 'ir.actions.act_window_close'}


class FormacionLaboralMappingLine(models.TransientModel):
    _name = 'formacion.laboral.mapping.line'
    _description = 'Línea de mapeo de formación laboral'

    wizard_id = fields.Many2one('formacion.laboral.mapping.wizard', string='Wizard', required=True, ondelete='cascade')
    old_subject_id = fields.Many2one('op.subject', string='Formación Origen', required=True, readonly=True)
    schedule_name = fields.Char(string='Parcial/Examen', readonly=True)
    new_subject_id = fields.Many2one('op.subject', string='Formación Destino')  # ✅ SIN required=True
    available_subject_ids = fields.Many2many('op.subject', compute='_compute_available_subjects', string='Formaciones Disponibles')

    @api.depends('wizard_id.new_register_id', 'schedule_name')
    def _compute_available_subjects(self):
        """Calcular las formaciones laborales disponibles en el registro destino"""
        _logger.info("[COMPUTE] ========================================")
        _logger.info("[COMPUTE] Calculando formaciones disponibles...")
        
        for line in self:
            _logger.info("[COMPUTE] Línea ID: %s" % (line.id or 'nueva'))
            _logger.info("[COMPUTE] - Wizard ID: %s" % (line.wizard_id.id if line.wizard_id else 'None'))
            _logger.info("[COMPUTE] - New Register ID: %s" % (line.wizard_id.new_register_id.id if line.wizard_id and line.wizard_id.new_register_id else 'None'))
            _logger.info("[COMPUTE] - Schedule Name: %s" % line.schedule_name)
            _logger.info("[COMPUTE] - Old Subject: %s" % (line.old_subject_id.name if line.old_subject_id else 'None'))
            
            if line.wizard_id.new_register_id and line.schedule_name:
                # CRÍTICO: Extraer solo el tipo de evaluación (antes del /)
                # Ejemplo: "PARCIAL 1 SEMESTRAL/FORMACION LABORAL BASICO - INFORMATICA" → "PARCIAL 1 SEMESTRAL"
                schedule_parts = line.schedule_name.split('/')
                schedule_type = schedule_parts[0].strip() if schedule_parts else line.schedule_name
                
                # Remover sufijos de turno del tipo de evaluación
                for suffix in [' MAT', ' VES', ' MATUTINO', ' VESPERTINO']:
                    if schedule_type.endswith(suffix):
                        schedule_type = schedule_type.replace(suffix, '').strip()
                        break
                
                # Buscar formaciones laborales disponibles con el mismo schedule TYPE (no nombre completo)
                _logger.info("[COMPUTE] Buscando formaciones con query:")
                _logger.info("[COMPUTE]   - admission_register_id = %s" % line.wizard_id.new_register_id.id)
                _logger.info("[COMPUTE]   - subject.name ILIKE 'FORMACION LABORAL BASICO'")
                _logger.info("[COMPUTE]   - schedule.name ILIKE '%s%%'" % schedule_type)
                _logger.info("[COMPUTE]   Schedule original: '%s'" % line.schedule_name)
                _logger.info("[COMPUTE]   Schedule type extraído: '%s'" % schedule_type)
                
                faculty_evals = self.env['op.evaluation.to.faculties'].search([
                    ('admission_register_id', '=', line.wizard_id.new_register_id.id),
                    ('subject_id.name', 'ilike', 'FORMACION LABORAL BASICO'),
                    ('evaluation_schedule_id.name', '=ilike', schedule_type + '%')  # ✅ IGUAL QUE MERGE
                ])
                
                _logger.info("[COMPUTE] Faculty evals encontrados: %s" % len(faculty_evals))
                for fe in faculty_evals:
                    _logger.info("[COMPUTE]   - %s (schedule: %s)" % (
                        fe.subject_id.name,
                        fe.evaluation_schedule_id.name
                    ))
                
                subject_ids = faculty_evals.mapped('subject_id')
                line.available_subject_ids = [(6, 0, subject_ids.ids)]
                
                _logger.info("[COMPUTE] Subject IDs disponibles: %s" % subject_ids.ids)
                _logger.info("[COMPUTE] Total formaciones únicas: %s" % len(subject_ids))
                
                # Auto-seleccionar si no tiene valor y hay opciones disponibles
                if not line.new_subject_id and subject_ids:
                    # Intentar encontrar una formación con el mismo nombre
                    old_name = line.old_subject_id.name
                    matching = subject_ids.filtered(lambda s: s.name == old_name)
                    
                    if matching:
                        line.new_subject_id = matching[0]
                        _logger.info("[COMPUTE] ✅ Auto-seleccionada por nombre coincidente: %s" % matching[0].name)
                    elif len(subject_ids) == 1:
                        line.new_subject_id = subject_ids[0]
                        _logger.info("[COMPUTE] ✅ Auto-seleccionada única opción: %s" % subject_ids[0].name)
                    else:
                        _logger.info("[COMPUTE] ⚠️ Múltiples opciones disponibles (%s), usuario debe seleccionar" % len(subject_ids))
                        for subj in subject_ids:
                            _logger.info("[COMPUTE]     - %s" % subj.name)
                else:
                    if not subject_ids:
                        _logger.error("[COMPUTE] ❌ NO HAY FORMACIONES DISPONIBLES en el registro destino para '%s'" % line.schedule_name)
            else:
                line.available_subject_ids = [(6, 0, [])]
                _logger.warning("[COMPUTE] ❌ Sin registro destino o schedule name")
        
        _logger.info("[COMPUTE] ========================================")

    @api.model
    def create(self, vals):
        """Override create para forzar el cálculo después de crear"""
        # Crear la línea sin new_subject_id inicialmente
        line = super(FormacionLaboralMappingLine, self).create(vals)
        
        # Forzar el cálculo de available_subject_ids inmediatamente
        line._compute_available_subjects()
        
        _logger.info("[CREATE LINE] Línea creada: %s (%s) → %s (disponibles: %s)" % (
            line.old_subject_id.name,
            line.schedule_name,
            line.new_subject_id.name if line.new_subject_id else '⚠️ SIN SELECCIÓN',
            len(line.available_subject_ids)
        ))
        
        return line