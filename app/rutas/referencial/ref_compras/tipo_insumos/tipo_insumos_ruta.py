from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.TipoInsumoDao import TipoInsumoDao

tipo_insumo_mod = Blueprint('tipoinsumod', __name__, template_folder='templates')

@tipo_insumo_mod.route('/index-tipo-insumos')
def index_tipo_insumo():
    """Página principal - Solo renderiza el template"""
    segment = get_segment(request)
    return render_template('index-tipo-insumos.html', segment=segment)



@tipo_insumo_mod.route('/list-tipo-insumos', methods=['GET'])
def list_tipo_insumos():
    """Listar todos los tipos de insumo (retorna JSON)"""
    try:
        tipoinsumoDao = TipoInsumoDao()
        lista_tipo_insu = tipoinsumoDao.getTipoInsumos()
        
        resultado = []
        if lista_tipo_insu:
            for item in lista_tipo_insu:
                resultado.append({
                    'id_tipo_insumo': item[0],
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
            'message': f'Error al cargar los tipos de insumos: {str(e)}'
        }), 500

@tipo_insumo_mod.route('/get-tipo-insumo/<int:id>', methods=['GET'])
def get_tipo_insumo_by_id(id):
    """Obtener tipo de insumo por ID (retorna JSON)"""
    try:
        tipoinsumoDao = TipoInsumoDao()
        tipo_insumo = tipoinsumoDao.getTipoInsumoById(id)
        
        if tipo_insumo:
            return jsonify({
                'success': True,
                'data': {
                    'id_tipo_insumo': tipo_insumo[0],
                    'descripcion': tipo_insumo[1],
                    'abreviatura': tipo_insumo[2]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Tipo de insumo no encontrado'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener el tipo de insumo: {str(e)}'
        }), 500

@tipo_insumo_mod.route('/save-tipo-insumo', methods=['POST'])
def save_tipo_insumo():
    """Guardar tipo de insumo (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_tipo_insumo = data.get('id_tipo_insumo')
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
        
        if len(abreviatura) < 2:
            return jsonify({
                'success': False,
                'message': 'La abreviatura debe tener al menos 2 caracteres'
            }), 400
        
        if len(abreviatura) > 10:
            return jsonify({
                'success': False,
                'message': 'La abreviatura no puede superar los 10 caracteres'
            }), 400
        
        tipoinsumoDao = TipoInsumoDao()
        
        # Verificar duplicados
        if tipoinsumoDao.existeDescripcion(descripcion, id_tipo_insumo):
            return jsonify({
                'success': False,
                'message': 'Ya existe un tipo de insumo con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_tipo_insumo:
            # Actualizar
            actualizado = tipoinsumoDao.updateTipoInsumo(id_tipo_insumo, descripcion, abreviatura)
            if actualizado:
                return jsonify({
                    'success': True,
                    'message': 'Tipo de insumo actualizado exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar el tipo de insumo'
                }), 500
        else:
            # Insertar
            id_insertado = tipoinsumoDao.insertTipoInsumo(descripcion, abreviatura)
            if id_insertado:
                return jsonify({
                    'success': True,
                    'message': 'Tipo de insumo agregado exitosamente',
                    'id': id_insertado
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al agregar el tipo de insumo'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@tipo_insumo_mod.route('/cambiar-estado-tipo-insumo/<int:id>', methods=['POST'])
def cambiar_estado_tipo_insumo(id):
    """Cambiar estado del tipo de insumo (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        tipoinsumoDao = TipoInsumoDao()
        
        # Verificar si existe
        tipo_insumo = tipoinsumoDao.getTipoInsumoById(id)
        if not tipo_insumo:
            return jsonify({
                'success': False,
                'message': 'El tipo de insumo no existe'
            }), 404
        
        # Cambiar estado
        cambiado = tipoinsumoDao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activado' if nuevo_estado else 'inactivado'
            return jsonify({
                'success': True,
                'message': f'Tipo de insumo {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado del tipo de insumo'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500
