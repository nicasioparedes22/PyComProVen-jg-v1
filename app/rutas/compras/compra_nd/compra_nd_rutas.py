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
            'id_timbrado_nd',
            'nro_nota_debito',
            'fecha_emision_nd',
            'motivo_nd',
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