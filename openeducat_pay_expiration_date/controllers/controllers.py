# -*- coding: utf-8 -*-
# from odoo import http


# class OpeneducatPayExpirationDate(http.Controller):
#     @http.route('/openeducat_pay_expiration_date/openeducat_pay_expiration_date/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/openeducat_pay_expiration_date/openeducat_pay_expiration_date/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('openeducat_pay_expiration_date.listing', {
#             'root': '/openeducat_pay_expiration_date/openeducat_pay_expiration_date',
#             'objects': http.request.env['openeducat_pay_expiration_date.openeducat_pay_expiration_date'].search([]),
#         })

#     @http.route('/openeducat_pay_expiration_date/openeducat_pay_expiration_date/objects/<model("openeducat_pay_expiration_date.openeducat_pay_expiration_date"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('openeducat_pay_expiration_date.object', {
#             'object': obj
#         })
