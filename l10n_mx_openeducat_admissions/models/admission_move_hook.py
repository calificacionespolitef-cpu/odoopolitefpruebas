# -*- coding: utf-8 -*-
from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class OpAdmissionInherit(models.Model):
    _inherit = 'op.admission'

    # ========================================================================
    # NOTA IMPORTANTE
    # ========================================================================
    # El método write() se REMOVIÓ de este archivo porque causaba conflicto
    # con el método write() en l10n_mx_openeducat_core/models/admission.py
    #
    # Este archivo ahora SOLO contiene los métodos helper para el wizard de
    # fusión de registros (merge):
    # - _detect_formacion_laboral_hook()
    # - _open_mapping_wizard_hook()
    # ========================================================================

    def _detect_formacion_laboral_hook(self, admission, old_register_id):
        """
        Detecta si el alumno tiene calificaciones en formaciones laborales.
        Usado por el wizard de fusión de registros.
        """
        _logger.info("[DETECT FORMACION] Buscando formaciones laborales en registro %s" % old_register_id)
        
        student_id = admission.student_id.id
        
        student_grades = self.env['op.student.grades'].search([
            ('student_id', '=', student_id),
            ('evaluation_to_faculties_id.admission_register_id', '=', old_register_id),
            ('evaluation_to_faculties_id.subject_id.name', 'ilike', 'FORMACION LABORAL BASICO')
        ])
        
        _logger.info("[DETECT FORMACION] Calificaciones encontradas: %s" % len(student_grades))
        
        if student_grades:
            # Agrupar por subject_id y schedule para evitar duplicados
            formacion_dict = {}
            for grade in student_grades:
                subject = grade.evaluation_to_faculties_id.subject_id
                schedule = grade.evaluation_to_faculties_id.evaluation_schedule_id
                
                key = (subject.id, schedule.id)
                if key not in formacion_dict:
                    formacion_dict[key] = {
                        'subject': subject,
                        'schedule': schedule
                    }
                    _logger.info("[DETECT FORMACION] - %s (%s)" % (subject.name, schedule.name))
            
            _logger.info("[DETECT FORMACION] ✅ Total formaciones únicas: %s" % len(formacion_dict))
            return list(formacion_dict.values())
        
        _logger.info("[DETECT FORMACION] No se encontraron formaciones laborales")
        return []

    def _open_mapping_wizard_hook(self, admission, old_register_id, new_register_id, formacion_subjects):
        """
        Abre el wizard de mapeo de formaciones laborales.
        Usado por el wizard de fusión de registros.
        """
        _logger.info("[WIZARD HOOK] ======================================")
        _logger.info("[WIZARD HOOK] Creando wizard de mapeo...")
        _logger.info("[WIZARD HOOK] Admisión: %s" % admission.application_number)
        _logger.info("[WIZARD HOOK] Registro origen: %s" % old_register_id)
        _logger.info("[WIZARD HOOK] Registro destino: %s" % new_register_id)
        _logger.info("[WIZARD HOOK] Formaciones detectadas: %s" % len(formacion_subjects))
        
        # Crear el wizard
        mapping_wizard = self.env['formacion.laboral.mapping.wizard'].create({
            'admission_id': admission.id,
            'old_register_id': old_register_id,
            'new_register_id': new_register_id,
            'is_from_merge': False,
            'merge_wizard_id': False
        })
        
        _logger.info("[WIZARD HOOK] Wizard creado ID: %s" % mapping_wizard.id)
        
        # Crear las líneas de mapeo
        line_count = 0
        for item in formacion_subjects:
            subject = item['subject']
            schedule = item['schedule']
            
            # Crear la línea (el wizard calculará available_subject_ids automáticamente)
            line = self.env['formacion.laboral.mapping.line'].create({
                'wizard_id': mapping_wizard.id,
                'old_subject_id': subject.id,
                'schedule_name': schedule.name
            })
            
            line_count += 1
            _logger.info("[WIZARD HOOK] Línea creada %s: %s (%s) → %s" % (
                line_count,
                subject.name,
                schedule.name,
                line.new_subject_id.name if line.new_subject_id else "Sin auto-selección"
            ))
        
        _logger.info("[WIZARD HOOK] Total líneas creadas: %s" % line_count)
        _logger.info("[WIZARD HOOK] ======================================")
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Mapear Formaciones Laborales',
            'res_model': 'formacion.laboral.mapping.wizard',
            'res_id': mapping_wizard.id,
            'view_mode': 'form',
            'target': 'new'
        }