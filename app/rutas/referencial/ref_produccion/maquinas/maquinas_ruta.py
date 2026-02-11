from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_produccion.prod_maquinas_dao import ProMaquinasDao
from decimal import Decimal

# ===================================================================
# FUNCIÓN HELPER PARA CONVERTIR DECIMALS A FLOAT
# ===================================================================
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

maquinas_mod = Blueprint('maquinasmod', __name__, template_folder='templates')

# ===================================================================
# RUTA PRINCIPAL - Renderiza el template
# ===================================================================
@maquinas_mod.route('/index-maquinas')
def index_maquinas():
    segmento = get_segment(request)
    return render_template(
        'index-maquinas.html',
        segmento=segmento,
        page_title='Máquinas de Producción'
    )

# ===================================================================
# ENDPOINT 1: Listar todas las máquinas (JSON)
# ===================================================================
@maquinas_mod.route('/list-maquinas', methods=['GET'])
def list_maquinas():
    try:
        dao = ProMaquinasDao()
        maquinas = dao.getAllMaquinas()
        
        # ✅ CONVERTIR DECIMALS ANTES DE RETORNAR
        maquinas_convertidas = convert_decimal_to_float(maquinas)
        
        return jsonify({
            'success': True,
            'data': maquinas_convertidas
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al listar máquinas: {str(e)}'
        }), 500

# ===================================================================
# ENDPOINT 2: Obtener una máquina por ID (JSON)
# ===================================================================
@maquinas_mod.route('/get-maquina/<int:id>', methods=['GET'])
def get_maquina(id):
    try:
        dao = ProMaquinasDao()
        maquina = dao.getMaquinaById(id)
        
        if maquina:
            # ✅ CONVERTIR DECIMALS ANTES DE RETORNAR
            maquina_convertida = convert_decimal_to_float(maquina)
            
            return jsonify({
                'success': True,
                'data': maquina_convertida
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Máquina no encontrada'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener máquina: {str(e)}'
        }), 500

# ===================================================================
# ENDPOINT 3: Guardar máquina (Insert/Update)
# ===================================================================
@maquinas_mod.route('/save-maquina', methods=['POST'])
def save_maquina():
    try:
        dao = ProMaquinasDao()
        
        # Capturar datos del formulario
        id_maquina = request.form.get('id')
        codigo = request.form.get('codigo', '').strip().upper()
        nombre = request.form.get('nombre', '').strip()
        tipo = request.form.get('tipo', '').strip()
        capacidad_lote = request.form.get('capacidad_lote', '').replace('.', '')
        unidad_capacidad = request.form.get('unidad_capacidad', 'Litros').strip()
        tiempo_por_lote_min = request.form.get('tiempo_por_lote_min', '')
        tiempo_setup_min = request.form.get('tiempo_setup_min', '5')
        rendimiento_por_hora = request.form.get('rendimiento_por_hora', '0')
        consumo_energia_kw = request.form.get('consumo_energia_kw', '0')
        costo_operativo_hora = request.form.get('costo_operativo_hora', '0')
        ubicacion = request.form.get('ubicacion', '').strip()
        estado = request.form.get('estado', 'Operativa').strip()
        
        # ============================================
        # VALIDACIONES BACKEND
        # ============================================
        errores = []
        
        # Validar código
        if not codigo or len(codigo) < 2 or len(codigo) > 20:
            errores.append('El código debe tener entre 2 y 20 caracteres')
        
        # Validar nombre
        if not nombre or len(nombre) < 3 or len(nombre) > 100:
            errores.append('El nombre debe tener entre 3 y 100 caracteres')
        
        # Validar tipo
        if not tipo:
            errores.append('El tipo es obligatorio')
        
        # Validar capacidad_lote
        try:
            capacidad_lote_num = float(capacidad_lote)
            if capacidad_lote_num <= 0:
                errores.append('La capacidad debe ser mayor a 0')
        except (ValueError, TypeError):
            errores.append('La capacidad debe ser un número válido')
        
        # Validar tiempo_por_lote_min
        try:
            tiempo_por_lote_num = float(tiempo_por_lote_min)
            if tiempo_por_lote_num <= 0:
                errores.append('El tiempo por lote debe ser mayor a 0')
        except (ValueError, TypeError):
            errores.append('El tiempo por lote debe ser un número válido')
        
        # Validar código duplicado
        if id_maquina:
            codigo_existe = dao.existeCodigo(codigo, int(id_maquina))
        else:
            codigo_existe = dao.existeCodigo(codigo)
        
        if codigo_existe:
            errores.append(f'El código "{codigo}" ya existe')
        
        # Si hay errores, retornar
        if errores:
            return jsonify({
                'success': False,
                'message': '; '.join(errores)
            }), 400
        
        # ============================================
        # PREPARAR DATOS
        # ============================================
        data = {
            'codigo': codigo,
            'nombre': nombre,
            'tipo': tipo,
            'capacidad_lote': capacidad_lote_num,
            'unidad_capacidad': unidad_capacidad,
            'tiempo_por_lote_min': tiempo_por_lote_num,
            'tiempo_setup_min': float(tiempo_setup_min) if tiempo_setup_min else 5,
            'rendimiento_por_hora': float(rendimiento_por_hora) if rendimiento_por_hora else 0,
            'consumo_energia_kw': float(consumo_energia_kw) if consumo_energia_kw else 0,
            'costo_operativo_hora': float(costo_operativo_hora) if costo_operativo_hora else 0,
            'ubicacion': ubicacion,
            'estado': estado
        }
        
        # ============================================
        # INSERTAR O ACTUALIZAR
        # ============================================
        if id_maquina:
            # ACTUALIZAR
            resultado = dao.actualizarMaquina(int(id_maquina), data)
            if resultado:
                return jsonify({
                    'success': True,
                    'message': f'Máquina "{nombre}" actualizada correctamente'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al actualizar la máquina'
                }), 500
        else:
            # INSERTAR
            new_id = dao.insertarMaquina(data)
            if new_id:
                return jsonify({
                    'success': True,
                    'message': f'Máquina "{nombre}" creada correctamente',
                    'id': new_id
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Error al crear la máquina'
                }), 500
                
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        }), 500

# ===================================================================
# ENDPOINT 4: Cambiar estado (Activar/Inactivar)
# ===================================================================
@maquinas_mod.route('/cambiar-estado-maquina/<int:id>', methods=['POST'])
def cambiar_estado_maquina(id):
    try:
        dao = ProMaquinasDao()
        
        # Obtener máquina actual
        maquina = dao.getMaquinaById(id)
        if not maquina:
            return jsonify({
                'success': False,
                'message': 'Máquina no encontrada'
            }), 404
        
        # Invertir estado
        nuevo_estado = not maquina['activo']
        
        # Cambiar estado
        resultado = dao.cambiarEstado(id, nuevo_estado)
        
        if resultado:
            estado_texto = 'activada' if nuevo_estado else 'inactivada'
            return jsonify({
                'success': True,
                'message': f'Máquina {estado_texto} correctamente',
                'nuevo_estado': nuevo_estado
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Error al cambiar estado'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        }), 500