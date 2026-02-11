from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_produccion.versiones_dao import VersionesDao

versiones_mod = Blueprint('versionesmod', __name__, template_folder='templates')

@versiones_mod.route('/index-versiones-formula')
def index_versiones_formula():
    """Página principal - Solo renderiza el template"""
    segment = get_segment(request)
    return render_template('index-versiones-formula.html', segment=segment)

@versiones_mod.route('/list-versiones-formula', methods=['GET'])
def list_versiones_formula():
    """Listar todas las versiones de fórmula (retorna JSON)"""
    try:
        versionesDao = VersionesDao()
        versiones = versionesDao.getVersionesFormula()
        
        return jsonify({
            'success': True,
            'data': versiones
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al cargar las versiones: {str(e)}'
        }), 500

@versiones_mod.route('/get-version-formula/<int:id>', methods=['GET'])
def get_version_formula_by_id(id):
    """Obtener versión por ID (retorna JSON)"""
    try:
        versionesDao = VersionesDao()
        version = versionesDao.getVersionById(id)
        
        if version:
            return jsonify({
                'success': True,
                'data': {
                    'id_version': version[0],
                    'descripcion': version[1]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Versión no encontrada'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener la versión: {str(e)}'
        }), 500

@versiones_mod.route('/save-version-formula', methods=['POST'])
def save_version_formula():
    """Guardar versión (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_version = data.get('id_version')
        descripcion = data.get('descripcion', '').strip()
        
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
        
        if len(descripcion) > 100:
            return jsonify({
                'success': False,
                'message': 'La descripción no puede superar los 100 caracteres'
            }), 400
        
        versionesDao = VersionesDao()
        
        # Verificar duplicados
        if versionesDao.existeDescripcion(descripcion, id_version):
            return jsonify({
                'success': False,
                'message': 'Ya existe una versión con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_version:
            # Actualizar
            actualizado = versionesDao.updateVersion(id_version, descripcion)
            if actualizado:
                return jsonify({
                    'success': True,
                    'message': 'Versión actualizada exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar la versión'
                }), 500
        else:
            # Insertar
            id_insertado = versionesDao.insertVersion(descripcion)
            if id_insertado:
                return jsonify({
                    'success': True,
                    'message': 'Versión agregada exitosamente',
                    'id': id_insertado
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al agregar la versión'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@versiones_mod.route('/cambiar-estado-version-formula/<int:id>', methods=['POST'])
def cambiar_estado_version_formula(id):
    """Cambiar estado de la versión (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        versionesDao = VersionesDao()
        
        # Verificar si existe
        version = versionesDao.getVersionById(id)
        if not version:
            return jsonify({
                'success': False,
                'message': 'La versión no existe'
            }), 404
        
        # Cambiar estado
        cambiado = versionesDao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activada' if nuevo_estado else 'inactivada'
            return jsonify({
                'success': True,
                'message': f'Versión {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado de la versión'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500