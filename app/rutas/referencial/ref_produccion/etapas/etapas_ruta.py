from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_produccion.prod_etapas_base_dao import ProEtapasBaseDao
from app.dao.ref_produccion.prod_maquinas_dao import ProMaquinasDao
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
etapasmod = Blueprint(
    'etapasmod',
    __name__,
    template_folder='templates'
)

# ================================================================
# RUTA: PÁGINA PRINCIPAL
# ================================================================
@etapasmod.route('/index-etapas', methods=['GET'])
def index_etapas():
    """
    Página principal del ABM de Etapas Base
    """
    segmento = get_segment(request)
    page_title = "Gestión de Etapas Base"
    
    return render_template(
        'index-etapas.html',
        segmento=segmento,
        page_title=page_title
    )

# ================================================================
# RUTA: LISTAR ETAPAS (JSON para DataTable)
# ================================================================
@etapasmod.route('/list-etapas', methods=['GET'])
def list_etapas():
    """
    Retorna todas las etapas en formato JSON para DataTable
    """
    try:
        etapas_dao = ProEtapasBaseDao()
        etapas = etapas_dao.getAllEtapas()
        
        # Convertir decimals a float
        etapas_convertidas = convert_decimal_to_float(etapas)
        
        return jsonify({
            'success': True,
            'data': etapas_convertidas
        })
    except Exception as e:
        print(f"Error en list_etapas: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e),
            'data': []
        })

# ================================================================
# RUTA: OBTENER ETAPA POR ID
# ================================================================
@etapasmod.route('/get-etapa/<int:id>', methods=['GET'])
def get_etapa(id):
    """
    Obtiene una etapa específica por ID
    """
    try:
        etapas_dao = ProEtapasBaseDao()
        etapa = etapas_dao.getEtapaById(id)
        
        if etapa:
            # Convertir decimals a float
            etapa_convertida = convert_decimal_to_float(etapa)
            
            return jsonify({
                'success': True,
                'data': etapa_convertida
            })
        else:
            return jsonify({
                'success': False,
                'message': f'No se encontró etapa con ID {id}'
            })
    except Exception as e:
        print(f"Error en get_etapa: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        })

# ================================================================
# RUTA: GUARDAR ETAPA (Crear o Editar)
# ================================================================
@etapasmod.route('/save-etapa', methods=['POST'])
def save_etapa():
    """
    Guarda una etapa (nueva o editada)
    """
    try:
        etapas_dao = ProEtapasBaseDao()
        
        # Obtener datos del formulario
        etapa_id = request.form.get('id')
        codigo = request.form.get('codigo', '').strip().upper()
        nombre = request.form.get('nombre', '').strip()
        descripcion = request.form.get('descripcion', '').strip()
        maquina_sugerida_id = request.form.get('maquina_sugerida_id', '').strip()
        
        # Validaciones
        if not codigo or not nombre:
            return jsonify({
                'success': False,
                'message': 'Código y Nombre son obligatorios'
            })
        
        # Convertir maquina_sugerida_id a None si está vacío
        if maquina_sugerida_id == '' or maquina_sugerida_id == 'null':
            maquina_sugerida_id = None
        else:
            try:
                maquina_sugerida_id = int(maquina_sugerida_id)
            except (ValueError, TypeError):
                maquina_sugerida_id = None
        
        # Validar duplicados
        if etapa_id:  # EDITAR
            if etapas_dao.existeCodigo(codigo, int(etapa_id)):
                return jsonify({
                    'success': False,
                    'message': f'El código {codigo} ya existe en otra etapa'
                })
        else:  # AGREGAR
            if etapas_dao.existeCodigo(codigo):
                return jsonify({
                    'success': False,
                    'message': f'El código {codigo} ya existe'
                })
        
        # Preparar datos
        data = {
            'codigo': codigo,
            'nombre': nombre,
            'descripcion': descripcion,
            'maquina_sugerida_id': maquina_sugerida_id
        }
        
        # Guardar
        if etapa_id:  # EDITAR
            resultado = etapas_dao.actualizarEtapa(int(etapa_id), data)
            mensaje = 'Etapa actualizada correctamente' if resultado else 'Error al actualizar etapa'
        else:  # AGREGAR
            resultado = etapas_dao.insertarEtapa(data)
            mensaje = 'Etapa creada correctamente' if resultado else 'Error al crear etapa'
        
        return jsonify({
            'success': bool(resultado),
            'message': mensaje
        })
        
    except Exception as e:
        print(f"Error en save_etapa: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        })

# ================================================================
# RUTA: CAMBIAR ESTADO (Activar/Desactivar)
# ================================================================
@etapasmod.route('/cambiar-estado-etapa/<int:id>', methods=['POST'])
def cambiar_estado_etapa(id):
    """
    Cambia el estado activo/inactivo de una etapa
    """
    try:
        etapas_dao = ProEtapasBaseDao()
        
        # Obtener etapa actual
        etapa = etapas_dao.getEtapaById(id)
        
        if not etapa:
            return jsonify({
                'success': False,
                'message': f'No se encontró etapa con ID {id}'
            })
        
        # Cambiar estado
        nuevo_estado = not etapa['activo']
        resultado = etapas_dao.cambiarEstado(id, nuevo_estado)
        
        accion = 'activada' if nuevo_estado else 'desactivada'
        mensaje = f'Etapa {accion} correctamente' if resultado else f'Error al cambiar estado'
        
        return jsonify({
            'success': bool(resultado),
            'message': mensaje
        })
        
    except Exception as e:
        print(f"Error en cambiar_estado_etapa: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        })

# ================================================================
# RUTA: OBTENER MÁQUINAS PARA SELECT (opcional)
# ================================================================
@etapasmod.route('/get-maquinas-select', methods=['GET'])
def get_maquinas_select():
    """
    Retorna máquinas activas para poblar el select
    """
    try:
        maquinas_dao = ProMaquinasDao()
        maquinas = maquinas_dao.getMaquinasForSelect()
        
        return jsonify({
            'success': True,
            'data': maquinas
        })
    except Exception as e:
        print(f"Error en get_maquinas_select: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e),
            'data': []
        })