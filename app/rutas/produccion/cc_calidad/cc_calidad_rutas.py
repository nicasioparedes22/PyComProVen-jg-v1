from flask import Blueprint, render_template, request, jsonify, session
from app.router import get_segment
from app.dao.produccion.control_calidad_dao import ControlCalidadDao

cc_calidad_rutas = Blueprint('cc_calidad_rutas', __name__, template_folder='templates')
dao = ControlCalidadDao()


# ============================================================
# VISTAS
# ============================================================

@cc_calidad_rutas.route('/index-control-calidad')
def index_control_calidad():
    segment = get_segment(request)
    return render_template(
        'index-control-calidad.html',
        segment=segment
    )


@cc_calidad_rutas.route('/revision-control-calidad/<int:orden_produccion_id>')
def revision_control_calidad(orden_produccion_id):
    segment = get_segment(request)
    return render_template(
        'revision-control-calidad.html',
        segment=segment,
        orden_produccion_id=orden_produccion_id
    )


# ============================================================
# APIs
# ============================================================

@cc_calidad_rutas.route('/api-cc-ops-finalizadas', methods=['GET'])
def api_ops_finalizadas():
    try:
        ops = dao.obtener_ops_finalizadas()
        for op in ops:
            for k, v in op.items():
                if hasattr(v, 'isoformat'):
                    op[k] = v.isoformat()
                elif hasattr(v, '__float__'):
                    op[k] = float(v)
        return jsonify({'success': True, 'data': ops})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@cc_calidad_rutas.route('/api-cc-pendientes', methods=['GET'])
def api_ccs_pendientes():
    try:
        ccs = dao.obtener_ccs_pendientes()
        for cc in ccs:
            for k, v in cc.items():
                if hasattr(v, 'isoformat'):
                    cc[k] = v.isoformat()
                elif hasattr(v, '__float__'):
                    cc[k] = float(v)
        return jsonify({'success': True, 'data': ccs})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@cc_calidad_rutas.route('/api-cc-iniciar', methods=['POST'])
def api_iniciar_cc():
    try:
        data = request.get_json()
        orden_produccion_id = data.get('orden_produccion_id')
        usuario_id = session.get('usuario_id', 1)

        if not orden_produccion_id:
            return jsonify({'success': False, 'message': 'orden_produccion_id requerido'}), 400

        resultado = dao.iniciar_control_calidad(orden_produccion_id, usuario_id)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@cc_calidad_rutas.route('/api-cc-detalle/<int:orden_produccion_id>', methods=['GET'])
def api_detalle_cc(orden_produccion_id):
    try:
        detalle = dao.obtener_cc_detalle(orden_produccion_id)
        if not detalle:
            return jsonify({'success': False, 'message': 'No se encontró CC para esta OP'}), 404

        # Serializar cabecera
        for k, v in detalle.items():
            if hasattr(v, 'isoformat'):
                detalle[k] = v.isoformat()
            elif hasattr(v, '__float__') and not isinstance(v, list):
                detalle[k] = float(v)

        # Serializar detalle (lista anidada)
        for det in detalle.get('detalle', []):
            for k, v in det.items():
                if hasattr(v, 'isoformat'):
                    det[k] = v.isoformat()
                elif hasattr(v, '__float__'):
                    det[k] = float(v)

        return jsonify({'success': True, 'data': detalle})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@cc_calidad_rutas.route('/api-cc-iniciar-revision', methods=['POST'])
def api_iniciar_revision():
    try:
        data = request.get_json()
        cc_id      = data.get('cc_id')
        usuario_id = session.get('usuario_id', 1)
        resultado  = dao.iniciar_revision(cc_id, usuario_id)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@cc_calidad_rutas.route('/api-cc-completar', methods=['POST'])
def api_completar_cc():
    try:
        data          = request.get_json()
        cc_id         = data.get('cc_id')
        detalle_lotes = data.get('detalle_lotes', [])
        observaciones = data.get('observaciones', '')
        usuario_id    = session.get('usuario_id', 1)

    

        if not cc_id:
            return jsonify({'success': False, 'message': 'cc_id requerido'}), 400
        if not detalle_lotes:
            return jsonify({'success': False, 'message': 'Debe ingresar el detalle de lotes'}), 400

        resultado = dao.completar_control_calidad(cc_id, detalle_lotes, usuario_id, observaciones)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500