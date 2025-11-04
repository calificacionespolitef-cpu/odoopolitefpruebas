# -*- coding: utf-8 -*-
###############################################################################
#
#    OpenEduCat Inc
#    Copyright (C) 2009-TODAY OpenEduCat Inc(<http://www.openeducat.org>).
#
###############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import logging
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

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
        ('auto', 'Automático (según estado Odoo)'),
        ('activate', 'Activar todos'),
        ('suspend', 'Suspender todos')
    ], string='Acción en Moodle', default='auto', required=True,
       help='Auto: Activos en Odoo = Activos en Moodle, otros = Suspendidos')
    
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
    
    # 🆕 CAMPOS PARA PROCESAMIENTO POR LOTES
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
        """
        Realiza una petición al webservice de Moodle
        """
        if not self.moodle_url or not self.moodle_token:
            raise UserError(_('Debe configurar la URL y Token de Moodle'))
        
        # Asegurar que la URL termine correctamente
        moodle_url = self.moodle_url.rstrip('/')
        moodle_rest = f"{moodle_url}/webservice/rest/server.php"
        
        params.update({
            'wstoken': self.moodle_token,
            'wsfunction': function,
            'moodlewsrestformat': 'json'
        })
        
        try:
            _logger.info(f"🌐 Llamando a Moodle: {function}")
            _logger.info(f"📍 URL: {moodle_rest}")
            response = requests.post(moodle_rest, data=params, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            _logger.info(f"📥 Status Code: {response.status_code}")
            
            if isinstance(result, dict) and 'exception' in result:
                error_msg = result.get('message', 'Error desconocido')
                _logger.error(f"❌ Error de Moodle: {error_msg}")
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
        """
        Busca un usuario en Moodle por su matrícula (username)
        """
        try:
            _logger.info(f"🔍 Buscando en Moodle usuario con matrícula: {idnumber}")
            
            # CORRECCIÓN: En Moodle el username ES la matrícula
            result = self._moodle_request('core_user_get_users', {
                'criteria[0][key]': 'username',
                'criteria[0][value]': idnumber
            })
            
            _logger.info(f"📥 Respuesta de Moodle: {result}")
            
            if result and isinstance(result, dict) and 'users' in result:
                users = result['users']
                if users:
                    _logger.info(f"✅ Usuario encontrado: {users[0].get('username')} (ID: {users[0].get('id')})")
                    return users[0]
                else:
                    _logger.warning(f"⚠️ No se encontró usuario con username: {idnumber}")
            
            return None
        except Exception as e:
            _logger.error(f"❌ Error al buscar usuario en Moodle para matrícula {idnumber}: {e}")
            return None
    
    def _update_moodle_user_status(self, moodle_user_id, suspended):
        """
        Actualiza el estado de suspensión de un usuario en Moodle
        suspended: 0 = Activo, 1 = Suspendido
        """
        try:
            self._moodle_request('core_user_update_users', {
                'users[0][id]': moodle_user_id,
                'users[0][suspended]': suspended
            })
            return True
        except Exception as e:
            _logger.error(f"Error al actualizar usuario {moodle_user_id} en Moodle: {e}")
            return False
    
    # ============================================
    # MÉTODOS DE SINCRONIZACIÓN
    # ============================================
    def _sync_student(self, student):
        """
        Sincroniza un estudiante individual con Moodle
        Retorna: (success, message)
        """
        if not student.gr_no:
            return (False, 'Sin matrícula')
        
        # Buscar usuario en Moodle
        moodle_user = self._get_moodle_user_by_idnumber(student.gr_no)
        
        if not moodle_user:
            return (False, 'No encontrado en Moodle')
        
        moodle_user_id = moodle_user.get('id')
        current_suspended = moodle_user.get('suspended', 0)
        
        # Determinar acción según configuración
        if self.moodle_action == 'activate':
            should_suspend = 0
        elif self.moodle_action == 'suspend':
            should_suspend = 1
        else:  # auto
            # Activo en Odoo = Activo en Moodle
            should_suspend = 0 if student.state == 'Al corriente' else 1
        
        # Verificar si necesita actualización
        if current_suspended == should_suspend:
            status = 'Activo' if should_suspend == 0 else 'Suspendido'
            return (True, f'Ya estaba {status}')
        
        # Actualizar en Moodle
        action_text = "Activando" if should_suspend == 0 else "Suspendiendo"
        _logger.info(f"   {action_text}: {student.name} ({student.gr_no})")
        
        if self._update_moodle_user_status(moodle_user_id, should_suspend):
            status = 'Activado' if should_suspend == 0 else 'Suspendido'
            return (True, status)
        else:
            return (False, 'Error al actualizar')
    
    def _get_students_to_sync(self):
        """
        Obtiene la lista de estudiantes a sincronizar según los filtros
        """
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
            
            # Buscar estudiantes del año académico
            Admission = self.env['op.admission.register']
            
            if 'academic_year_id' in Admission._fields:
                year_field = 'academic_year_id'
            elif 'academic_years_id' in Admission._fields:
                year_field = 'academic_years_id'
            else:
                raise UserError(_('No se encontró campo de año académico en op.admission.register'))
            
            admissions = Admission.search([(year_field, '=', self.academic_year_id.id)])
            student_ids = set()
            
            for adm in admissions:
                if hasattr(adm, 'admission_ids') and adm.admission_ids:
                    for entrada in adm.admission_ids:
                        if entrada.student_id:
                            student_ids.add(entrada.student_id.id)
                elif hasattr(adm, 'student_id') and adm.student_id:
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
        """
        Ejecuta la sincronización con Moodle (primer lote o inicia proceso)
        """
        self.ensure_one()
        
        # Si es la primera vez, obtener todos los estudiantes
        if self.processing_state == 'draft':
            return self._start_sync_process()
        else:
            # Continuar con el siguiente lote
            return self._process_next_batch()
    
    def _start_sync_process(self):
        """
        Inicia el proceso de sincronización y procesa el primer lote
        """
        self.ensure_one()
        
        # Obtener estudiantes
        try:
            students = self._get_students_to_sync()
        except UserError as e:
            raise e
        
        if not students:
            raise UserError(_('No se encontraron estudiantes para sincronizar'))
        
        total_count = len(students)
        total_batches = (total_count + self.batch_size - 1) // self.batch_size
        
        _logger.info(f"{'='*60}")
        _logger.info(f"🔄 INICIANDO SINCRONIZACIÓN CON MOODLE")
        _logger.info(f"   Total de estudiantes: {total_count}")
        _logger.info(f"   Tamaño de lote: {self.batch_size}")
        _logger.info(f"   Total de lotes: {total_batches}")
        _logger.info(f"   Acción: {self.moodle_action}")
        _logger.info(f"{'='*60}")
        
        # Guardar IDs de estudiantes para procesar
        student_ids = [s.id for s in students]
        
        self.write({
            'total_students': total_count,
            'total_batches': total_batches,
            'current_batch': 0,
            'remaining_students': total_count,
            'processing_state': 'in_progress',
            'student_ids_to_process': ','.join(map(str, student_ids))
        })
        
        # Procesar primer lote
        return self._process_next_batch()
    
    def _process_next_batch(self):
        """
        Procesa el siguiente lote de estudiantes automáticamente
        """
        self.ensure_one()
        
        # Obtener IDs pendientes
        if not self.student_ids_to_process:
            return self._finish_sync_process()
        
        pending_ids = [int(sid) for sid in self.student_ids_to_process.split(',') if sid]
        
        if not pending_ids:
            return self._finish_sync_process()
        
        # Tomar los primeros batch_size estudiantes
        batch_ids = pending_ids[:self.batch_size]
        remaining_ids = pending_ids[self.batch_size:]
        
        students_batch = self.env['op.student'].browse(batch_ids)
        
        current_batch_num = self.current_batch + 1
        
        _logger.info(f"")
        _logger.info(f"{'='*60}")
        _logger.info(f"📦 PROCESANDO LOTE {current_batch_num}/{self.total_batches}")
        _logger.info(f"   Estudiantes en este lote: {len(students_batch)}")
        _logger.info(f"   Restantes después: {len(remaining_ids)}")
        _logger.info(f"{'='*60}")
        
        # Sincronizar cada estudiante del lote
        log_vals = []
        success = 0
        failed = 0
        not_found = 0
        
        for student in students_batch:
            success_flag, message = self._sync_student(student)
            
            if success_flag:
                if 'No encontrado' in message:
                    not_found += 1
                    status = 'not_found'
                else:
                    success += 1
                    status = 'success'
            else:
                failed += 1
                status = 'failed'
            
            # Crear log
            log_vals.append((0, 0, {
                'student_id': student.id,
                'student_name': student.name,
                'student_gr_no': student.gr_no or 'Sin matrícula',
                'student_state': student.state,
                'status': status,
                'message': message
            }))
        
        # Actualizar contadores
        self.write({
            'log_ids': log_vals,
            'success_count': self.success_count + success,
            'failed_count': self.failed_count + failed,
            'not_found_count': self.not_found_count + not_found,
            'current_batch': current_batch_num,
            'remaining_students': len(remaining_ids),
            'student_ids_to_process': ','.join(map(str, remaining_ids)) if remaining_ids else ''
        })
        
        _logger.info(f"")
        _logger.info(f"✅ Lote {current_batch_num} completado:")
        _logger.info(f"   Exitosos: {success}")
        _logger.info(f"   Fallidos: {failed}")
        _logger.info(f"   No encontrados: {not_found}")
        
        # 🆕 PROCESAMIENTO AUTOMÁTICO: Si quedan estudiantes, procesar automáticamente
        if remaining_ids:
            _logger.info(f"🔄 Procesando siguiente lote automáticamente...")
            self.env.cr.commit()  # Commit para guardar progreso
            return self._process_next_batch()  # Llamada recursiva
        else:
            return self._finish_sync_process()
    
    def _finish_sync_process(self):
        """
        Finaliza el proceso de sincronización
        """
        self.ensure_one()
        
        self.write({
            'processing_state': 'completed',
            'remaining_students': 0
        })
        
        _logger.info(f"")
        _logger.info(f"{'='*60}")
        _logger.info(f"🏁 SINCRONIZACIÓN COMPLETADA")
        _logger.info(f"📊 RESULTADO FINAL:")
        _logger.info(f"   Total procesados: {self.total_students}")
        _logger.info(f"   ✅ Exitosos: {self.success_count}")
        _logger.info(f"   ❌ Fallidos: {self.failed_count}")
        _logger.info(f"   🔍 No encontrados: {self.not_found_count}")
        _logger.info(f"{'='*60}")
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'wizard.moodle.sync',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'show_results': True}
        }
    
    @api.onchange('student_gr_no')
    def _onchange_student_gr_no(self):
        """
        Buscar estudiante por matrícula
        """
        if self.student_gr_no:
            student = self.env['op.student'].search([('gr_no', '=', self.student_gr_no)], limit=1)
            if student:
                self.student_id = student.id
    
    def action_test_connection(self):
        """
        Prueba la conexión con Moodle
        """
        self.ensure_one()
        
        try:
            # Intentar obtener info del sitio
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