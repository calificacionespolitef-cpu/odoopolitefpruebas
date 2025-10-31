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
                'openeducat_fees_custom', 'account_edi', 'report_xlsx', 'l10n_mx_openeducat_admissions', 'product'],
    'external_dependencies': {
        'python': ['requests'],  # 🆕 Dependencia para Moodle sync
    },
    'data': [
        # 'security/op_security.xml',
        'security/ir.model.access.csv',
        'report/report_menu.xml',
        'report/report_student_payment_history.xml',
        'report/report_students_list.xml',
        'report/report_excel.xml',
        'report/report_students_debts.xml',
        'report/report_income_openeducat.xml',
        'wizard/students_multi_invoice_wizard_view.xml',
        'wizard/generate_students_list_wizard_view.xml',
        'wizard/students_debts_report_wizard_view.xml',
        'wizard/income_openeducat_report_wizard_view.xml',
        'wizard/students_generate_grno_wizard_view.xml',
        'wizard/migrate_multi_students_wizard_view.xml',
        'wizard/migrate_one_student_wizard_view.xml',
        'views/student_view.xml',
        'views/account_move_views.xml',
        'wizard/masive_change_status_report_wizard_view.xml',
        'report/report_masive_change_status.xml',
        'wizard/students_payment_voucher_report_wizard_view.xml',
        'report/report_students_payment_voucher.xml',
        'wizard/students_pay_indv_voucher_report_wizard_view.xml',
        'report/report_indv_students_payment_voucher.xml',
        'data/mail_template_data.xml',
        'wizard/students_send_mail_vouchers_wizard_view.xml',
        'wizard/student_send_mail_vouchers_wizard_view.xml',
        'wizard/students_other_payments_invoice_wizard_view.xml',
        # 'views/course_view.xml',
        'wizard/student_individual_boleta_report_wizard_view.xml',
        'report/report_indv_student_boleta_notas.xml',
        'wizard/application_late_interest_wizard_view.xml',
        # Controlador de portal estudiante
        'views/student_portal_template.xml',
        # Wizard creditos pendientes
        'wizard/credit_wizard_views.xml',
        # 🆕 Wizard sincronización Moodle
        'wizard/wizard_moodle_sync_views.xml',
    ],
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': True,
}