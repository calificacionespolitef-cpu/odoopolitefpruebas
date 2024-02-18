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

from odoo import models, fields, api, _


class WizardChangeCloseAdmissionsDates(models.Model):
    _name = 'wizard.change.close.admissions.dates'
    _description = "Change Ending Dates in Admissions"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic Year')
    ending_date_to_change = fields.Date(string='Ending Date to Change', required=True)

    def do_change_admissions_dates(self):
        if self.academic_year_id:
            # Look for admissions, no draft state, in academic year specific to change its ending_date
            admissions = self.env['op.admission.register'].search([('academic_years_id', '=', self.academic_year_id.id),
                                                                   ('state', 'not in', ['draft', 'cancel'])])
            for adm in admissions:
                adm.write({'end_date': self.ending_date_to_change})
        else:
            admissions = self.env['op.admission.register'].search([('academic_years_id', '=', False), ('state', 'not in', ['draft', 'cancel'])])
            for adm in admissions:
                adm.write({'end_date': self.ending_date_to_change})


        return True


