# -*- coding: utf-8 -*-
##############################################################################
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
##############################################################################

from datetime import datetime
import unicodedata  # Importante para limpiar acentos

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError


class OpAdmission(models.Model):
    _inherit = 'op.admission'

    register_id = fields.Many2one('op.admission.register', 'Admission Register', required=True)
    birth_state_id = fields.Many2one('res.country.state', string='Estado de nacimiento')
    birth_country_id = fields.Many2one('res.country', string='País de Nacimiento', default=lambda birth_country_id: 156)
    # birth_city_id = fields.Many2one('res.state.city', string='Ciudad de Nacimiento')
    curp = fields.Char('CURP', required=True)
    discount_type = fields.Selection([('Permanente', 'Permanente'), ('Temporal', 'Temporal')])
    group_sie = fields.Selection([('A', 'A'), ('B', 'B'),
                                   ('C', 'C'), ('D', 'D'),
                                   ('E', 'E'), ('F', 'F'),
                                   ('G', 'G'), ('H', 'H'),
                                   ('I', 'I'), ('J', 'J')], string='Grupo SIE')
    birth_paper = fields.Boolean(string='Acta de nacimiento')
    curp_paper = fields.Boolean(string='Documento Curp')
    certified_high_paper = fields.Boolean(string='Certificado Secundaria')
    certified_prepa_paper = fields.Boolean(string='Certificado Preparatoria')
    letter_valida_certified = fields.Boolean(string='Carta Validacion Certif.')

    @api.constrains('register_id', 'name')
    def _check_unique_register_per_name(self):
        """
        Validación: Un estudiante NO puede inscribirse dos veces en el MISMO registro de admisión.
        PERO SÍ puede inscribirse en registros de admisión DIFERENTES (otros grupos/diplomados).
        """
        for record in self:
            if record.register_id and record.name:
                # Buscar si ya existe otra admisión con el mismo estudiante en el mismo registro
                domain = [
                    ('register_id', '=', record.register_id.id),
                    ('name', '=', record.name),
                    ('id', '!=', record.id),  # Excluir el registro actual
                ]
                existing = self.search(domain, limit=1)
                if existing:
                    raise ValidationError(
                        _('El estudiante "%s" ya está inscrito en este registro de admisión (%s). '
                          'No puede inscribirse dos veces en el mismo grupo.') 
                        % (record.name, record.register_id.name)
                    )

    @api.onchange('register_id', 'name', 'student_id')
    def _onchange_check_other_admissions(self):
        """
        Advertencia informativa: Muestra un mensaje si el estudiante ya tiene otras admisiones
        en OTROS registros de admisión. Permite continuar pero informa al usuario.
        """
        if self.name and self.register_id:
            # Buscar otras admisiones del mismo estudiante en OTROS registros
            domain = [
                ('name', '=', self.name),
                ('register_id', '!=', self.register_id.id),
                ('state', 'not in', ['cancel', 'reject']),  # Excluir canceladas/rechazadas
            ]
            
            # Si es un registro existente, excluirlo
            if self._origin.id:
                domain.append(('id', '!=', self._origin.id))
            
            other_admissions = self.env['op.admission'].search(domain)
            
            if other_admissions:
                # Construir lista de registros donde ya está inscrito
                registros_lista = []
                for adm in other_admissions:
                    registro_nombre = adm.register_id.name if adm.register_id else 'Sin registro'
                    estado = dict(adm._fields['state'].selection).get(adm.state, adm.state)
                    registros_lista.append(f"• {registro_nombre} (Estado: {estado})")
                
                registros_texto = '\n'.join(registros_lista)
                
                return {
                    'warning': {
                        'title': _('⚠️ Estudiante con inscripciones existentes'),
                        'message': _(
                            'El estudiante "%s" ya cuenta con inscripción(es) en otro(s) registro(s) de admisión:\n\n'
                            '%s\n\n'
                            'Si desea continuar con esta nueva inscripción, haga clic fuera del mensaje. '
                            'Si desea cancelar, haga clic en "Descartar".'
                        ) % (self.name, registros_texto)
                    }
                }

    @api.onchange('course_id')
    def onchange_course(self):
        self.batch_id = False
        term_id = False
        if self.register_id and self.register_id.fees_term_id:
            term_id = self.register_id.fees_term_id.id
        self.fees_term_id = term_id
        batch = self.env['op.batch'].search([('course_id', '=', self.course_id.id)], order='id DESC', limit=1)
        if len(batch) > 0:
            self.batch_id = batch.id

    @api.onchange('birth_state_id', 'birth_country_id')
    def _onchange_birth_state_id(self):
        # Se agrega birth_country_id para recalcular si cambian el pais
        # NOTA: Se relaja la condicion birth_state_id para permitir extranjeros sin estado
        if self.birth_country_id and self.name and self.last_name and self.birth_date:
            for record in self:
                nombres = ''
                datos = {'nombres': '',
                         'paterno': False,
                         'materno': False,
                         'fecha': False,
                         'genero': False,
                         'estado': False
                         }
                
                # Logica para construir nombres
                if record.student_id:
                    if record.student_id.middle_name:
                        nombres += record.student_id.first_name + ' ' + record.student_id.middle_name
                    else:
                        nombres += record.student_id.first_name
                    materno = ''
                    if len(record.student_id.last_name.split(' ')) > 1:
                        materno = record.student_id.last_name.split(' ')[1]
                    
                    paterno_val = record.student_id.last_name.split(' ')[0]
                    
                elif not record.student_id:
                    if record.middle_name:
                        nombres += record.first_name + ' ' + record.middle_name
                    else:
                        nombres += record.first_name
                    materno = ''
                    if len(record.last_name.split(' ')) > 1:
                        materno = record.last_name.split(' ')[1]
                    
                    paterno_val = record.last_name.split(' ')[0]

                # --- CORRECCION LOGICA ESTADO ---
                estado_nombre = ''
                # Si es Mexico (Code MX o ID 156 por default), intenta sacar el nombre del estado
                if record.birth_country_id.code == 'MX' or record.birth_country_id.id == 156:
                    if record.birth_state_id:
                        estado_nombre = record.birth_state_id.name
                    else:
                        # Si es MX pero no hay estado, no calculamos para evitar error
                        continue 
                else:
                    # Si es extranjero, forzamos la cadena para que el diccionario la detecte como NE
                    estado_nombre = 'NACIDO EXTRANJERO'

                datos = {
                    'nombres': nombres,
                    'paterno': paterno_val,
                    'materno': materno,
                    'fecha': fields.Date().to_string(record.birth_date),
                    'genero': record.gender,
                    'estado': estado_nombre
                }

                curp = ''
                if datos['nombres'] != '' and datos['paterno'] and datos['fecha'] and datos['genero'] and datos['estado']:
                    try:
                        curp = CalculeCURP(**datos).data
                    except Exception:
                        curp = ''

                record.curp = curp

    def _get_name(self):
        return str(self.last_name) + " " + str(self.first_name)

    @api.onchange('first_name', 'last_name')
    def _onchange_name(self):
        self.name = str(self.last_name) + " " + str(self.first_name)

    @api.model_create_single
    def create(self, vals_list):
        if not self.env.user.has_group('l10n_mx_openeducat_admissions.group_op_admission_create'):
            raise AccessError(
                _('Usted no se encuentra habilitado para crear inscripciones de estudiantes en un grupo.'))
        else:
            return super(OpAdmission, self).create(vals_list)

    def write(self, vals):
        if 'state' in vals:
            if vals['state'] in ['draft', 'submit', 'confirm']:
                if not self.env.user.has_group('l10n_mx_openeducat_admissions.group_op_admission_confirm'):
                    raise AccessError(
                        _('Usted no se encuentra habilitado para confirmar inscripciones de estudiantes.'))
                else:
                    return super(OpAdmission, self).write(vals)
            elif vals['state'] in ['admission', 'reject', 'pending', 'cancel', 'done']:
                if not self.env.user.has_group('l10n_mx_openeducat_admissions.group_op_admission_inscribe'):
                    raise AccessError(
                        _('Usted no se encuentra habilitado para Inscribir estudiantes en los grupos.'))
                else:
                    return super(OpAdmission, self).write(vals)
        else:
            return super(OpAdmission, self).write(vals)

    @api.onchange('letter_valida_certified')
    def _onchange_letter_valida_certified(self):
        if self.student_id:
            self.student_id.write({'letter_valida_certified': self.letter_valida_certified})

    @api.onchange('birth_paper')
    def _onchange_birth_paper(self):
        if self.student_id:
            self.student_id.write({'birth_paper': self.birth_paper})

    @api.onchange('curp_paper')
    def _onchange_curp_paper(self):
        if self.student_id:
            self.student_id.write({'curp_paper': self.curp_paper})

    @api.onchange('certified_high_paper')
    def _onchange_certified_high_paper(self):
        if self.student_id:
            self.student_id.write({'certified_high_paper': self.certified_high_paper})

    @api.onchange('certified_prepa_paper')
    def _onchange_certified_prepa_paper(self):
        if self.student_id:
            self.student_id.write({'certified_prepa_paper': self.certified_prepa_paper})
    
    def confirm_cancel(self):
        """
        SOBRESCRITO: Cancela solo las facturas NO pagadas al cancelar la admisión
        
        - Cancela y elimina facturas NO pagadas del estudiante
        - Preserva facturas pagadas
        - Esto permite recrear solo las facturas pendientes al re-inscribir
        """
        import logging
        _logger = logging.getLogger(__name__)
        
        for record in self:
            # Verificar que exista estudiante y tenga fees
            if record.student_id and record.student_id.fees_detail_ids:
                # Separar facturas pagadas y no pagadas
                facturas_no_pagadas = record.student_id.fees_detail_ids.filtered(
                    lambda f: f.invoice_id and f.invoice_id.payment_state in ['not_paid', 'partial']
                )
                facturas_pagadas = record.student_id.fees_detail_ids.filtered(
                    lambda f: f.invoice_id and f.invoice_id.payment_state == 'paid'
                )
                
                _logger.info("[CANCELAR ADMISION] ID: %s | Student: %s | NO pagadas: %s | PAGADAS: %s", 
                            record.id, record.student_id.name, 
                            len(facturas_no_pagadas), len(facturas_pagadas))
                
                # Cancelar y eliminar solo las facturas NO pagadas
                for fee_detail in facturas_no_pagadas:
                    invoice_name = fee_detail.invoice_id.name if fee_detail.invoice_id else "Sin factura"
                    try:
                        if fee_detail.invoice_id:
                            fee_detail.invoice_id.button_draft()
                            fee_detail.invoice_id.button_cancel()
                        
                        # CRÍTICO: Eliminar el fee_detail para que se pueda recrear
                        fee_detail.unlink()
                        _logger.info("[CANCELAR ADMISION] ✓ Factura cancelada y fee eliminado: %s", invoice_name)
                    except Exception as e:
                        _logger.warning("[CANCELAR ADMISION] ✗ Error al cancelar %s: %s", invoice_name, str(e))
                
                if facturas_pagadas:
                    facturas_preservadas = [f.invoice_id.name for f in facturas_pagadas if f.invoice_id]
                    _logger.info("[CANCELAR ADMISION] ✓ Facturas PRESERVADAS (pagadas): %s", facturas_preservadas)
                else:
                    _logger.info("[CANCELAR ADMISION] No hay facturas pagadas para preservar")
            else:
                _logger.info("[CANCELAR ADMISION] ID: %s | No tiene estudiante o fees asociados", record.id)
            
            # Cambiar estado de la admisión
            record.state = 'cancel'
        
        return True


