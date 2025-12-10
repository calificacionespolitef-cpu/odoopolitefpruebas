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


class WizardOpStudentsList(models.TransientModel):
    _name = 'wizard.op.students.list'
    _description = "Generate Students List"

    # Tipo de selección principal
    tipo_seleccion = fields.Selection([
        ('admission', 'Admission'), 
        ('academic_year', 'Academic Year'), 
        ('learning_level', 'Learning Level')
    ], string='Tipo Selección', required=True, default='academic_year')
    
    # Campos que se usan según el tipo de selección
    admission_register_ids = fields.Many2many(
        'op.admission.register',
        string='Admisiones',
        help='Selecciona una o varias admisiones'
    )
    academic_year_id = fields.Many2one(
        'op.academic.year', 
        string='Año Académico'
    )
    learning_level_ids = fields.Many2many(
        'op.learning.levels', 
        string='Niveles de Enseñanza',
        help='Selecciona uno o varios niveles de enseñanza'
    )
    
    # Filtro de estatus de estudiante
    student_status_filter = fields.Selection([
        ('all', 'Todos los Alumnos'),
        ('Al corriente', 'Alumnos Activos (Al corriente)'),
        ('Baja temporal', 'Alumnos Baja Temporal'),
        ('Baja definitiva', 'Alumnos Baja Definitiva'),
        ('Egresado', 'Alumnos Egresados')
    ], string='Filtrar por Estatus', required=True, default='all')

    @api.onchange('tipo_seleccion')
    def _onchange_tipo_seleccion(self):
        """Limpiar todos los campos cuando cambia el tipo de selección"""
        self.admission_register_ids = [(5, 0, 0)]  # Limpiar Many2many
        self.academic_year_id = False
        self.learning_level_ids = [(5, 0, 0)]  # Limpiar Many2many

    def generate_pdf(self):
        """Generar reporte PDF - Método compatible con código original"""
        
        # Preparar datos igual que el código original
        data = {
            'form': False,
            'tipo_seleccion': self.tipo_seleccion,
            'student_status_filter': self.student_status_filter
        }
        
        # Pasar datos según el tipo de selección
        if self.tipo_seleccion == 'admission':
            # Pasar admisiones seleccionadas
            data['form'] = self.read(['admission_register_ids'])[0]
        elif self.tipo_seleccion == 'academic_year':
            # Pasar año académico y niveles seleccionados
            data['form'] = self.read(['academic_year_id', 'learning_level_ids'])[0]
        elif self.tipo_seleccion == 'learning_level':
            # Pasar niveles seleccionados
            data['form'] = self.read(['learning_level_ids'])[0]
        
        # Llamar al reporte igual que el original
        return self.env.ref(
            'l10n_mx_openeducat_core.action_report_students_list'
        ).with_context(landscape=True).report_action(self, data=data)

    def generate_excel(self):
        """Generar reporte Excel"""
        data = {
            'admission_register_ids': self.admission_register_ids.ids,  # Lista de IDs
            'academic_year_id': self.academic_year_id.id,
            'learning_level_ids': self.learning_level_ids.ids,  # Lista de IDs
            'tipo_seleccion': self.tipo_seleccion,
            'student_status_filter': self.student_status_filter
        }
        return self.env.ref(
            'l10n_mx_openeducat_core.report_students_list_xls'
        ).report_action(self, data=data)