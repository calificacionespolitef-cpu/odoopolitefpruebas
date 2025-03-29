# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import http, _
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.exceptions import AccessError, MissingError
from collections import OrderedDict
from odoo.http import request


class PortalEvaluations(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'evaluations_count' in counters:
            student = request.env['op.student'].search([('user_id', '=', request.uid)])
            evaluations_count = request.env['op.evaluation'].search_count([
                ('student_id', 'in', student._ids),
            ]) if request.env['op.evaluation'].check_access_rights('read', raise_exception=False) else 0
            values['evaluations_count'] = evaluations_count
        return values

    # ------------------------------------------------------------
    # My Evaluations
    # ------------------------------------------------------------

    def _evaluation_get_page_view_values(self, evaluation, access_token, **kwargs):
        values = {
            'page_name': 'evaluation',
            'invoice': evaluation,
        }
        return self._get_page_view_values(evaluation, access_token, values, 'my_evaluation_history', False, **kwargs)

    @http.route(['/my/evaluations', '/my/evaluations/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_evaluations(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        values = self._prepare_portal_layout_values()
        OpeneducatEvaluation = request.env['op.evaluation']

        student = request.env['op.student'].search([('user_id', '=', request.env.user.id)])

        domain = [('student_id', 'in', student._ids)]

        # searchbar_sortings = {
        #     'date': {'label': _('Date'), 'order': 'invoice_date desc'},
        #     'duedate': {'label': _('Due Date'), 'order': 'invoice_date_due desc'},
        #     'name': {'label': _('Reference'), 'order': 'name desc'},
        #     'state': {'label': _('Status'), 'order': 'state'},
        # }
        # default sort by order
        # if not sortby:
        #     sortby = 'date'
        # order = searchbar_sortings[sortby]['order']

        # searchbar_filters = {
        #     'all': {'label': _('All'), 'domain': [('move_type', 'in', ['in_invoice', 'out_invoice'])]},
        #     'invoices': {'label': _('Invoices'), 'domain': [('move_type', '=', 'out_invoice')]},
        #     'bills': {'label': _('Bills'), 'domain': [('move_type', '=', 'in_invoice')]},
        # }
        # default filter by value
        # if not filterby:
        #     filterby = 'all'
        # domain += searchbar_filters[filterby]['domain']

        # if date_begin and date_end:
        #     domain += [('create_date', '>', date_begin), ('create_date', '<=', date_end)]

        # count for pager
        evaluation_count = OpeneducatEvaluation.search_count(domain)
        # pager
        pager = portal_pager(
            url="/my/evaluations",
            url_args={},
            total=evaluation_count,
            page=page,
            step=self._items_per_page
        )
        # content according to pager and archive selected
        evaluations = OpeneducatEvaluation.search(domain, limit=self._items_per_page, offset=pager['offset'])
        request.session['my_evaluations_history'] = evaluations.ids[:100]

        values.update({
            'evaluations': evaluations,
            'page_name': 'evaluation',
            'pager': pager,
            'default_url': '/my/evaluations',
            # 'searchbar_sortings': '',
            # 'sortby': '',
            # 'searchbar_filters': OrderedDict(sorted(searchbar_filters.items())),
            # 'filterby':filterby,
        })
        return request.render("l10n_mx_openeducat_evaluation.portal_my_evaluations", values)

    @http.route(['/my/evaluations/<int:evaluation_id>'], type='http', auth="public", website=True)
    def portal_my_evaluation_detail(self, evaluation_id, access_token=None, report_type=None, download=False, **kw):
        try:
            evaluation_sudo = self._document_check_access('op.evaluation', evaluation_id, access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=evaluation_sudo, report_type=report_type, report_ref='l10n_mx_openeducat_evaluation.report_boletacalif', download=download)

        values = self._evaluation_get_page_view_values(evaluation_sudo, access_token, **kw)
        # acquirers = values.get('acquirers')
        # if acquirers:
        #     country_id = values.get('partner_id') and values.get('partner_id')[0].country_id.id
        #     values['acq_extra_fees'] = acquirers.get_acquirer_extra_fees(invoice_sudo.amount_residual, invoice_sudo.currency_id, country_id)

        return request.render("l10n_mx_openeducat_evaluation.portal_evaluation_page", values)

    # ------------------------------------------------------------
    # My Home
    # ------------------------------------------------------------

    def details_form_validate(self, data):
        error, error_message = super(PortalEvaluations, self).details_form_validate(data)
        # prevent VAT/name change if invoices exist
        partner = request.env['res.users'].browse(request.uid).partner_id
        # if not partner.can_edit_vat():
        #     if 'vat' in data and (data['vat'] or False) != (partner.vat or False):
        #         error['vat'] = 'error'
        #         error_message.append(_('Changing VAT number is not allowed once invoices have been issued for your account. Please contact us directly for this operation.'))
        #     if 'name' in data and (data['name'] or False) != (partner.name or False):
        #         error['name'] = 'error'
        #         error_message.append(_('Changing your name is not allowed once invoices have been issued for your account. Please contact us directly for this operation.'))
        #     if 'company_name' in data and (data['company_name'] or False) != (partner.company_name or False):
        #         error['company_name'] = 'error'
        #         error_message.append(_('Changing your company name is not allowed once invoices have been issued for your account. Please contact us directly for this operation.'))
        return error, error_message
