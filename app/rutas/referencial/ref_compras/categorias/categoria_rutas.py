from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_compras.CategoriaDao import CategoriaDao

categoria_mod = Blueprint('categomod', __name__, template_folder='templates')

@categoria_mod.route('/index-categorias')
def index_categorias():
    """Página principal - Solo renderiza el template"""
    segme = get_segment(request)
    return render_template('index-categorias.html', segment=segme)

@categoria_mod.route('/list-categorias', methods=['GET'])
def list_categorias():
    """Listar todas las categorías (retorna JSON)"""
    try:
        cateDao = CategoriaDao()
        lista_categoria = cateDao.getCategorias()
        
        resultado = []
        if lista_categoria:
            for item in lista_categoria:
                resultado.append({
                    'id_categoria': item[0],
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
            'message': f'Error al cargar las categorías: {str(e)}'
        }), 500

@categoria_mod.route('/get-categoria/<int:id>', methods=['GET'])
def get_categoria_by_id(id):
    """Obtener categoría por ID (retorna JSON)"""
    try:
        cateDao = CategoriaDao()
        categoria = cateDao.getCategoriaById(id)
        
        if categoria:
            return jsonify({
                'success': True,
                'data': {
                    'id_categoria': categoria[0],
                    'descripcion': categoria[1],
                    'abreviatura': categoria[2]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Categoría no encontrada'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener la categoría: {str(e)}'
        }), 500

@categoria_mod.route('/save-categoria', methods=['POST'])
def save_categoria():
    """Guardar categoría (insertar o actualizar)"""
    try:
        data = request.get_json()
        id_categoria = data.get('id_categoria')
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
        
        cateDao = CategoriaDao()
        
        # Verificar duplicados
        if cateDao.existeDescripcion(descripcion, id_categoria):
            return jsonify({
                'success': False,
                'message': 'Ya existe una categoría con esta descripción'
            }), 400
        
        # Insertar o actualizar
        if id_categoria:
            # Actualizar
            actualizado = cateDao.updateCategoria(id_categoria, descripcion, abreviatura)
            if actualizado:
                return jsonify({
                    'success': True,
                    'message': 'Categoría actualizada exitosamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar la categoría'
                }), 500
        else:
            # Insertar
            id_insertado = cateDao.insertCategoria(descripcion, abreviatura)
            if id_insertado:
                return jsonify({
                    'success': True,
                    'message': 'Categoría agregada exitosamente',
                    'id': id_insertado
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al agregar la categoría'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500

@categoria_mod.route('/cambiar-estado-categoria/<int:id>', methods=['POST'])
def cambiar_estado_categoria(id):
    """Cambiar estado de la categoría (activar/inactivar)"""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado', False)
        
        cateDao = CategoriaDao()
        
        # Verificar si existe
        categoria = cateDao.getCategoriaById(id)
        if not categoria:
            return jsonify({
                'success': False,
                'message': 'La categoría no existe'
            }), 404
        
        # Cambiar estado
        cambiado = cateDao.cambiarEstado(id, nuevo_estado)
        
        if cambiado:
            estado_texto = 'activada' if nuevo_estado else 'inactivada'
            return jsonify({
                'success': True,
                'message': f'Categoría {estado_texto} exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar el estado de la categoría'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al procesar la solicitud: {str(e)}'
        }), 500