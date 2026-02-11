from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_sistema.deposito_dao import DepositoDao
from app.dao.ref_sistema.SucursalDao import SucursalDao

deposito_mod = Blueprint('depositomod', __name__, template_folder='templates')

@deposito_mod.route('/index-depositos')
def index_depositos():
    """Página principal - Solo renderiza el template"""
    segment = get_segment(request)
    return render_template('index-depositos.html', segment=segment)

@deposito_mod.route('/list-depositos', methods=['GET'])
def list_depositos():
    """Listar todos los depósitos (retorna JSON)"""
    try:
        depositoDao = DepositoDao()
        depositos = depositoDao.get_all_depositos()
        
        return jsonify({
            'success': True,
            'data': depositos
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al cargar los depósitos: {str(e)}'
        }), 500

@deposito_mod.route('/list-sucursales', methods=['GET'])
def list_sucursales():
    """Listar sucursales activas para el Select2 (retorna JSON)"""
    try:
        sucursalDao = SucursalDao()
        sucursales_raw = sucursalDao.get_all_sucursales()
        
        sucursales = []
        if sucursales_raw:
            for s in sucursales_raw:
                # s[0]=id_sucursal, s[2]=nombre_sucursal, s[7]=activo
                if s[7]:  # Solo sucursales activas
                    sucursales.append({
                        'id': s[0],
                        'text': s[2]  # nombre_sucursal
                    })
        
        return jsonify({
            'success': True,
            'data': sucursales
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al cargar sucursales: {str(e)}'
        }), 500

@deposito_mod.route('/get-deposito/<int:id>', methods=['GET'])
def get_deposito_by_id(id):
    """Obtener depósito por ID (retorna JSON)"""
    try:
        depositoDao = DepositoDao()
        deposito = depositoDao.get_deposito_by_id(id)
        
        if deposito:
            return jsonify({
                'success': True,
                'data': deposito
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Depósito no encontrado'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener el depósito: {str(e)}'
        }), 500

@deposito_mod.route('/save-deposito', methods=['POST'])
def save_deposito():
    """Guardar depósito (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_deposito = data.get('id_deposito')
        descripcion = data.get('descripcion', '').strip()
        limite_fisico_insumo = data.get('limite_fisico_insumo', '').strip()
        sucursal_id = data.get('sucursal_id')
        
        # Validaciones backend
        if not descripcion:
            return jsonify({
                'success': False,
                'message': 'La descripción es obligatoria'
            }), 400
        
        if len(descripcion) < 3:
            return jsonify({
                'success': False,
                'message': 'La descripción debe tener al menos 3 caracteres'
            }), 400
        
        if len(descripcion) > 60:
            return jsonify({
                'success': False,
                'message': 'La descripción no puede superar los 60 caracteres'
            }), 400
        
        if not sucursal_id:
            return jsonify({
                'success': False,
                'message': 'Debe seleccionar una sucursal'
            }), 400
        
        depositoDao = DepositoDao()
        
        # Verificar duplicados
        if depositoDao.existeDescripcion(descripcion, id_deposito):
            return jsonify({
                'success': False,
                'message': 'Ya existe un depósito con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_deposito:
            # Actualizar
            resultado = depositoDao.actualizar_deposito(
                id_deposito, 
                descripcion, 
                limite_fisico_insumo, 
                sucursal_id
            )
            
            if resultado.get('success'):
                return jsonify({
                    'success': True,
                    'message': 'Depósito actualizado exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': resultado.get('error', 'Error al actualizar el depósito')
                }), 500
        else:
            # Insertar
            resultado = depositoDao.insertar_deposito(
                descripcion, 
                limite_fisico_insumo, 
                sucursal_id
            )
            
            if resultado.get('success'):
                return jsonify({
                    'success': True,
                    'message': 'Depósito agregado exitosamente',
                    'id': resultado.get('id_deposito')
                })
            else:
                return jsonify({
                    'success': False,
                    'message': resultado.get('error', 'Error al agregar el depósito')
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@deposito_mod.route('/cambiar-estado-deposito/<int:id>', methods=['POST'])
def cambiar_estado_deposito(id):
    """Cambiar estado del depósito (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        depositoDao = DepositoDao()
        
        # Verificar si existe
        deposito = depositoDao.get_deposito_by_id(id)
        if not deposito:
            return jsonify({
                'success': False,
                'message': 'El depósito no existe'
            }), 404
        
        # Cambiar estado
        cambiado = depositoDao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activado' if nuevo_estado else 'inactivado'
            return jsonify({
                'success': True,
                'message': f'Depósito {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado del depósito'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500