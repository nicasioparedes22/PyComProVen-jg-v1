from flask import Blueprint, session, render_template, request, jsonify
from app.router import get_segment
from app.dao.produccion.costos_produccion_dao import CostosProduccionDao
from decimal import Decimal
import logging

logger = logging.getLogger('costos_produccion')


def _serial(obj):
    if isinstance(obj, list):
        return [_serial(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _serial(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return float(obj)
    return obj


costos_produccion_rutas = Blueprint(
    'costos_produccion',
    __name__,
    template_folder='templates'
)


# ---------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------
@costos_produccion_rutas.route('index-costos-produccion', methods=['GET'])
def index_costos_produccion():
    dao          = CostosProduccionDao()
    ops          = _serial(dao.listar_ops_para_costos())
    estadisticas = dao.obtener_estadisticas()
    return render_template(
        'index-costos-produccion.html',
        segmento=get_segment(request),
        page_title='Gestión de Costos de Producción',
        ops=ops,
        estadisticas=estadisticas,
    )


# ---------------------------------------------------------------
# API: DATOS DE COSTOS DE UNA OP
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-datos/<int:orden_id>', methods=['GET'])
def api_costos_datos(orden_id):
    try:
        return jsonify(_serial(CostosProduccionDao().obtener_datos_costos(orden_id)))
    except Exception as e:
        logger.error(f"api_costos_datos: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------
# API: GUARDAR BORRADOR
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-borrador', methods=['POST'])
def api_costos_borrador():
    try:
        datos      = request.get_json(force=True)
        orden_id   = datos.get('orden_id')
        usuario_id = session.get('id_usuario', 1)
        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id requerido'}), 400
        return jsonify(CostosProduccionDao().guardar_borrador(orden_id, datos, usuario_id))
    except Exception as e:
        logger.error(f"api_costos_borrador: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------
# API: CONFIRMAR → genera lista de precios + actualiza items.costo
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-confirmar', methods=['POST'])
def api_costos_confirmar():
    try:
        datos      = request.get_json(force=True)
        orden_id   = datos.get('orden_id')
        margenes   = datos.get('margenes_categorias', [])
        usuario_id = session.get('id_usuario', 1)
        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id requerido'}), 400
        if not margenes:
            return jsonify({'success': False, 'message': 'Debe ingresar al menos un margen'}), 400
        return jsonify(CostosProduccionDao().confirmar_costos(orden_id, margenes, usuario_id))
    except Exception as e:
        logger.error(f"api_costos_confirmar: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------
# API: ANULAR (solo el usuario que confirmó)
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-anular', methods=['POST'])
def api_costos_anular():
    try:
        datos      = request.get_json(force=True)
        orden_id   = datos.get('orden_id')
        motivo     = datos.get('motivo', '').strip()
        usuario_id = session.get('id_usuario', 1)
        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id requerido'}), 400
        if not motivo:
            return jsonify({'success': False, 'message': 'El motivo de anulación es obligatorio'}), 400
        return jsonify(CostosProduccionDao().anular_costos(orden_id, motivo, usuario_id))
    except Exception as e:
        logger.error(f"api_costos_anular: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------
# API: REPROCESAR → vuelve a borrador (Pendiente)
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-reprocesar', methods=['POST'])
def api_costos_reprocesar():
    try:
        datos      = request.get_json(force=True)
        orden_id   = datos.get('orden_id')
        motivo     = datos.get('motivo', '').strip()
        usuario_id = session.get('id_usuario', 1)
        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id requerido'}), 400
        if not motivo:
            return jsonify({'success': False, 'message': 'El motivo del reproceso es obligatorio'}), 400
        return jsonify(CostosProduccionDao().reprocesar_costos(orden_id, motivo, usuario_id))
    except Exception as e:
        logger.error(f"api_costos_reprocesar: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------
# API: NUEVO CÁLCULO DESDE ANULADO
#      Pasa el anulado a activo=False e inserta nuevo Pendiente
# ---------------------------------------------------------------
@costos_produccion_rutas.route('api-costos-nuevo-calculo', methods=['POST'])
def api_costos_nuevo_calculo():
    try:
        datos      = request.get_json(force=True)
        orden_id   = datos.get('orden_id')
        usuario_id = session.get('id_usuario', 1)
        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id requerido'}), 400
        return jsonify(CostosProduccionDao().nuevo_calculo_desde_anulado(orden_id, usuario_id))
    except Exception as e:
        logger.error(f"api_costos_nuevo_calculo: {e}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500