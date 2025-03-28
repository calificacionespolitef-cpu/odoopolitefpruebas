# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import http, _
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.exceptions import AccessError, MissingError
from collections import OrderedDict
from odoo.http import request


class StudentPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'document_count' in counters:
            values['document_count'] = 0  # Elimina el contador
        return values

    @http.route('/my/student', type='http', auth='user', website=True)
    def student_portal(self):
        user = request.env.user
        student = request.env['op.student'].search([('user_id', '=', user.id)], limit=1)
        admisiones = request.env['op.admission'].search([('student_id', '=', student.id)])
        return request.render('l10n_mx_openeducat_core.student_portal_template', {
            'student': student,
            'admissions': admisiones,
        })

    @http.route(['/my/home', '/my/home/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_home(self, **kwargs):
        # Redirige al home del portal o muestra acceso denegado
        return request.redirect('/my/student')

