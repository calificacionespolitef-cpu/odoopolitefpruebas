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

import json
import time
from ast import literal_eval
from datetime import date, timedelta
from itertools import groupby
from operator import attrgetter, itemgetter
from collections import defaultdict

from odoo import SUPERUSER_ID, _, api, fields, models
import base64
import binascii
import codecs
import collections
import difflib
import unicodedata

import chardet
import datetime
import io
import itertools
import logging
import psycopg2
import operator
import os
import re
import requests

from PIL import Image

from odoo import api, fields, models, _
from odoo.tests import Form
from odoo.tools.translate import _
from odoo.tools.mimetypes import guess_mimetype
from odoo.tools import config, DEFAULT_SERVER_DATE_FORMAT, DEFAULT_SERVER_DATETIME_FORMAT, pycompat

BOM_MAP = {
    'utf-16le': codecs.BOM_UTF16_LE,
    'utf-16be': codecs.BOM_UTF16_BE,
    'utf-32le': codecs.BOM_UTF32_LE,
    'utf-32be': codecs.BOM_UTF32_BE,
}

try:
    import xlrd
    try:
        from xlrd import xlsx
    except ImportError:
        xlsx = None
except ImportError:
    xlrd = xlsx = None

try:
    from . import odf_ods_reader
except ImportError:
    odf_ods_reader = None

FILE_TYPE_DICT = {
    'text/csv': ('csv', True, None),
    'application/vnd.ms-excel': ('xls', xlrd, 'xlrd'),
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ('xlsx', xlsx, 'xlrd >= 1.0.0'),
    'application/vnd.oasis.opendocument.spreadsheet': ('ods', odf_ods_reader, 'odfpy')
}
EXTENSIONS = {
    '.' + ext: handler
    for mime, (ext, handler, req) in FILE_TYPE_DICT.items()
}
_logger = logging.getLogger(__name__)


