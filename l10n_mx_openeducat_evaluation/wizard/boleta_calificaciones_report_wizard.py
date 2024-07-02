# -*- coding: utf-8 -*-
###############################################################################
#
#    OpenEduCat Inc
#    Copyright (C) 2009-TODAY OpenEduCat Inc(<http://www.openeducat.org>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.
#
#    You should have received a copy of the GNU Lesser General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
###############################################################################

from odoo import models, fields, api, _


class WizardBoletaCalificacionesReport(models.TransientModel):
    _name = 'wizard.boleta.calificaciones.report'
    _description = "Boleta de Calificaciones"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year', required=True)
    admission_register_id = fields.Many2one('op.admission.register', string='Admision')
    # admission_register_id = fields.Many2one('op.admission.register', string='Admision', required=True)
    # # evaluation_config_id = fields.Many2one('openeducat.evaluation.configuration', string='Evaluacion', required=True)
    # evaluation_config_id = fields.Selection([('PARCIAL 1', 'PARCIAL 1'), ('PARCIAL 2', 'PARCIAL 2'),
    #                                          ('PARCIAL 3', 'PARCIAL 3'), ('FINAL', 'FINAL')], string='Evaluacion',
    #                                         required=True)
    evaluation_configura_id = fields.Selection([('PARCIAL 1', 'PARCIAL 1'), ('PARCIAL 2', 'PARCIAL 2'),
                                             ('PARCIAL 3', 'PARCIAL 3'), ('FINAL', 'FINAL')], string='Evaluacion',
                                            required=True)

    def generate_pdf(self):
        data = {'academic_year_id': self.academic_year_id.id,
                'admission_register_id': self.admission_register_id.id,
                'evaluation_config_id': self.evaluation_configura_id}

        return self.env.ref('l10n_mx_openeducat_evaluation.action_report_boleta_calificaciones').with_context(
            landscape=True).report_action(self, data=data)

