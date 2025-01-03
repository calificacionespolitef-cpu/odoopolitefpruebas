{
    'name': 'Registro de Transferencias',
    'version': '1.0',
    'summary': 'Módulo para gestionar transferencias y conciliarlas.',
    'category': 'Accounting',
    'author': 'Tu Nombre',
    'website': 'https://tuwebsite.com',
    'depends': ['base'],
    'data': [
        'views/transferencias_views.xml',
        'security/ir.model.access.csv',
    ],
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}

