from flask import Blueprint, session, render_template, request, jsonify
from app.router import get_segment 
from app.dao.compras.nota_credito_debito_dao import NotaCreditoDebitoDao
from app.rutas.referencial.sistema.complementos.fechas import fecha_hora_actual_gmt
import re

# Blueprint unificado para NC y ND
compra_nc_nd_rutas = Blueprint("compra_nc_nd_rutas", __name__, template_folder="templates")

# ══════════════════════════════════════════════════════════════════════════
# CONSTANTES - MAPEO DE ESTADOS
# ══════════════════════════════════════════════════════════════════════════

# ⚠️ IMPORTANTE: Ajustar estos IDs según tu tabla 'estados' en PostgreSQL
MAPEO_ESTADOS = {
    'VIGENTE': 15,    # Cambiar al ID de 'GENERADO' o 'VIGENTE' en tu BD
    'ANULADA': 14,   # Cambiar al ID de 'ANULADO' en tu BD
}

# ══════════════════════════════════════════════════════════════════════════
# VISTAS
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route("index-compra-nc-nd")
def index_compra_nc_nd():
    """Vista para registrar NC/ND"""
    segmento = get_segment(request)
    page_title = "Registrar Nota de Crédito / Débito"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)
    
    return render_template('index-compra-nc-nd.html',
                           segment=segmento,
                           current_date=fecha_hora_actual[0],
                           page_title=page_title)


@compra_nc_nd_rutas.route('index-compra-consultar-nc-nd')
def index_compra_consultar_nc_nd():
    """Vista para consultar NC/ND"""
    segmento = get_segment(request)
    page_title = "Consultar Notas de Ajuste (NC/ND)"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)
    
    return render_template('index-compra-consultar-nc-nd.html',
                           segment=segmento,
                           current_date=fecha_hora_actual[0],
                           page_title=page_title)


