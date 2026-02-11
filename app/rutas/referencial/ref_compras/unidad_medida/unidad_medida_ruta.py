from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_compras.UnidadMedidaDao import UnidadMedidaDao

unidadmod = Blueprint('unidadmod', __name__, template_folder='templates')

@unidadmod.route('/index-unidad-medida')
def index_unidad_medida():
    """Página principal - Solo renderiza el template"""
    segment = get_segment(request)
    return render_template('index-unidad-medida.html', segment=segment)

@unidadmod.route('/list-unidades-medida', methods=['GET'])
def list_unidades_medida():
    """Listar todas las unidades de medida (retorna JSON)"""
    try:
        unidadmedida_dao = UnidadMedidaDao()
        lista_unidad = unidadmedida_dao.getUnidadesMedidas()
        
        resultado = []
        if lista_unidad:
            for item in lista_unidad:
                resultado.append({
                    'id_unidad_medida': item[0],
                    'descripcion': item[1],
                    'abreviatura': item[2],
                    'estado': item[3] if len(item) > 3 else True
                })
        
        return jsonify({
            'success': True,
            'data': resultado
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al cargar las unidades de medida: {str(e)}'
        }), 500

@unidadmod.route('/get-unidad-medida/<int:id>', methods=['GET'])
def get_unidad_medida_by_id(id):
    """Obtener unidad de medida por ID (retorna JSON)"""
    try:
        unidadmedida_dao = UnidadMedidaDao()
        unidad_medida = unidadmedida_dao.getUnidadMedidaById(id)
        
        if unidad_medida:
            return jsonify({
                'success': True,
                'data': {
                    'id_unidad_medida': unidad_medida[0],
                    'descripcion': unidad_medida[1],
                    'abreviatura': unidad_medida[2]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Unidad de medida no encontrada'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener la unidad de medida: {str(e)}'
        }), 500

@unidadmod.route('/save-unidad-medida', methods=['POST'])
def save_unidad_medida():
    """Guardar unidad de medida (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_unidad_medida = data.get('id_unidad_medida')
        descripcion = data.get('descripcion', '').strip()
        abreviatura = data.get('abreviatura', '').strip()
        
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
        
        if not abreviatura:
            return jsonify({
                'success': False,
                'message': 'La abreviatura es obligatoria'
            }), 400
        
        if len(abreviatura) < 1:
            return jsonify({
                'success': False,
                'message': 'La abreviatura debe tener al menos 1 caracter'
            }), 400
        
        if len(abreviatura) > 10:
            return jsonify({
                'success': False,
                'message': 'La abreviatura no puede superar los 10 caracteres'
            }), 400
        
        unidadmedida_dao = UnidadMedidaDao()
        
        # Verificar duplicados
        if unidadmedida_dao.existeDescripcion(descripcion, id_unidad_medida):
            return jsonify({
                'success': False,
                'message': 'Ya existe una unidad de medida con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_unidad_medida:
            # Actualizar
            actualizado = unidadmedida_dao.updateUnidadMedida(id_unidad_medida, descripcion, abreviatura)
            if actualizado:
                return jsonify({
                    'success': True,
                    'message': 'Unidad de medida actualizada exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar la unidad de medida'
                }), 500
        else:
            # Insertar
            id_insertado = unidadmedida_dao.insertUnidadMedida(descripcion, abreviatura)
            if id_insertado:
                return jsonify({
                    'success': True,
                    'message': 'Unidad de medida agregada exitosamente',
                    'id': id_insertado
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al agregar la unidad de medida'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@unidadmod.route('/cambiar-estado-unidad-medida/<int:id>', methods=['POST'])
def cambiar_estado_unidad_medida(id):
    """Cambiar estado de la unidad de medida (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        unidadmedida_dao = UnidadMedidaDao()
        
        # Verificar si existe
        unidad_medida = unidadmedida_dao.getUnidadMedidaById(id)
        if not unidad_medida:
            return jsonify({
                'success': False,
                'message': 'La unidad de medida no existe'
            }), 404
        
        # Cambiar estado
        cambiado = unidadmedida_dao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activada' if nuevo_estado else 'inactivada'
            return jsonify({
                'success': True,
                'message': f'Unidad de medida {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado de la unidad de medida'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500