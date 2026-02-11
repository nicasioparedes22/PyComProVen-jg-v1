from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_compras.MarcaDao import MarcaDao

marca_mod = Blueprint('marcamod', __name__, template_folder='templates')

@marca_mod.route('/index-marcas')
def index_marcas():
    """Página principal - Solo renderiza el template"""
    segment = get_segment(request)
    return render_template('index-marcas.html', segment=segment)

@marca_mod.route('/list-marcas', methods=['GET'])
def list_marcas():
    """Listar todas las marcas (retorna JSON)"""
    try:
        marDao = MarcaDao()
        lista_marca = marDao.getMarcas()
        
        resultado = []
        if lista_marca:
            for item in lista_marca:
                resultado.append({
                    'id_marca': item[0],
                    'descripcion': item[1],
                    'estado': item[2] if len(item) > 2 else True
                })
        
        return jsonify({
            'success': True,
            'data': resultado
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al cargar las marcas: {str(e)}'
        }), 500

@marca_mod.route('/get-marca/<int:id>', methods=['GET'])
def get_marca_by_id(id):
    """Obtener marca por ID (retorna JSON)"""
    try:
        marDao = MarcaDao()
        marca = marDao.getMarcaById(id)
        
        if marca:
            return jsonify({
                'success': True,
                'data': {
                    'id_marca': marca[0],
                    'descripcion': marca[1]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Marca no encontrada'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener la marca: {str(e)}'
        }), 500

@marca_mod.route('/save-marca', methods=['POST'])
def save_marca():
    """Guardar marca (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_marca = data.get('id_marca')
        descripcion = data.get('descripcion', '').strip()
        
        # Validaciones backend
        if not descripcion:
            return jsonify({
                'success': False,
                'message': 'La descripción es obligatoria'
            }), 400
        
        if len(descripcion) < 2:
            return jsonify({
                'success': False,
                'message': 'La descripción debe tener al menos 2 caracteres'
            }), 400
        
        if len(descripcion) > 100:
            return jsonify({
                'success': False,
                'message': 'La descripción no puede superar los 100 caracteres'
            }), 400
        
        marDao = MarcaDao()
        
        # Verificar duplicados
        if marDao.existeDescripcion(descripcion, id_marca):
            return jsonify({
                'success': False,
                'message': 'Ya existe una marca con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_marca:
            # Actualizar
            actualizado = marDao.updateMarca(id_marca, descripcion)
            if actualizado:
                return jsonify({
                    'success': True,
                    'message': 'Marca actualizada exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar la marca'
                }), 500
        else:
            # Insertar
            id_insertado = marDao.insertMarca(descripcion)
            if id_insertado:
                return jsonify({
                    'success': True,
                    'message': 'Marca agregada exitosamente',
                    'id': id_insertado
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al agregar la marca'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@marca_mod.route('/cambiar-estado-marca/<int:id>', methods=['POST'])
def cambiar_estado_marca(id):
    """Cambiar estado de la marca (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        marDao = MarcaDao()
        
        # Verificar si existe
        marca = marDao.getMarcaById(id)
        if not marca:
            return jsonify({
                'success': False,
                'message': 'La marca no existe'
            }), 404
        
        # Cambiar estado
        cambiado = marDao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activada' if nuevo_estado else 'inactivada'
            return jsonify({
                'success': True,
                'message': f'Marca {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado de la marca'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500