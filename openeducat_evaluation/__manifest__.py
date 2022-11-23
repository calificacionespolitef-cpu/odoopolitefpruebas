# -*- coding: utf-8 -*-
{
    'name': "openeducat_evaluation",
    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,
    'author': "My Company",
    'website': "http://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['base', 'openeducat_core','openeducat_admission'],
    'data': [
        'security/ir.model.access.csv',
        'views/student_inherit_forms_view.xml',
        'views/evaluation_form_views.xml',
    ],

    'demo': [

    ],
}