class WizardCaptureMasiveEvaluation(models.Model):
    _name = 'wizard.capture.masive.evaluation'
    _description = "Capture Evaluation by Admission"

    academic_year_id = fields.Many2one('op.academic.year', string='Academic year')
    learning_level_id = fields.Many2one('op.learning.levels', string='Learning level')
    evaluation_schedule_id = fields.Many2one('op.evaluation.schedule', string='Evaluation name')
    auxiliar_capture_evaluation_ids = fields.One2many('auxiliar.capture.evaluation', 'capture_masive_evaluation_id',
                                                      string='Admissions data')

    # file = fields.Binary(string='File')

    @api.onchange('academic_year_id', 'learning_level_id', 'evaluation_schedule_id')
    def _onchange_academic_year_learning_eval(self):
        valores = []
        if self.academic_year_id and self.learning_level_id and self.evaluation_schedule_id:
            # Buscar las admisiones que se corresponden
            admissions = self.env['op.admission.register'].search([
                ('academic_years_id', '=', self.academic_year_id.id),
                ('learning_levels_id', '=', self.learning_level_id.id),
                ('course_id', '=', self.evaluation_schedule_id.course_id.id)])
            faculty = ''
            user_admin = False
            emp_id = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)])
            if len(emp_id) > 0:
                faculty = self.env['op.faculty'].search([('emp_id', '=', emp_id.id)])
            else:
                if self.env.user.has_group('openeducat_core.group_op_back_office_admin'):
                    user_admin = True
            for adm in admissions:
                if faculty != '':
                    faculties_subjects = self.env['op.registry.faculties.subjects'].search([
                        ('op_admission_register_id', '=', adm.id)])
                    for fac_sub in faculties_subjects:
                        for line in fac_sub.faculties_subject_assignment_ids:
                            if line.faculty_id.id == faculty.id:
                                valores.append((0, 0, {'admission_id': adm.id,
                                                       'file': False}))
                elif user_admin:
                    valores.append((0, 0, {'admission_id': adm.id,
                                           'file': False}))

        self.auxiliar_capture_evaluation_ids = valores

    def capture_masive_evaluation(self):
        for dat in self.auxiliar_capture_evaluation_ids:
            file_data = base64.b64decode(dat.file)
            workbook = xlrd.open_workbook(file_contents=file_data)
            list_of_sheetindex = workbook.sheet_names()
            rows = []
            for item in list_of_sheetindex:
                sheet = workbook.sheet_by_name(item)
                # for rowx, row in enumerate(map(sheet.row, range(sheet.nrows)), 1):
                for row in range(3, sheet.nrows):
                    values = []
                    for colx in range(0, 2):
                        if colx == 0:
                            values.append(str(sheet.cell_value(row, colx)))
                        if colx == 1:
                            values.append(str(sheet.cell_value(row, colx)))
                    rows.append(values)

            # Read the rows array to add in model

            for r in rows:
                student_name = r[0]
                student_eval = r[1]
            #     if r[0] != '':
            #         if admission == '':
            #             admission = self.env['op.admission.register'].search([('name', '=', r[0])])
            #         else:
            #             # Agregar un modelo y continuar
            #             self.env['op.registry.faculties.subjects'].create({'op_admission_register_id': admission.id,
            #                                                                'faculties_subject_assignment_ids': line_ids})
            #             line_ids = []
            #             admission = self.env['op.admission.register'].search([('name', '=', r[0])])
            #             subject = self.env['op.subject'].search([('name', '=', r[1]),
            #                                                      ('id', 'in', admission.course_id.subject_ids.ids)])
            #             faculty = self.env['op.faculty'].search([('name', '=', r[2])])
            #             line_ids.append([0, 0, {
            #                 'subject_id': subject.id,
            #                 'faculty_id': faculty.id,
            #             }])
            #             admission_name_change = r[0]
            #
            #     if admission_name_change == '' and admission_name != '':
            #         admission_name_change = r[0]
            #         subject = self.env['op.subject'].search([('name', '=', r[1]),
            #                                                  ('id', 'in', admission.course_id.subject_ids.ids)])
            #         faculty = self.env['op.faculty'].search([('name', '=', r[2])])
            #         line_ids.append([0, 0, {
            #             'subject_id': subject.id,
            #             'faculty_id': faculty.id,
            #         }])
            #     elif admission_name != admission_name_change and admission_name == '':
            #         subject = self.env['op.subject'].search([('name', '=', r[1]),
            #                                                  ('id', 'in', admission.course_id.subject_ids.ids)])
            #         faculty = self.env['op.faculty'].search([('name', '=', r[2])])
            #         line_ids.append([0, 0, {
            #             'subject_id': subject.id,
            #             'faculty_id': faculty.id,
            #         }])
            #     elif admission_name != admission_name_change and admission_name != '':
            #         # Agregar un modelo y continuar
            #         self.env['op.registry.faculties.subjects'].create({'op_admission_register_id': admission.id,
            #                                                            'faculties_subject_assignment_ids': line_ids})
            #         line_ids = []
            #         subject = self.env['op.subject'].search([('name', '=', r[1]),
            #                                                  ('id', 'in', admission.course_id.subject_ids.ids)])
            #         faculty = self.env['op.faculty'].search([('name', '=', r[2])])
            #         line_ids.append([0, 0, {
            #             'subject_id': subject.id,
            #             'faculty_id': faculty.id,
            #         }])
            #         admission_name_change = r[0]
            #
            #     if contador == len(rows):
            #         # Agregar un modelo y continuar
            #         self.env['op.registry.faculties.subjects'].create({'op_admission_register_id': admission.id,
            #                                                            'faculties_subject_assignment_ids': line_ids})

        return True


class AuxiliarCaptureEvaluation(models.Model):
    _name = 'auxiliar.capture.evaluation'

    admission_id = fields.Many2one('op.admission.register', string='Admission', required=True)
    file = fields.Binary(string='File')
    capture_masive_evaluation_id = fields.Many2one('wizard.capture.masive.evaluation')
