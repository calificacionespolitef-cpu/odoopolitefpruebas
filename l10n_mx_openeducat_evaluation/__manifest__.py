# -*- coding: utf-8 -*-
{
    'name': "Mexico Personalization Openeducat Evaluation",
    'summary': """
        Personalization for Openeducat Evaluation Module to Mexico""",

    'description': """
        Long description of module's purpose
    """,
    'author': "Hd Corp",
    'website': "http://www.yourcompany.com",
    'category': 'Openeducat',
    'version': '0.1',
    'depends': ['openeducat_evaluation', 'l10n_mx_openeducat_core', 'l10n_mx_openeducat_admissions'],
    'data': [
        'security/ir.model.access.csv',
        'views/student_inherit_forms_view.xml',
        'views/evaluation_form_views.xml',
        'views/assets_inline.xml',  
        'wizard/generate_evaluation_schedule_wizard_view.xml',
        'wizard/capture_masive_evaluation_wizard_view.xml',
        'wizard/boleta_calificaciones_report_wizard_view.xml',
        'wizard/boleta_est_calificaciones_report_wizard_view.xml',
        'report/report_excel.xml',
        'report/report_menu.xml',
        'report/report_boleta_calificaciones.xml',
        'report/report_grupo_student_boleta_notas.xml',
        'wizard/template_evaluation_openeducat_report_wizard_view.xml',
        'views/evaluations_portal_templates.xml',
    ],

    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
