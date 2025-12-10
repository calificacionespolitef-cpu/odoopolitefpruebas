# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from datetime import datetime
from dateutil.relativedelta import relativedelta


class ReportStudentsList(models.AbstractModel):
    _name = 'report.l10n_mx_openeducat_core.report_studentslist'
    _description = 'Students List Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))

        model = self.env.context.get('active_model')
        
        # Obtener filtro de estatus (nuevo)
        status_filter = data.get('student_status_filter', 'all')
        
        students_list = []
        
        # Determinar qué tipo de búsqueda hacer
        tipo_seleccion = data.get('tipo_seleccion')
        
        if tipo_seleccion == 'admission':
            # OPCIÓN 1: Por múltiples Admission Registers
            admission_register_ids = data['form'].get('admission_register_ids', [])
            
            if admission_register_ids:
                # Buscar todas las admisiones seleccionadas
                admission_registers = self.env['op.admission.register'].browse(admission_register_ids)
                students_list = self._get_students_from_admission(admission_registers, status_filter)
            
        elif tipo_seleccion == 'academic_year':
            # OPCIÓN 2: Por Año académico y múltiples niveles
            learning_level_ids = data['form'].get('learning_level_ids', [])
            academic_year_id = data['form'].get('academic_year_id')
            
            if learning_level_ids:
                # Si hay niveles seleccionados, generar para cada nivel
                for level_id in learning_level_ids:
                    level_students = self._get_students_by_course(
                        level_id, 
                        academic_year_id[0] if academic_year_id else False,
                        status_filter
                    )
                    students_list.extend(level_students)
            elif academic_year_id:
                # Si no hay niveles, generar por año académico solamente
                students_list = self._get_students_by_year(
                    academic_year_id[0],
                    False,
                    status_filter
                )
            
        elif tipo_seleccion == 'learning_level':
            # OPCIÓN 3: Por múltiples niveles de enseñanza
            learning_level_ids = data['form'].get('learning_level_ids', [])
            
            if learning_level_ids:
                # Generar para cada nivel seleccionado
                for level_id in learning_level_ids:
                    level_students = self._get_students_by_course(
                        level_id,
                        False,
                        status_filter
                    )
                    students_list.extend(level_students)
        
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data': data['form'],
            'docs': students_list,
            'tipo_seleccion': tipo_seleccion,
            'status_filter': status_filter
        }
    
    def _get_students_from_admission(self, admission_register, status_filter):
        """Obtener estudiantes por admission register (método original mejorado)"""
        students_list = []
        
        # ORDENAR admission_register alfabéticamente por nombre
        admission_register = admission_register.sorted(key=lambda r: r.name)
        
        for adm in admission_register:
            lista_student = []
            
            # Separar el nombre completo de la admisión
            # Ejemplo: "3ER SEMESTRE POLITEF - A - BACHILLERATO SEMESTRAL PLAN 19 / 2025-1 MATUTINO"
            full_name = adm.name
            group_name = full_name
            level_name = ''
            year_name = ''
            
            # Intentar separar por '/' primero (separa nivel de año)
            if '/' in full_name:
                parts = full_name.split('/')
                group_and_level = parts[0].strip()
                year_name = parts[1].strip() if len(parts) > 1 else ''
                
                # Buscar el segundo guión para separar grupo de nivel
                # Grupo = TODO antes del segundo ' - '
                first_dash = group_and_level.find(' - ')
                if first_dash != -1:
                    # Buscar el segundo guión
                    second_dash = group_and_level.find(' - ', first_dash + 3)
                    if second_dash != -1:
                        # Grupo = desde inicio hasta el segundo guión
                        group_name = group_and_level[:second_dash].strip()
                        # Nivel = después del segundo guión
                        level_name = group_and_level[second_dash + 3:].strip()
                    else:
                        # Solo hay un guión
                        group_name = group_and_level[:first_dash].strip()
                        level_name = group_and_level[first_dash + 3:].strip()
                else:
                    level_name = group_and_level
            else:
                # Si no hay '/', intentar separar por ' - '
                first_dash = full_name.find(' - ')
                if first_dash != -1:
                    second_dash = full_name.find(' - ', first_dash + 3)
                    if second_dash != -1:
                        group_name = full_name[:second_dash].strip()
                        level_name = full_name[second_dash + 3:].strip()
                    else:
                        group_name = full_name[:first_dash].strip()
                        level_name = full_name[first_dash + 3:].strip()
            
            admission_data = {
                'name': full_name,
                'group_name': group_name,
                'level_name': level_name,
                'year_name': year_name,
                'students': []
            }
            
            no = 1
            for admission in adm.admission_ids.sorted(key=lambda r: r.student_id.last_name or 'ZZZ'):
                if admission.state == 'done':
                    student_obj = admission.student_id
                    
                    # IMPORTANTE: Aplicar filtro de estatus
                    # Si el filtro NO es 'all', solo incluir estudiantes que coincidan
                    if status_filter and status_filter != 'all':
                        if student_obj.state != status_filter:
                            continue
                    
                    if student_obj:
                        student_dict = {
                            'numero': no,
                            'matricula': student_obj.gr_no,
                            'nombre_estudiante': student_obj._get_name()
                        }
                        lista_student.append(student_dict)
                        no += 1
            
            admission_data['students'] = lista_student
            students_list.append(admission_data)
        
        return students_list
    
    def _get_students_by_course(self, course_id, academic_year_id, status_filter):
        """Obtener estudiantes por course_id (nivel) y opcionalmente año académico"""
        
        # Buscar admission_register según los filtros
        domain_admission = []
        
        # Si hay año académico, buscar registros de admisión de ese año
        if academic_year_id:
            domain_admission.append(('academic_years_id', '=', academic_year_id))
        
        # Filtrar por learning level
        domain_admission.append(('learning_levels_id', '=', course_id))
        
        # Buscar admission registers que cumplan los criterios y ORDENAR alfabéticamente
        admission_registers = self.env['op.admission.register'].search(domain_admission).sorted(key=lambda r: r.name)
        
        if not admission_registers:
            # Si no hay admission_registers, crear entrada manual
            course = self.env['op.learning.levels'].browse(course_id)
            year_obj = self.env['op.academic.year'].browse(academic_year_id) if academic_year_id else None
            
            full_name = f"{course.name}"
            if year_obj:
                full_name += f" / {year_obj.name}"
            
            return [{
                'name': full_name,
                'group_name': course.name,
                'level_name': course.name,
                'year_name': year_obj.name if year_obj else '',
                'students': []
            }]
        
        # Obtener estudiantes de estos admission_registers
        return self._get_students_from_admission(admission_registers, status_filter)
    
    def _get_students_by_year(self, academic_year_id, course_id, status_filter):
        """Obtener estudiantes por año académico y opcionalmente course_id"""
        
        # Buscar admission_register según los filtros
        domain_admission = [('academic_years_id', '=', academic_year_id)]
        
        # Si hay learning level, filtrar por él
        if course_id:
            domain_admission.append(('learning_levels_id', '=', course_id))
        
        # Buscar admission registers que cumplan los criterios y ORDENAR alfabéticamente
        admission_registers = self.env['op.admission.register'].search(domain_admission).sorted(key=lambda r: r.name)
        
        if not admission_registers:
            # Si no hay admission_registers, crear entrada manual
            year_obj = self.env['op.academic.year'].browse(academic_year_id)
            course_obj = self.env['op.learning.levels'].browse(course_id) if course_id else None
            
            full_name = f"{year_obj.name}"
            if course_obj:
                full_name = f"{course_obj.name} / {year_obj.name}"
            
            return [{
                'name': full_name,
                'group_name': course_obj.name if course_obj else year_obj.name,
                'level_name': course_obj.name if course_obj else '',
                'year_name': year_obj.name,
                'students': []
            }]
        
        # Obtener estudiantes de estos admission_registers
        return self._get_students_from_admission(admission_registers, status_filter)