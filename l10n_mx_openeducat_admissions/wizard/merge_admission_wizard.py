
from odoo import models, fields, api

class MergeAdmissionWizard(models.TransientModel):
    _name = 'merge.admission.wizard'
    _description = 'Wizard to Merge Admission Registers'

    register_id = fields.Many2one(
        'op.admission.register', 
        string='Registro de Admisión', 
        required=True
    )
    done_count = fields.Integer(
        string='Total en Estado Done', 
        compute='_compute_done_count'
    )
    merge_with = fields.Many2one(
        'op.admission.register', 
        string='Fusionar con', 
        required=True
    )
    admission_ids = fields.Many2many(
        'op.admission', 
        string='Admisiones a Fusionar', 
        domain="[('state', '=', 'done'), ('register_id', '=', register_id)]"
    )

    @api.depends('register_id')
    def _compute_done_count(self):
        for record in self:
            if record.register_id:
                record.done_count = self.env['op.admission'].search_count([
                    ('register_id', '=', record.register_id.id),
                    ('state', '=', 'done')
                ])
            else:
                record.done_count = 0

    def action_merge_registers(self):
        self.ensure_one()
        if not self.admission_ids:
            raise ValueError("No hay registros seleccionados para fusionar.")
        for admission in self.admission_ids:
            admission.write({'state': 'draft'})
            admission.write({'register_id': self.merge_with.id})
            admission.write({'state': 'admission'})
            admission.student_id.delete_fees()
            admission.enroll_student()

        return {'type': 'ir.actions.act_window_close'}
