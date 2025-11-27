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

{
    'name': 'OpenEduCat Admissions Mexico',
    'version': '14.0.1.0',
    'license': 'LGPL-3',
    'category': 'Education',
    "sequence": 1,
    'summary': 'Manage Admissions, Applications and Courses personalization for Mexico',
    'complexity': "easy",
    'author': 'Hd Corp',
    'depends': ['openeducat_admission'],
    'data': [
        'views/course_view.xml',
        'views/admission_register_view.xml',
        'views/op_menu.xml',
        'wizard/generate_multi_admissions_wizard_view.xml',
        'wizard/adding_faculties_asignaturas_wizard_view.xml',
        'wizard/change_close_admissions_dates_wizard_view.xml',
        'wizard/masive_change_discount_type_wizard_view.xml',
        'wizard/merge_admission_wizard_view.xml',
        'security/op_security.xml',
        'security/ir.model.access.csv',
        'report/report_menu.xml',
        'report/report_student_inscription_card.xml',
        'views/formacion_laboral_mapping_wizard_view.xml',

    ],
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': True,
}
