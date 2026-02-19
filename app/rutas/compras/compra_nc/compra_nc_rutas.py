from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, redondear_guaranies
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.deposito_dao import DepositoDao
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.compras.ajuste_stock_dao import AjusteStockDao
from app.dao.compras.compra_nota_credito_dao import NotaCreditoDao
from app.rutas.referencial.sistema.complementos.fechas import to_human_date, from_iso_date, fecha_hora_actual_gmt
import re


compra_nc_rutas = Blueprint("compra_nc_rutas", __name__, template_folder="templates")

@compra_nc_rutas.route("index-compra-nc")
def index_compra_nc():
    segmento = get_segment(request)
    page_title = "Registrar Nota de Credito"
    modo = "alta_nc_compra"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)
    fecha_actual = fecha_hora_actual[0]
    hora_actual = fecha_hora_actual[1]
    return render_template('index-compra-nc.html',
                           segment=segmento,
                           modo=modo,
                           current_date=fecha_actual,
                           page_title=page_title
                          )

@compra_nc_rutas.route('/validar_stock_nota_credito', methods=['POST'])
def validar_stock_nota_credito():
    try:
        ajuste_dao = AjusteStockDao()
        data = request.get_json()
        
        if not data or 'items' not in data or 'id_factura' not in data:
            return jsonify({
                'success': False,
                'message': 'Datos incompletos'
            }), 400
        
        items_solicitados = data['items']
        id_factura =  data['id_factura']
        
        if not items_solicitados:
            return jsonify({
                'success': False,
                'message': 'No se encontraron items para validar'
            }), 400
        
        # Llamar al método del DAO
        resultado = ajuste_dao.validar_stock_nota_credito(items_solicitados, id_factura)
        
        return jsonify(resultado)
        
    except Exception as e:
        print(f"Error en ruta validar_stock_nota_credito: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500


@compra_nc_rutas.route('/validar_stock_item_individual', methods=['POST'])
def validar_stock_item_individual():
    try:
        ajuste_dao = AjusteStockDao()
        data = request.get_json()
        
        if not data or 'item_id' not in data or 'cantidad_solicitada' not in data or 'id_factura' not in data:
            return jsonify({
                'success': False,
                'message': 'Datos incompletos'
            }), 400
        
        item_id = data['item_id']
        cantidad_solicitada = float(data['cantidad_solicitada'])
        id_factura = data['id_factura']
        
        # Llamar al método del DAO
        print(f"Validando stock para item_id: {item_id}, cantidad_solicitada: {cantidad_solicitada}, id_factura: {id_factura}")
        resultado = ajuste_dao.validar_stock_item_individual(item_id, cantidad_solicitada, id_factura)
        
        if not resultado['success']:
            return jsonify(resultado), 404 if 'no encontrado' in resultado['message'].lower() else 500
        
        return jsonify(resultado)
        
    except Exception as e:
        print(f"Error en ruta validar_stock_item_individual: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500
    

@compra_nc_rutas.route('/guardar_nota_credito', methods=['POST'])
def guardar_nota_credito():
    try:
        nota_credito_dao = NotaCreditoDao()
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'Datos incompletos'
            }), 400
        #validar campos
        campos_requeridos = [
            'id_factura_compra_original',
            'id_timbrado_nc',
            'nro_nota_credito',
            'fecha_emision_nc',
            'motivo_nc',
            'monto_total_credito',
            'detalle'
        ]
        for campo in campos_requeridos:
            if campo not in data or not data[campo]:
                return jsonify({
                    'success': False,
                    'message': f'Falta el campo requerido: {campo}'
                }), 400
        if not data['detalle'] or len(data['detalle']) == 0:
            return jsonify({
                'success': False,
                'message': 'Falta el detalle'
            }), 400
        
        # Validar timbrado válido
        if not data.get('id_timbrado_nc') or data['id_timbrado_nc'] in ('', 'Seleccione timbrado...'):
            return jsonify({
                'success': False,
                'message': 'Debe seleccionar un timbrado válido para la Nota de Crédito.'
            }), 400
       
        
        #validar formato
        nro_nc = data['nro_nota_credito'].strip()
        patron_nc = r'^\d{3}-\d{3}-\d{7}$'
        if not re.match(patron_nc, nro_nc):
            return jsonify({
                'success': False,
                'message': 'El número de nota de crédito debe tener el formato 001-001-0000001 (3-3-7 dígitos).'
            }), 400
        # llmar al metodo dal DAO
        id_usuario = session.get('id_usuario')
        username_logeado = session.get('username')
        data['id_usuario'] = id_usuario
        data['username_logeado'] = username_logeado
        resultado = nota_credito_dao.guardar_nota_credito(data)
        if not resultado['success']:
            return jsonify(resultado), 400
        return jsonify(resultado), 200
    except Exception as e:
        print(f"Error en ruta guardar_nota_credito: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500