# ══════════════════════════════════════════════════════════════════════════
# API - LISTADO UNIFICADO
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route('/get_notas_listar')
def get_notas_listar():
    """
    Retorna lista unificada de NC y ND con filtros aplicados.
    Usa el DAO unificado NotaCreditoDebitoDao.
    """
    try:
        # Capturar parámetros del frontend
        tipo = request.args.get('tipo', '').strip().upper()  # 'NC', 'ND' o vacío
        proveedor_id = request.args.get('proveedor_id', '').strip()
        estado_desc = request.args.get('estado', '').strip().upper()
        fecha_desde = request.args.get('fecha_desde', '').strip()
        fecha_hasta = request.args.get('fecha_hasta', '').strip()

        # Logging para debugging
        print(f"[DEBUG] Filtros: tipo={tipo}, prov={proveedor_id}, estado={estado_desc}, desde={fecha_desde}, hasta={fecha_hasta}")

        # Convertir tipo: '' → 'TODOS'
        if not tipo:
            tipo = 'TODOS'

        # Mapear estado de descripción a ID
        estado_id = None
        if estado_desc:
            estado_id = MAPEO_ESTADOS.get(estado_desc)
            if estado_id is None:
                print(f"[WARN] Estado '{estado_desc}' no encontrado en mapeo")
            else:
                print(f"[DEBUG] Estado '{estado_desc}' mapeado a ID: {estado_id}")

        # Convertir proveedor_id a int
        proveedor_id = int(proveedor_id) if proveedor_id else None

        # Instanciar DAO unificado
        dao = NotaCreditoDebitoDao()

        # Obtener notas unificadas
        resultado = dao.get_notas_ajuste(
            tipo=tipo,
            proveedor_id=proveedor_id,
            estado_id=estado_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )

        print(f"[DEBUG] Total registros retornados: {len(resultado)}")

        return jsonify(resultado)

    except Exception as e:
        print(f"[ERROR] get_notas_listar: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# ══════════════════════════════════════════════════════════════════════════
# API - DETALLE
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route('/get_nc_detalle/<int:id_nc>')
def get_nc_detalle(id_nc):
    """Obtiene el detalle completo de una Nota de Crédito"""
    try:
        dao = NotaCreditoDebitoDao()
        detalle = dao.get_detalle_nc(id_nc)
        
        if not detalle:
            return jsonify({"success": False, "message": "Nota de Crédito no encontrada"}), 404
        
        return jsonify({
            "success": True,
            "cabecera": detalle['cabecera'],
            "items": detalle['items']
        })
        
    except Exception as e:
        print(f"[ERROR] get_nc_detalle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500


@compra_nc_nd_rutas.route('/get_nd_detalle/<int:id_nd>')
def get_nd_detalle(id_nd):
    """Obtiene el detalle completo de una Nota de Débito"""
    try:
        dao = NotaCreditoDebitoDao()
        detalle = dao.get_detalle_nd(id_nd)
        
        if not detalle:
            return jsonify({"success": False, "message": "Nota de Débito no encontrada"}), 404
        
        return jsonify({
            "success": True,
            "cabecera": detalle['cabecera'],
            "items": detalle['items']
        })
        
    except Exception as e:
        print(f"[ERROR] get_nd_detalle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500


# ══════════════════════════════════════════════════════════════════════════
# API - ANULACIÓN
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route('/anular_nc', methods=['POST'])
def anular_nc():
    """Anula una Nota de Crédito"""
    try:
        data = request.get_json()
        
        id_nota_credito = data.get('id_nota_credito')
        motivo_anulacion = data.get('motivo_anulacion', '').strip()
        id_usuario = session.get('id_usuario')
        
        # Validaciones
        if not id_nota_credito:
            return jsonify({'success': False, 'message': 'ID de nota no proporcionado'}), 400
        
        if not motivo_anulacion or len(motivo_anulacion) < 10:
            return jsonify({'success': False, 'message': 'El motivo debe tener al menos 10 caracteres'}), 400
        
        if not id_usuario:
            return jsonify({'success': False, 'message': 'Usuario no autenticado'}), 401
        
        # Ejecutar anulación
        dao = NotaCreditoDebitoDao()
        resultado = dao.anular_nota_credito(id_nota_credito, motivo_anulacion, id_usuario)
        
        return jsonify(resultado)
        
    except Exception as e:
        print(f"[ERROR] anular_nc: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Error al anular la nota'}), 500


@compra_nc_nd_rutas.route('/anular_nd', methods=['POST'])
def anular_nd():
    """Anula una Nota de Débito"""
    try:
        data = request.get_json()
        
        id_nota_debito = data.get('id_nota_debito')
        motivo_anulacion = data.get('motivo_anulacion', '').strip()
        id_usuario = session.get('id_usuario')
        
        # Validaciones
        if not id_nota_debito:
            return jsonify({'success': False, 'message': 'ID de nota no proporcionado'}), 400
        
        if not motivo_anulacion or len(motivo_anulacion) < 10:
            return jsonify({'success': False, 'message': 'El motivo debe tener al menos 10 caracteres'}), 400
        
        if not id_usuario:
            return jsonify({'success': False, 'message': 'Usuario no autenticado'}), 401
        
        # Ejecutar anulación
        dao = NotaCreditoDebitoDao()
        resultado = dao.anular_nota_debito(id_nota_debito, motivo_anulacion, id_usuario)
        
        return jsonify(resultado)
        
    except Exception as e:
        print(f"[ERROR] anular_nd: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Error al anular la nota'}), 500


# ══════════════════════════════════════════════════════════════════════════
# API - UTILIDADES
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route('/get_proveedores_con_notas')
def get_proveedores_con_notas():
    """
    Retorna lista de proveedores que tienen NC o ND registradas.
    Para poblar el select de filtro de proveedores.
    """
    try:
        dao = NotaCreditoDebitoDao()
        proveedores = dao.get_proveedores_con_notas()
        
        return jsonify(proveedores)
        
    except Exception as e:
        print(f"[ERROR] get_proveedores_con_notas: {str(e)}")
        # En caso de error, retornar lista vacía
        return jsonify([])


@compra_nc_nd_rutas.route('/get_estadisticas_notas')
def get_estadisticas_notas():
    """
    Retorna estadísticas de NC y ND.
    Útil para dashboards o widgets informativos.
    """
    try:
        fecha_desde = request.args.get('fecha_desde')
        fecha_hasta = request.args.get('fecha_hasta')
        
        dao = NotaCreditoDebitoDao()
        estadisticas = dao.get_estadisticas_notas(fecha_desde, fecha_hasta)
        
        return jsonify(estadisticas)
        
    except Exception as e:
        print(f"[ERROR] get_estadisticas_notas: {str(e)}")
        return jsonify({
            'notas_credito': {'total': 0, 'vigentes': 0, 'anuladas': 0, 'monto_vigente': 0},
            'notas_debito': {'total': 0, 'vigentes': 0, 'anuladas': 0, 'monto_vigente': 0}
        })


# ══════════════════════════════════════════════════════════════════════════
# GUARDADO (Mantener métodos existentes de tus DAOs originales)
# ══════════════════════════════════════════════════════════════════════════

@compra_nc_nd_rutas.route('/guardar_nota_ajuste', methods=['POST'])
def guardar_nota_ajuste():
    """
    Guarda NC o ND según el tipo enviado.
    Este método debería usar los DAOs originales (NotaCreditoDao, NotaDebitoDao)
    ya que la lógica de guardado es compleja y específica.
    """
    try:
        # Importar DAOs originales para guardado
        from app.dao.compras.compra_nota_credito_dao import NotaCreditoDao
        from app.dao.compras.compra_nota_debito_dao import NotaDebitoDao
        
        data = request.get_json()
        tipo_nota = data.get('tipo_nota')  # 'NC' o 'ND'

        if tipo_nota == 'NC':
            dao = NotaCreditoDao()
            campo_nro = 'nro_nota_credito'
        else:
            dao = NotaDebitoDao()
            campo_nro = 'nro_nota_debito'

        # Validar formato de número
        nro_doc = data.get(campo_nro, '').strip()
        if not re.match(r'^\d{3}-\d{3}-\d{7}$', nro_doc):
            return jsonify({
                'success': False,
                'message': 'Formato de número inválido (debe ser 000-000-0000000)'
            }), 400

        # Datos de sesión
        data['id_usuario'] = session.get('id_usuario')
        data['username_logeado'] = session.get('username')

        # Guardar usando DAO específico
        if tipo_nota == 'NC':
            resultado = dao.guardar_nota_credito(data)
        else:
            resultado = dao.guardar_nota_debito(data)
        
        return jsonify(resultado)

    except Exception as e:
        print(f"[ERROR] guardar_nota_ajuste: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Error interno del servidor'}), 500