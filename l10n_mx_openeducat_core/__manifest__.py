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
    'name': 'OpenEduCat Core Mexico',
    'version': '14.0.1.0',
    'license': 'LGPL-3',
    'category': 'Education',
    "sequence": 1,
    'summary': 'Manage Students, Faculties and Education Institute for mexico',
    'complexity': "easy",
    'author': 'Hd Corp',
    'depends': ['openeducat_core', 'openeducat_fees', 'account', 'account_payment',
                'openeducat_fees_custom', 'account_edi', 'openeducat_admission', 'report_xlsx'],
    'data': [
        # 'security/op_security.xml',
        # 'security/ir.model.access.csv',
        'report/report_menu.xml',
        # 'report/report_student_bonafide.xml',
        'report/report_student_payment_history.xml',
        'report/report_students_list.xml',
        'report/report_excel.xml',
        'report/report_students_debts.xml',
        'report/report_income_openeducat.xml',
        # 'wizard/faculty_create_employee_wizard_view.xml',
        # 'wizard/faculty_create_user_wizard_view.xml',
        # 'wizard/students_create_user_wizard_view.xml',
        'wizard/students_multi_invoice_wizard_view.xml',
        'wizard/generate_students_list_wizard_view.xml',
        'wizard/students_debts_report_wizard_view.xml',
        'wizard/income_openeducat_report_wizard_view.xml',
        'wizard/students_generate_grno_wizard_view.xml',
        # 'views/department_view.xml',
        # 'views/res_company_view.xml',
        'views/student_view.xml',
        # 'views/hr_view.xml',
        # 'views/category_view.xml',
        # 'views/course_view.xml',
        # 'views/batch_view.xml',
        # 'views/subject_view.xml',
        # 'views/faculty_view.xml',
        # 'views/website_assets.xml',
        # 'views/subject_registration_view.xml',
        # 'views/res_config_setting_view.xml',
        # 'views/student_portal_view.xml',
        # 'views/student_course_view.xml',
        # 'views/op_academic_year_view.xml',
        # 'views/op_academic_term_view.xml',
        # 'data/ir_cron_data.xml',
        # 'menu/openeducat_core_menu.xml',
        # 'menu/faculty_menu.xml',
        # 'menu/student_menu.xml',
    ],
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': True,
    # 'post_init_hook': '_openeducat_post_init',
}