class ResStateCity(models.Model):
    _name = 'res.state.city'

    name = fields.Char('Nombre Ciudad')
    state_id = fields.Many2one('res.country.state', 'Estado')
    country_id = fields.Many2one('res.country', 'País')


class Utils(object):
    
    def remover_acentos(self, texto):
        """
        Elimina acentos y caracteres especiales para estandarizar.
        """
        if not texto:
            return ''
        return ''.join((c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn'))

    def quita_articulo(self, articulo):
        """
        Quitar articulo.
        """
        articulos = (
            'DE ',
            'DEL ',
            'LA ',
            'LOS ',
            'LAS ',
            'Y ',
            'MC ',
            'MAC ',
            'VON ',
            'VAN '
        )

        for item in articulos:
            data = articulo.replace(item, '')
        return data

    def quita_nombre(self, nombre):
        """
        Quitar nombres definidos en la tupla.
        """
        nombres = (
            'JOSE ',
            'J ',
            'MARIA ',
            'MA. ',
            'DE ',
            ' DE ',
            'DEL ',
            ' DEL ',
            'LA ',
            ' LA ',
            'LAS ',
            ' LAS ',
            'LOS ',
            ' LOS ',
            'MC ',
            'MC ',
            'MAC ',
            'VON ',
            'VAN ',
            ' Y '
        )

        for item in nombres:
            data = nombre.replace(item, '')
        return data

    def quita_CH_LL(self, texto):
        letras = texto[0:2]
        concatenar = texto[2:len(texto)]

        if letras == "CH":
            texto = "C%s" % concatenar
        elif letras == "LL":
            texto = "L%s" % concatenar
        return texto

    def busca_consonante(self, palabra):
        valor = ''
        consonante = ''
        longitud = 0
        # Validar si no es null
        if palabra is not None:
            longitud = len(palabra)
            longitud = longitud - 1
            valor = palabra[1:longitud]
        else:
            valor = 'X'

        for letra in valor:
            if letra == "Ñ":
                consonante = 'X'
                break
            elif self.consonante(letra):
                consonante = letra
                break
        return consonante

    def consonante(self, consonante):
        """
        Evaluación del consonante.
        """
        consonantes = (
            'B',
            'C',
            'D',
            'F',
            'G',
            'H',
            'J',
            'K',
            'L',
            'M',
            'N',
            'P',
            'Q',
            'R',
            'S',
            'T',
            'V',
            'W',
            'X',
            'Y',
            'Z'
        )

        for item in consonantes:
            if item == consonante:
                return True
                break
        return False

    def busca_vocal(self, paterno):
        """
        Busqueda de vocal del apellido paterno.
        """
        size = len(paterno) - 1
        paterno = paterno[1:size]
        data = ''
        for item in paterno:
            if self.vocal(vocal=item):
                data = item
                break
        return data

    def vocal(self, vocal):
        """
        Evaluación de vocal.
        """
        vocales = (
            'A',
            'E',
            'I',
            'O',
            'U',
            'Á',
            'É',
            'Í',
            'Ó',
            'Ú'
        )

        return vocal in vocales

    def upper(self, texto):
        """
        Convertir palabra de mayusculas y quitar acentos.
        """
        if not texto:
            return ''
        palabra = texto.upper()
        palabra = self.remover_acentos(palabra)
        return palabra.strip()

    def get_anio(self, fecha):
        """
        Obtiene año de fecha de nacimiento.
        """
        try:
            fecha = datetime.strptime(fecha, '%Y-%m-%d').date()
            return fecha.year
        except Exception as e:
            raise str(e)


class BaseGenerator(object):
    def genera(self):
        raise NotImplementedError("No implemetado.")

    def parse(self, nombres, paterno, materno=None, estado=None):
        # Al pasar por Utils().upper() se eliminan los acentos
        # Esto permite que "MÉXICO" entre al diccionario como "MEXICO"
        if estado != None:
            self.estado = Utils().upper(estado)

        if materno is not None:
            self.materno = Utils().upper(materno)
            self.materno = Utils().quita_articulo(self.materno)
            self.materno = Utils().quita_CH_LL(self.materno)

        self.nombres = Utils().upper(nombres)
        self.paterno = Utils().upper(paterno)

        self.nombres = Utils().quita_nombre(self.nombres)
        self.paterno = Utils().quita_articulo(self.paterno)

        self.nombres = Utils().quita_CH_LL(self.nombres)
        self.paterno = Utils().quita_CH_LL(self.paterno)

    def base_dato_fiscal(self, nombres, paterno, materno, fecha):
        # Regresa iniciales del nombre y verifica palabras
        dato_fiscal = self.iniciales_nombre(nombres, paterno, materno)
        dato_fiscal = self.verifica_palabra(dato_fiscal)
        # Agrega fecha de nacimineto
        fecha_nacimiento = self.parse_fecha(fecha)
        dato_fiscal += fecha_nacimiento

        return dato_fiscal

    def iniciales_nombre(self, nombres, paterno, materno):
        iniciales = ''
        # Inicial del apellido paterno
        iniciales = paterno[0:1]
        # Busca la primera vocal del apellido paterno
        vocal = Utils().busca_vocal(paterno)
        # Agrega vocal
        iniciales += vocal
        # inicial del apellido materno y nombre
        if materno is None:
            iniciales += 'X'
        else:
            iniciales += materno[0:1]
        iniciales += nombres[0:1]

        return iniciales

    def verifica_palabra(self, rfc):

        palabras = [
            'BUEI', 'BUEY', 'CACA', 'CACO', 'CAGA', 'CAGO', 'CAKA', 'CAKO', 'COGE',
            'COGI', 'COJA', 'COJE', 'COJI', 'COJO', 'COLA', 'CULO', 'FALO', 'FETO',
            'GETA', 'GUEI', 'GUEY', 'JETA', 'JOTO', 'KACA', 'KACO', 'KAGA', 'KAGO',
            'KAKA', 'KAKO', 'KOGE', 'KOGI', 'KOJA', 'KOJE', 'KOJI', 'KOJO', 'KOLA',
            'KULO', 'LILO', 'LOCA', 'LOCO', 'LOKA', 'LOKO', 'MAME', 'MAMO', 'MEAR',
            'MEAS', 'MEON', 'MIAR', 'MION', 'MOCO', 'MOKO', 'MULA', 'MULO', 'NACA',
            'NACO', 'PEDA', 'PEDO', 'PENE', 'PIPI', 'PITO', 'POPO', 'PUTA', 'PUTO',
            'QULO', 'RATA', 'ROBA', 'ROBE', 'ROBO', 'RUIN', 'SENO', 'TETA', 'VUEI',
            'VUEY', 'WUEI', 'WUEY',
        ]

        for palabra in palabras:
            if palabra == rfc:
                rfc = "XXXX"
                break

        return rfc

    def parse_fecha(self, fecha):
        fecha_nac = ""
        fecha_type = type(fecha)

        if fecha is None:
            fecha = fields.Datetime().today()
        else:
            if not (fecha_type is datetime or fecha_type is datetime.date):
                fecha = datetime.strptime(fecha, '%Y-%m-%d').date()

        anio = str(fecha.year)
        anio = anio[2:4]
        # Rellena con ceros a la izquierda
        mes = str(fecha.month).zfill(2)
        dia = str(fecha.day).zfill(2)
        fecha_nac += anio + mes + dia

        return fecha_nac

    def entidad_federativa(self, param):
        estado = None
        # Diccionario actualizado para cubrir nombres completos y variantes
        estados = {
            '': '', 
            'AGUASCALIENTES': 'AS', 
            'BAJA CALIFORNIA': 'BC',
            'BAJA CALIFORNIA SUR': 'BS', 
            'CAMPECHE': 'CC', 
            'CHIAPAS': 'CS',
            'CHIHUAHUA': 'CH', 
            'COAHUILA': 'CL', 
            'COAHUILA DE ZARAGOZA': 'CL',
            'COLIMA': 'CM', 
            'DISTRITO FEDERAL': 'DF',
            'CIUDAD DE MEXICO': 'DF',
            'CDMX': 'DF',
            'DURANGO': 'DG', 
            'GUANAJUATO': 'GT', 
            'GUERRERO': 'GR', 
            'HIDALGO': 'HG',
            'JALISCO': 'JC', 
            'MEXICO': 'MC', 
            'ESTADO DE MEXICO': 'MC',
            'MICHOACAN': 'MN', 
            'MICHOACAN DE OCAMPO': 'MN',
            'MORELOS': 'MS',
            'NAYARIT': 'NT', 
            'NUEVO LEON': 'NL', 
            'OAXACA': 'OC', 
            'PUEBLA': 'PL',
            'QUERETARO': 'QT', 
            'QUINTANA ROO': 'QR', 
            'SAN LUIS POTOSI': 'SP',
            'SINALOA': 'SL', 
            'SONORA': 'SR', 
            'TABASCO': 'TC', 
            'TAMAULIPAS': 'TS',
            'TLAXCALA': 'TL', 
            'VERACRUZ': 'VZ', 
            'VERACRUZ DE IGNACIO DE LA LLAVE': 'VZ',
            'YUCATAN': 'YN', 
            'ZACATECAS': 'ZS',
            'NACIDO EXTRANJERO': 'NE', 
            'EXTRANJERO': 'NE',
            'JUAREZ': '',
        }

        # Aseguramos que el parametro no tenga acentos y sea mayusculas para coincidir con las llaves
        param = Utils().upper(param)

        for key, value in estados.items():
            if key == param:
                estado = value
        
        # Fallback por si contiene "MEXICO" pero no coincidió exacto y no es Ciudad de Mexico
        if not estado and 'MEXICO' in param and 'CIUDAD' not in param and 'DF' not in param:
             estado = 'MC'
        
        if not estado and param == 'NE':
            estado = 'NE'

        return estado

    def consonante_curp(self, param):
        consonante = Utils().busca_consonante(param)
        return consonante

    def anio_fecha(self, fecha):
        anio = Utils().get_anio(fecha)
        return anio


class CalculeCURP(BaseGenerator):
    key_value = 'curp'
    DATOS_REQUERIDOS = ('nombres', 'paterno', 'materno', 'fecha', 'genero', 'estado')
    _dato_parcial = None

    def __init__(self, **kargs):

        self.nombres = kargs['nombres']
        self.paterno = kargs['paterno']
        self.materno = kargs['materno']
        self.fecha = kargs['fecha']
        self.genero = kargs['genero']
        self.estado = kargs['estado']

        self.parse(
            nombres=self.nombres, paterno=self.paterno, materno=self.materno,
            estado=self.estado
        )

        self._dato_parcial = self.base_dato_fiscal(
            nombres=self.nombres, paterno=self.paterno, materno=self.materno,
            fecha=self.fecha
        )

    def genera(self):
        curp = self._dato_parcial
        # Agregar genero de la persona
        genero = self.genero.capitalize()
        genero_fin = 'M'
        if genero == 'M':
            genero_fin = 'H'
        curp += genero_fin
        # curp += self.genero.capitalize()
        # Agregar clave de la entidad
        clave_estado = self.entidad_federativa(self.estado)
        if not clave_estado:
            # Fallback simple por si falla el estado
            clave_estado = 'NE'
        curp += clave_estado
        # Agrgar consonantes
        con_paterno = self.consonante_curp(self.paterno)
        curp += con_paterno
        con_materno = self.consonante_curp(self.materno)
        curp += con_materno
        con_nombres = self.consonante_curp(self.nombres)
        curp += con_nombres
        # Agregar año al curp
        anio = self.anio_fecha(self.fecha)
        homoclave = self.homoclave_curp(anio)
        # Agregar homoclave
        curp += homoclave
        # Agrgar digito verificador
        digito = self.digito_verificador(curp)
        curp += digito
        return curp

    def homoclave_curp(self, anio):
        homoclave = ""
        if anio < 2000:
            homoclave = "0"
        elif anio >= 2000:
            homoclave = "A"

        return homoclave

    def digito_verificador(self, curp):
        contador = 18
        count = 0
        valor = 0
        sumaria = 0

        verificadores = {
            '0': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
            'A': 10, 'B': 11, 'C': 12, 'D': 13, 'E': 14, 'F': 15, 'G': 16, 'H': 17, 'I': 18,
            'J': 19, 'K': 20, 'L': 21, 'M': 22, 'N': 23, 'Ñ': 24, 'O': 25, 'P': 26, 'Q': 27,
            'R': 28, 'S': 29, 'T': 30, 'U': 31, 'V': 32, 'W': 33, 'X': 34, 'Y': 35, 'Z': 36
        }

        for count in range(0, len(curp)):
            posicion = curp[count]

            for key, value in verificadores.items():
                if posicion == key:
                    valor = (value * contador)

            contador = contador - 1
            sumaria = sumaria + valor

        # Sacar el residuo
        num_ver = sumaria % 10
        # Devuelve el valor absoluto en caso de que sea negativo
        num_ver = abs(10 - num_ver)
        # En caso de que sea 10 el digito es 0
        if num_ver == 10:
            num_ver = 0
        return str(num_ver)

    @property
    def data(self):
        return self.genera()