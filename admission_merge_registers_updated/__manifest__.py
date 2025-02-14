
{
    'name': 'Admission Merge Registers',
    'version': '1.0',
    'summary': 'Wizard to merge admission registers',
    'author': 'Your Name',
    'website': 'https://yourwebsite.com',
    'depends': ['base', 'openeducat_admission'],
    'data': [
        'views/merge_admission_wizard_view.xml',
        'views/admission_menu.xml',
        'security/ir.model.access.csv',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
