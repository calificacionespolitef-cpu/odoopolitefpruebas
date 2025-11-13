# -*- coding: utf-8 -*-
###############################################################################
#
#    OpenEduCat Inc
#    Copyright (C) 2009-TODAY OpenEduCat Inc(<http://www.openeducat.org>).
#
###############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import date
import logging
import requests

_logger = logging.getLogger(__name__)


class WizardMoodleSync(models.TransientModel):
    _name = 'wizard.moodle.sync'
    _description = "Moodle Synchronization"

    # ============================================
    # CAMPOS DE CONFIGURACIÓN
    # ============================================
    moodle_url = fields.Char(
        string='Moodle URL', 
        default='https://plataforma.politefjrz.com',
        required=True,
        help='URL base de la plataforma Moodle'
    )
    moodle_token = fields.Char(
        string='Moodle Token',
        default='2cd2a9351591a40b9e6dd4882ca3561e',
        required=True,
        help='Token de acceso al webservice de Moodle'
    )
    
    # ============================================
    # CAMPOS DE FILTROS
    # ============================================
    sync_type = fields.Selection([
        ('by_year', 'Por Año Académico'),
        ('by_status', 'Por Estado de Alumno'),
        ('by_student', 'Alumno Individual'),
        ('all_active', 'Todos los Activos')
    ], string='Tipo de Sincronización', default='by_year', required=True)
    
    academic_year_id = fields.Many2one(
        'op.academic.year', 
        string='Año Académico',
        help='Sincronizar todos los estudiantes de este año académico'
    )
    
    student_state = fields.Selection([
        ('Al corriente', 'Activo'),
        ('Baja temporal', 'Baja temporal'),
        ('Baja definitiva', 'Baja definitiva'),
        ('Egresado', 'Egresado')
    ], string='Estado del Alumno')
    
    student_id = fields.Many2one(
        'op.student',
        string='Estudiante',
        help='Selecciona un estudiante específico para sincronizar'
    )
    
    student_gr_no = fields.Char(
        string='Matrícula',
        help='Buscar estudiante por número de matrícula'
    )
    
    # ============================================
    # CAMPOS DE ACCIÓN
    # ============================================
    moodle_action = fields.Selection([
        ('by_debt', 'Automático (según deuda)'),
        ('by_state', 'Según estado Odoo'),
        ('activate', 'Activar todos'),
        ('suspend', 'Suspender todos')
    ], string='Acción en Moodle', default='by_debt', required=True,
       help='''by_debt: Suspende según facturas vencidas
by_state: Activos en Odoo = Activos en Moodle
activate/suspend: Fuerza estado para todos''')
    
    # ============================================
    # CAMPOS DE RESULTADO
    # ============================================
    log_ids = fields.One2many(
        'wizard.moodle.sync.log',
        'sync_id',
        string='Log de Sincronización'
    )
    
    total_students = fields.Integer(string='Total Estudiantes', readonly=True)
    success_count = fields.Integer(string='Exitosos', readonly=True)
    failed_count = fields.Integer(string='Fallidos', readonly=True)
    not_found_count = fields.Integer(string='No encontrados en Moodle', readonly=True)
    suspended_by_debt = fields.Integer(string='Suspendidos (Baja Temporal + >=2 facturas)', readonly=True)
    active_with_debt = fields.Integer(string='Activos (Baja Temporal + 1 factura)', readonly=True)
    
    # CAMPOS PARA PROCESAMIENTO POR LOTES
    batch_size = fields.Integer(string='Tamaño de lote', default=100, readonly=True)
    current_batch = fields.Integer(string='Lote actual', default=0, readonly=True)
    total_batches = fields.Integer(string='Total de lotes', default=0, readonly=True)
    remaining_students = fields.Integer(string='Estudiantes restantes', default=0, readonly=True)
    processing_state = fields.Selection([
        ('draft', 'Borrador'),
        ('in_progress', 'En progreso'),
        ('completed', 'Completado')
    ], string='Estado', default='draft', readonly=True)
    student_ids_to_process = fields.Text(string='IDs pendientes', readonly=True)

    # ============================================
    # MÉTODOS DE API MOODLE
    # ============================================
    def _moodle_request(self, function, params):
        """Realiza una petición al webservice de Moodle"""
        if not self.moodle_url or not self.moodle_token:
            raise UserError(_('Debe configurar la URL y Token de Moodle'))
        
        moodle_url = self.moodle_url.rstrip('/')
        moodle_rest = f"{moodle_url}/webservice/rest/server.php"
        
        params.update({
            'wstoken': self.moodle_token,
            'wsfunction': function,
            'moodlewsrestformat': 'json'
        })
        
        try:
            _logger.info(f"[MOODLE API] Llamando a: {function}")
            response = requests.post(moodle_rest, data=params, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if isinstance(result, dict) and 'exception' in result:
                error_msg = result.get('message', 'Error desconocido')
                _logger.error(f"[MOODLE API] Error: {error_msg}")
                raise UserError(_(f"Error de Moodle: {error_msg}"))
            
            return result
        except requests.exceptions.Timeout:
            raise UserError(_('Timeout al conectar con Moodle. Intenta de nuevo.'))
        except requests.exceptions.ConnectionError:
            raise UserError(_('No se pudo conectar con Moodle. Verifica la URL.'))
        except requests.exceptions.RequestException as e:
            raise UserError(_(f"Error al conectar con Moodle: {str(e)}"))
        except ValueError as e:
            raise UserError(_(f"Error al parsear respuesta de Moodle: {str(e)}"))
    
    def _get_moodle_user_by_idnumber(self, idnumber):
        """Busca un usuario en Moodle por su matrícula (username)"""
        try:
            result = self._moodle_request('core_user_get_users', {
                'criteria[0][key]': 'username',
                'criteria[0][value]': idnumber
            })
            
            if result and isinstance(result, dict) and 'users' in result:
                users = result['users']
                if users:
                    return users[0]
            
            return None
        except Exception as e:
            _logger.error(f"[MOODLE] Error al buscar usuario {idnumber}: {e}")
            return None
    
    def _update_moodle_user_status(self, moodle_user_id, suspended):
        """Actualiza el estado de suspensión de un usuario en Moodle
        suspended: True/False o 0/1"""
        try:
            # Convertir a int (0 o 1)
            suspend_value = 1 if suspended else 0
            
            _logger.info(f"[MOODLE] Actualizando user_id={moodle_user_id}, suspended={suspend_value}")
            
            self._moodle_request('core_user_update_users', {
                'users[0][id]': int(moodle_user_id),
                'users[0][suspended]': int(suspend_value)
            })
            
            _logger.info(f"[MOODLE] Usuario {moodle_user_id} actualizado correctamente")
            return True
        except Exception as e:
            _logger.error(f"[MOODLE] Error al actualizar usuario {moodle_user_id}: {e}")
            return False
    
    # ============================================
    # MÉTODOS DE LÓGICA DE DEUDA
    # ============================================
    def _get_unpaid_invoices_count(self, student):
        """Cuenta las facturas VENCIDAS de un estudiante
        SOLO cuenta facturas donde:
        - Estado: Publicado (posted)
        - NO están pagadas
        - Fecha de vencimiento YA PASÓ (< hoy)
        """
        _logger.info(f"[DEUDA] Verificando facturas para: {student.name} ({student.gr_no})")
        
        if not student.partner_id:
            _logger.info(f"[DEUDA] Sin partner_id - retorna 0")
            return 0
        
        today = fields.Date.context_today(self)
        _logger.info(f"[DEUDA] Fecha actual: {today}")
        
        # Buscar facturas no pagadas
        invoices = self.env['account.move'].search([
            ('partner_id', '=', student.partner_id.id),
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('payment_state', 'in', ['not_paid', 'partial'])
        ])
        
        _logger.info(f"[DEUDA] Total facturas no pagadas: {len(invoices)}")
        
        # Contar solo las VENCIDAS
        unpaid_count = 0
        for invoice in invoices:
            if invoice.invoice_date_due:
                if invoice.invoice_date_due < today:
                    unpaid_count += 1
                    _logger.info(f"[DEUDA]    VENCIDA: {invoice.name} | Vence: {invoice.invoice_date_due}")
                else:
                    _logger.info(f"[DEUDA]    Pendiente: {invoice.name} | Vence: {invoice.invoice_date_due} (no vencida)")
            else:
                _logger.info(f"[DEUDA]    Sin fecha vencimiento: {invoice.name}")
        
        _logger.info(f"[DEUDA] TOTAL FACTURAS VENCIDAS: {unpaid_count}")
        return unpaid_count
    
    def _should_suspend_by_debt(self, student):
        """
        Determina si suspender según deuda
        REGLAS:
        - AL CORRIENTE + 0 facturas = ACTIVAR
        - BAJA TEMPORAL + 1 factura = ACTIVAR
        - BAJA TEMPORAL + 2+ facturas = SUSPENDER
        - EGRESADO/BAJA DEFINITIVA = NO MODIFICAR
        - ADMISIÓN DRAFT = SUSPENDER
        
        Retorna: (should_suspend, mensaje)
        """
        _logger.info(f"[REGLAS] Evaluando: {student.name}")
        _logger.info(f"[REGLAS] Estado Odoo: {student.state}")
        
        # Ignorar egresados y bajas definitivas
        if student.state in ['Egresado', 'Baja definitiva']:
            _logger.info(f"[REGLAS] Resultado: NO MODIFICAR (Egresado/Baja definitiva)")
            return (False, 'Egresado/Baja definitiva - No modificar')
        
        # Verificar admisión draft
        admission = self.env['op.admission'].search([
            ('student_id', '=', student.id)
        ], limit=1)
        
        if admission and admission.state == 'draft':
            _logger.info(f"[REGLAS] Resultado: SUSPENDER (Admisión Draft)")
            return (True, 'Admisión en Draft - Suspender')
        
        # Contar facturas vencidas
        unpaid_count = self._get_unpaid_invoices_count(student)
        
        # APLICAR REGLAS
        if student.state == 'Al corriente':
            if unpaid_count == 0:
                _logger.info(f"[REGLAS] Resultado: ACTIVAR (Al corriente sin deuda)")
                return (False, 'Al corriente sin deuda - Activar')
            else:
                _logger.info(f"[REGLAS] Resultado: SUSPENDER (Al corriente CON {unpaid_count} factura(s) - inconsistencia)")
                return (True, f'Al corriente con {unpaid_count} factura(s) vencida(s) - Suspender')
        
        elif student.state == 'Baja temporal':
            if unpaid_count >= 2:
                _logger.info(f"[REGLAS] Resultado: SUSPENDER (Baja temporal + {unpaid_count} facturas)")
                return (True, f'Baja temporal + {unpaid_count} facturas vencidas - Suspender')
            elif unpaid_count == 1:
                _logger.info(f"[REGLAS] Resultado: ACTIVAR (Baja temporal + 1 factura)")
                return (False, 'Baja temporal + 1 factura vencida - Activar')
            else:
                _logger.info(f"[REGLAS] Resultado: ACTIVAR (Baja temporal sin facturas vencidas)")
                return (False, 'Baja temporal sin facturas vencidas - Activar')
        
        else:
            # Otros estados
            if unpaid_count >= 2:
                _logger.info(f"[REGLAS] Resultado: SUSPENDER (Estado {student.state} + {unpaid_count} facturas)")
                return (True, f'Estado {student.state} + {unpaid_count} facturas - Suspender')
            else:
                _logger.info(f"[REGLAS] Resultado: ACTIVAR (Estado {student.state})")
                return (False, f'Estado {student.state} - Activar')
    
    # ============================================
    # MÉTODOS DE SINCRONIZACIÓN
    # ============================================
    def _sync_student(self, student):
        """Sincroniza un estudiante con Moodle"""
        _logger.info(f"")
        _logger.info(f"{'='*70}")
        _logger.info(f"[SYNC] PROCESANDO: {student.name} ({student.gr_no})")
        _logger.info(f"{'='*70}")
        
        if not student.gr_no:
            _logger.info(f"[SYNC] ERROR: Sin matrícula")
            return (False, 'Sin matrícula', None)
        
        # Buscar en Moodle
        moodle_user = self._get_moodle_user_by_idnumber(student.gr_no)
        
        if not moodle_user:
            _logger.info(f"[SYNC] ERROR: No encontrado en Moodle")
            return (False, 'No encontrado en Moodle', None)
        
        moodle_user_id = moodle_user.get('id')
        current_suspended = moodle_user.get('suspended', 0)
        
        _logger.info(f"[SYNC] Usuario Moodle ID: {moodle_user_id}")
        _logger.info(f"[SYNC] Estado actual en Moodle: {'Suspendido' if current_suspended else 'Activo'}")
        
        # Determinar acción
        debt_category = None
        
        if self.moodle_action == 'by_debt':
            should_suspend, message_detail = self._should_suspend_by_debt(student)
            
            # Categorizar
            if should_suspend:
                debt_category = 'suspended_debt'
            else:
                unpaid = self._get_unpaid_invoices_count(student)
                debt_category = 'active_debt' if unpaid == 1 else 'active_no_debt'
        
        elif self.moodle_action == 'activate':
            should_suspend = False
            message_detail = 'Forzar activación'
        
        elif self.moodle_action == 'suspend':
            should_suspend = True
            message_detail = 'Forzar suspensión'
        
        else:  # by_state
            should_suspend = student.state != 'Al corriente'
            message_detail = f'Según estado: {student.state}'
        
        # Verificar si necesita cambio
        needs_change = (current_suspended == 1 and not should_suspend) or \
                       (current_suspended == 0 and should_suspend)
        
        if not needs_change:
            status = 'Activo' if not should_suspend else 'Suspendido'
            _logger.info(f"[SYNC] Ya estaba {status} - No requiere cambio")
            return (True, f'Ya estaba {status} - {message_detail}', debt_category)
        
        # Actualizar en Moodle
        action = "ACTIVAR" if not should_suspend else "SUSPENDER"
        _logger.info(f"[SYNC] Acción a realizar: {action}")
        _logger.info(f"[SYNC] Razón: {message_detail}")
        
        if self._update_moodle_user_status(moodle_user_id, should_suspend):
            status = 'Activado' if not should_suspend else 'Suspendido'
            _logger.info(f"[SYNC] ÉXITO: {status}")
            return (True, f'{status} - {message_detail}', debt_category)
        else:
            _logger.error(f"[SYNC] ERROR: Fallo al actualizar")
            return (False, f'Error al actualizar - {message_detail}', None)
    
    def _get_students_to_sync(self):
        """Obtiene estudiantes a sincronizar según filtros"""
        domain = []
        
        if self.sync_type == 'by_student':
            if self.student_id:
                return [self.student_id]
            elif self.student_gr_no:
                student = self.env['op.student'].search([('gr_no', '=', self.student_gr_no)], limit=1)
                if not student:
                    raise UserError(_(f'No se encontró estudiante con matrícula: {self.student_gr_no}'))
                return [student]
            else:
                raise UserError(_('Debe seleccionar un estudiante o ingresar una matrícula'))
        
        elif self.sync_type == 'by_year':
            if not self.academic_year_id:
                raise UserError(_('Debe seleccionar un año académico'))
            
            admissions = self.env['op.admission'].search([
                ('register_id.academic_years_id', '=', self.academic_year_id.id)
            ])
            
            student_ids = set()
            for adm in admissions:
                if adm.student_id:
                    student_ids.add(adm.student_id.id)
            
            if not student_ids:
                raise UserError(_('No se encontraron estudiantes para este año académico'))
            
            domain.append(('id', 'in', list(student_ids)))
        
        elif self.sync_type == 'by_status':
            if not self.student_state:
                raise UserError(_('Debe seleccionar un estado de alumno'))
            domain.append(('state', '=', self.student_state))
        
        elif self.sync_type == 'all_active':
            domain.append(('state', '=', 'Al corriente'))
        
        return self.env['op.student'].search(domain)
    
    # ============================================
    # ACCIÓN PRINCIPAL
    # ============================================
    def action_sync_students(self):
        """Ejecuta la sincronización"""
        self.ensure_one()
        
        if self.processing_state == 'draft':
            return self._start_sync_process()
        else:
            return self._process_next_batch()
    
    def _start_sync_process(self):
        """Inicia el proceso"""
        self.ensure_one()
        
        try:
            students = self._get_students_to_sync()
        except UserError as e:
            raise e
        
        if not students:
            raise UserError(_('No se encontraron estudiantes para sincronizar'))
        
        total_count = len(students)
        total_batches = (total_count + self.batch_size - 1) // self.batch_size
        
        _logger.info(f"{'='*60}")
        _logger.info(f"[INICIO] SINCRONIZACIÓN CON MOODLE")
        _logger.info(f"[INICIO] Total estudiantes: {total_count}")
        _logger.info(f"[INICIO] Tamaño lote: {self.batch_size}")
        _logger.info(f"[INICIO] Total lotes: {total_batches}")
        _logger.info(f"[INICIO] Acción: {self.moodle_action}")
        _logger.info(f"{'='*60}")
        
        student_ids = [s.id for s in students]
        
        self.write({
            'total_students': total_count,
            'total_batches': total_batches,
            'current_batch': 0,
            'remaining_students': total_count,
            'processing_state': 'in_progress',
            'student_ids_to_process': ','.join(map(str, student_ids))
        })
        
        return self._process_next_batch()
    
    def _process_next_batch(self):
        """Procesa siguiente lote"""
        self.ensure_one()
        
        if not self.student_ids_to_process:
            return self._finish_sync_process()
        
        pending_ids = [int(sid) for sid in self.student_ids_to_process.split(',') if sid]
        
        if not pending_ids:
            return self._finish_sync_process()
        
        batch_ids = pending_ids[:self.batch_size]
        remaining_ids = pending_ids[self.batch_size:]
        
        students_batch = self.env['op.student'].browse(batch_ids)
        
        current_batch_num = self.current_batch + 1
        
        _logger.info(f"")
        _logger.info(f"[LOTE {current_batch_num}/{self.total_batches}] Procesando {len(students_batch)} estudiantes")
        
        # Procesar cada estudiante
        log_vals = []
        success = 0
        failed = 0
        not_found = 0
        suspended_debt = 0
        active_debt = 0
        
        for student in students_batch:
            success_flag, message, debt_category = self._sync_student(student)
            
            if success_flag:
                if 'No encontrado' in message:
                    not_found += 1
                    status = 'not_found'
                else:
                    success += 1
                    status = 'success'
                    
                    if debt_category == 'suspended_debt':
                        suspended_debt += 1
                    elif debt_category == 'active_debt':
                        active_debt += 1
            else:
                failed += 1
                status = 'failed'
            
            log_vals.append((0, 0, {
                'student_id': student.id,
                'student_name': student.name,
                'student_gr_no': student.gr_no or 'Sin matrícula',
                'student_state': student.state,
                'status': status,
                'message': message
            }))
        
        self.write({
            'log_ids': log_vals,
            'success_count': self.success_count + success,
            'failed_count': self.failed_count + failed,
            'not_found_count': self.not_found_count + not_found,
            'suspended_by_debt': self.suspended_by_debt + suspended_debt,
            'active_with_debt': self.active_with_debt + active_debt,
            'current_batch': current_batch_num,
            'remaining_students': len(remaining_ids),
            'student_ids_to_process': ','.join(map(str, remaining_ids)) if remaining_ids else ''
        })
        
        _logger.info(f"[LOTE {current_batch_num}] Completado: {success} éxitos, {failed} fallos, {not_found} no encontrados")
        
        if remaining_ids:
            _logger.info(f"[LOTE {current_batch_num}] Procesando siguiente lote...")
            self.env.cr.commit()
            return self._process_next_batch()
        else:
            return self._finish_sync_process()
    
    def _finish_sync_process(self):
        """Finaliza el proceso"""
        self.ensure_one()
        
        self.write({
            'processing_state': 'completed',
            'remaining_students': 0
        })
        
        _logger.info(f"")
        _logger.info(f"{'='*60}")
        _logger.info(f"[FIN] SINCRONIZACIÓN COMPLETADA")
        _logger.info(f"[FIN] Total procesados: {self.total_students}")
        _logger.info(f"[FIN] Exitosos: {self.success_count}")
        _logger.info(f"[FIN] Fallidos: {self.failed_count}")
        _logger.info(f"[FIN] No encontrados: {self.not_found_count}")
        if self.moodle_action == 'by_debt':
            _logger.info(f"[FIN] Suspendidos por deuda: {self.suspended_by_debt}")
            _logger.info(f"[FIN] Activos con 1 factura: {self.active_with_debt}")
        _logger.info(f"{'='*60}")
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'wizard.moodle.sync',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'show_results': True}
        }
    
    def action_new_sync(self):
        """Crea una nueva sincronización limpia"""
        self.ensure_one()
        
        # Crear nuevo wizard con los mismos valores de configuración
        new_wizard = self.create({
            'moodle_url': self.moodle_url,
            'moodle_token': self.moodle_token,
            'sync_type': self.sync_type,
            'academic_year_id': self.academic_year_id.id if self.academic_year_id else False,
            'student_state': self.student_state,
            'moodle_action': self.moodle_action,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'wizard.moodle.sync',
            'res_id': new_wizard.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {}
        }
    
    @api.onchange('student_gr_no')
    def _onchange_student_gr_no(self):
        """Buscar estudiante por matrícula"""
        if self.student_gr_no:
            student = self.env['op.student'].search([('gr_no', '=', self.student_gr_no)], limit=1)
            if student:
                self.student_id = student.id
    
    def action_test_connection(self):
        """Prueba la conexión con Moodle"""
        self.ensure_one()
        
        try:
            result = self._moodle_request('core_webservice_get_site_info', {})
            
            site_name = result.get('sitename', 'N/A')
            moodle_version = result.get('release', 'N/A')
            
            message = f"""
✅ Conexión exitosa con Moodle

📌 Nombre del sitio: {site_name}
📌 Versión: {moodle_version}
📌 URL: {self.moodle_url}
            """
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Conexión Exitosa'),
                    'message': message,
                    'type': 'success',
                    'sticky': True,
                }
            }
            
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Error de Conexión'),
                    'message': f'No se pudo conectar con Moodle:\n{str(e)}',
                    'type': 'danger',
                    'sticky': True,
                }
            }


class WizardMoodleSyncLog(models.TransientModel):
    _name = 'wizard.moodle.sync.log'
    _description = "Moodle Sync Log"
    _order = 'status, student_name'

    sync_id = fields.Many2one('wizard.moodle.sync', string='Sync', required=True, ondelete='cascade')
    student_id = fields.Many2one('op.student', string='Estudiante')
    student_name = fields.Char(string='Nombre')
    student_gr_no = fields.Char(string='Matrícula')
    student_state = fields.Char(string='Estado en Odoo')
    status = fields.Selection([
        ('success', 'Exitoso'),
        ('failed', 'Fallido'),
        ('not_found', 'No encontrado en Moodle')
    ], string='Estado', required=True)
    message = fields.Char(string='Mensaje')