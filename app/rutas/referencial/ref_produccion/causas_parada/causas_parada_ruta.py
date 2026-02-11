from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_produccion.prod_causas_parada_dao import ProdCausasParadaDao
from decimal import Decimal

# FUNCIÓN HELPER PARA CONVERTIR DECIMALS A FLOAT
def convert_decimal_to_float(obj):
    """Convierte recursivamente objetos Decimal a float para serialización JSON"""
    if isinstance(obj, list):
        return [convert_decimal_to_float(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: convert_decimal_to_float(value) for key, value in obj.items()}
    elif isinstance(obj, Decimal):
        return float(obj)
    else:
        return obj

# Crear Blueprint
causas_parada_mod = Blueprint(
    'causas_parada_mod',
    __name__,
    template_folder='templates'
)

# ================================================================
# RUTA: PÁGINA PRINCIPAL
# ================================================================
@causas_parada_mod.route('/index-causas-parada', methods=['GET'])
def index_causas_parada():
    """
    Página principal del ABM de Causas de Parada
    """
    segmento = get_segment(request)
    page_title = "Gestión de Causas de Parada"
    
    return render_template(
        'index-causas-parada.html',
        segmento=segmento,
        page_title=page_title
    )

# ================================================================
# RUTA: LISTAR CAUSAS (JSON para DataTable)
# ================================================================
@causas_parada_mod.route('/list-causas-parada', methods=['GET'])
def list_causas_parada():
    """
    Retorna todas las causas de parada en formato JSON para DataTable
    """
    try:
        causas_dao = ProdCausasParadaDao()
        causas = causas_dao.getAllCausasParada()
        
        # Convertir decimals a float
        causas_convertidas = convert_decimal_to_float(causas)
        
        return jsonify({
            'success': True,
            'data': causas_convertidas
        })
    except Exception as e:
        print(f"Error en list_causas_parada: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e),
            'data': []
        })

# ================================================================
# RUTA: OBTENER CAUSA POR ID
# ================================================================
@causas_parada_mod.route('/get-causa-parada/<int:id>', methods=['GET'])
def get_causa_parada(id):
    """
    Obtiene una causa de parada específica por ID
    """
    try:
        causas_dao = ProdCausasParadaDao()
        causa = causas_dao.getCausaParadaById(id)
        
        if causa:
            # Convertir decimals a float
            causa_convertida = convert_decimal_to_float(causa)
            
            return jsonify({
                'success': True,
                'data': causa_convertida
            })
        else:
            return jsonify({
                'success': False,
                'message': f'No se encontró causa de parada con ID {id}'
            })
    except Exception as e:
        print(f"Error en get_causa_parada: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        })

# ================================================================
# RUTA: GUARDAR CAUSA (Crear o Editar)
# ================================================================
@causas_parada_mod.route('/save-causa-parada', methods=['POST'])
def save_causa_parada():
    """
    Guarda una causa de parada (nueva o editada)
    """
    try:
        causas_dao = ProdCausasParadaDao()
        
        # Obtener datos del formulario
        causa_id = request.form.get('id')
        codigo = request.form.get('codigo', '').strip().upper()
        descripcion = request.form.get('descripcion', '').strip()
        tipo = request.form.get('tipo', '').strip()
        
        # Validaciones
        if not codigo or not descripcion or not tipo:
            return jsonify({
                'success': False,
                'message': 'Código, Descripción y Tipo son obligatorios'
            })
        
        # Validar duplicados
        if causa_id:  # EDITAR
            if causas_dao.existeCodigo(codigo, int(causa_id)):
                return jsonify({
                    'success': False,
                    'message': f'El código {codigo} ya existe en otra causa de parada'
                })
        else:  # AGREGAR
            if causas_dao.existeCodigo(codigo):
                return jsonify({
                    'success': False,
                    'message': f'El código {codigo} ya existe'
                })
        
        # Preparar datos
        data = {
            'codigo': codigo,
            'descripcion': descripcion,
            'tipo': tipo
        }
        
        # Guardar
        if causa_id:  # EDITAR
            data['activo'] = True  # Mantener activo al editar
            resultado = causas_dao.actualizarCausaParada(int(causa_id), data)
            mensaje = 'Causa de parada actualizada correctamente' if resultado else 'Error al actualizar'
        else:  # AGREGAR
            resultado = causas_dao.insertarCausaParada(data)
            mensaje = 'Causa de parada creada correctamente' if resultado else 'Error al crear'
        
        return jsonify({
            'success': bool(resultado),
            'message': mensaje
        })
        
    except Exception as e:
        print(f"Error en save_causa_parada: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        })

# ================================================================
# RUTA: CAMBIAR ESTADO (Activar/Desactivar)
# ================================================================
@causas_parada_mod.route('/cambiar-estado-causa-parada/<int:id>', methods=['POST'])
def cambiar_estado_causa_parada(id):
    """
    Cambia el estado activo/inactivo de una causa de parada
    """
    try:
        causas_dao = ProdCausasParadaDao()
        
        # Obtener causa actual
        causa = causas_dao.getCausaParadaById(id)
        
        if not causa:
            return jsonify({
                'success': False,
                'message': f'No se encontró causa de parada con ID {id}'
            })
        
        # Cambiar estado
        nuevo_estado = not causa['activo']
        resultado = causas_dao.cambiarEstado(id, nuevo_estado)
        
        accion = 'activada' if nuevo_estado else 'desactivada'
        mensaje = f'Causa de parada {accion} correctamente' if resultado else f'Error al cambiar estado'
        
        return jsonify({
            'success': bool(resultado),
            'message': mensaje
        })
        
    except Exception as e:
        print(f"Error en cambiar_estado_causa_parada: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        })