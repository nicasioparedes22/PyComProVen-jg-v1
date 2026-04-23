from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.compras.compra_nota_debito_dao import NotaDebitoDao
from app.rutas.referencial.sistema.complementos.fechas import to_human_date, from_iso_date, fecha_hora_actual_gmt
import re


compra_nd_rutas = Blueprint("compra_nd_rutas", __name__, template_folder="templates")

@compra_nd_rutas.route("index-compra-nd")
def index_compra_nd():
    segmento = get_segment(request)
    page_title = "Registrar Nota de Débito"
    modo = "alta_nd_compra"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)
    fecha_actual = fecha_hora_actual[0]
    hora_actual = fecha_hora_actual[1]
    return render_template('index-compra-nd.html',
                           segment=segmento,
                           modo=modo,
                           current_date=fecha_actual,
                           page_title=page_title
                          )


@compra_nd_rutas.route('/guardar_nota_debito', methods=['POST'])
def guardar_nota_debito():
    try:
        nota_debito_dao = NotaDebitoDao()
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'Datos incompletos'
            }), 400

        # Validar campos requeridos
        campos_requeridos = [
        'id_factura_compra_original',
        'nro_nota_debito',
        'fecha_emision_nd',
        'motivo_nd',
        'nro_timbrado_nd',
        'fecha_vigencia_timbrado_nd',
        'monto_total_debito',
        'detalle'
    ]
        for campo in campos_requeridos:
            if campo not in data:
                return jsonify({
                    'success': False,
                    'message': f'Falta el campo requerido: {campo}'
                }), 400

        if not data['detalle'] or len(data['detalle']) == 0:
            return jsonify({
                'success': False,
                'message': 'Falta el detalle'
            }), 400
        


        es_nota_debito_electronica = data.get('es_nota_debito_electronica', False)
        nro_timbrado = data.get('nro_timbrado_nd', '').strip()
        fecha_vigencia = data.get('fecha_vigencia_timbrado_nd')
        fecha_vencimiento = data.get('fecha_vencimiento_timbrado_nd')
        fecha_emision = data.get('fecha_emision_nd')

        if not re.match(r'^\d+$', nro_timbrado):
            return jsonify({
                'success': False,
                'message': 'El número de timbrado debe contener solo números'
            }), 400

        if not es_nota_debito_electronica and not fecha_vencimiento:
            return jsonify({
                'success': False,
                'message': 'Debe ingresar la fecha de vencimiento del timbrado'
            }), 400

        if not es_nota_debito_electronica:
            if fecha_emision < fecha_vigencia:
                return jsonify({
                    'success': False,
                    'message': 'La fecha de emisión no puede ser menor a la fecha de vigencia del timbrado'
                }), 400

            if fecha_emision > fecha_vencimiento:
                return jsonify({
                    'success': False,
                    'message': 'La fecha de emisión no puede ser mayor a la fecha de vencimiento del timbrado'
                }), 400
            

        # Validar formato número ND
        nro_nd = data['nro_nota_debito'].strip()
        patron_nd = r'^\d{3}-\d{3}-\d{7}$'
        if not re.match(patron_nd, nro_nd):
            return jsonify({
                'success': False,
                'message': 'El número de nota de débito debe tener el formato 001-001-0000001 (3-3-7 dígitos).'
            }), 400

        # Agregar datos de sesión
        id_usuario = session.get('id_usuario')
        username_logeado = session.get('username')
        data['id_usuario'] = id_usuario
        data['username_logeado'] = username_logeado

       
        resultado = nota_debito_dao.guardar_nota_debito(data)

        if not resultado['success']:
            return jsonify(resultado), 400
        return jsonify(resultado), 200

    except Exception as e:
        print(f"Error en ruta guardar_nota_debito: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500
    



# ══════════════════════════════════════════════════════════════════════════
# RUTAS NUEVAS
# ══════════════════════════════════════════════════════════════════════════



@compra_nd_rutas.route('/index-compra-consultar-nd')
def index_compra_consultar_nd():
    segmento = get_segment(request)
    page_title = "Consultar Notas de Débito"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)
    fecha_actual = fecha_hora_actual[0]
    return render_template('index-compra-consultar-nd.html',
                           segment=segmento,
                           current_date=fecha_actual,
                           page_title=page_title)


@compra_nd_rutas.route('/get_nd_listar')
def get_nd_listar():
    try:
        dao = NotaDebitoDao()

        proveedor_id = request.args.get('proveedor_id')
        estado       = request.args.get('estado')        # ← 'APROBADO','ANULADO'
        fecha_desde  = request.args.get('fecha_desde')
        fecha_hasta  = request.args.get('fecha_hasta')

        notas = dao.get_notas_debito(
            proveedor_id = proveedor_id,
            estado_id    = estado,
            fecha_desde  = fecha_desde,
            fecha_hasta  = fecha_hasta
        )
        return jsonify(notas)

    except Exception as e:
        print(f"Error en get_nd_listar: {e}")
        import traceback
        traceback.print_exc()
        return jsonify([]), 500


@compra_nd_rutas.route('/get_nd_detalle/<int:id_nd>')
def get_nd_detalle(id_nd):
    try:
        dao     = NotaDebitoDao()
        detalle = dao.get_detalle_nd(id_nd)

        if not detalle:
            return jsonify({
                'success': False,
                'message': 'Nota de débito no encontrada'
            }), 404

        return jsonify({
            'success'  : True,
            'cabecera' : detalle.get('cabecera', {}),
            'items'    : detalle.get('items', [])
        })

    except Exception as e:
        print(f"Error en get_nd_detalle: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno'
        }), 500


@compra_nd_rutas.route('/anular_nd', methods=['POST'])
def anular_nd():
    try:
        data = request.get_json()

        id_nd   = data.get('id_nota_debito')
        motivo  = data.get('motivo_anulacion', '')
        id_usuario = session.get('id_usuario')

        if not id_nd or not motivo:
            return jsonify({
                'success': False,
                'message': 'Faltan datos (ID o motivo)'
            }), 400

        dao       = NotaDebitoDao()
        resultado = dao.anular_nota_debito(id_nd, motivo, id_usuario)

        if resultado['success']:
            return jsonify(resultado)
        else:
            return jsonify(resultado), 400

    except Exception as e:
        print(f"Error en anular_nd: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500