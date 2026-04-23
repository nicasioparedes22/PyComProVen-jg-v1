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

        campos_requeridos = [
            'id_factura_compra_original',
            'nro_nota_credito',
            'fecha_emision_nc',
            'motivo_nc',
            'monto_total_credito',
            'detalle',
            'nro_timbrado_nc',
            'fecha_vigencia_timbrado_nc',
            'es_factura_electronica'
        ]

        for campo in campos_requeridos:
            if campo not in data or data[campo] in [None, '', []]:
                return jsonify({
                    'success': False,
                    'message': f'Falta el campo requerido: {campo}'
                }), 400

        if not data['detalle'] or len(data['detalle']) == 0:
            return jsonify({
                'success': False,
                'message': 'Falta el detalle'
            }), 400

        es_factura_electronica = bool(data.get('es_factura_electronica', False))

        fecha_emision_nc = data.get('fecha_emision_nc')
        fecha_vigencia_timbrado_nc = data.get('fecha_vigencia_timbrado_nc')
        fecha_vencimiento_timbrado_nc = data.get('fecha_vencimiento_timbrado_nc')

        if not es_factura_electronica and not fecha_vencimiento_timbrado_nc:
            return jsonify({
                'success': False,
                'message': 'Debe ingresar la fecha de vencimiento del timbrado para NC no electrónica.'
            }), 400

        if not es_factura_electronica and fecha_vigencia_timbrado_nc and fecha_vencimiento_timbrado_nc:
            if fecha_vencimiento_timbrado_nc < fecha_vigencia_timbrado_nc:
                return jsonify({
                    'success': False,
                    'message': 'La fecha de vencimiento del timbrado no puede ser menor a la fecha de vigencia.'
                }), 400

        if fecha_emision_nc and fecha_vigencia_timbrado_nc:
            if fecha_emision_nc < fecha_vigencia_timbrado_nc:
                return jsonify({
                    'success': False,
                    'message': 'La fecha de emisión de la NC no puede ser menor a la fecha de vigencia del timbrado.'
                }), 400

        if not es_factura_electronica and fecha_emision_nc and fecha_vencimiento_timbrado_nc:
            if fecha_emision_nc > fecha_vencimiento_timbrado_nc:
                return jsonify({
                    'success': False,
                    'message': 'La fecha de emisión de la NC no puede ser mayor a la fecha de vencimiento del timbrado.'
                }), 400

        nro_nc = data['nro_nota_credito'].strip()
        patron_nc = r'^\d{3}-\d{3}-\d{7}$'
        if not re.match(patron_nc, nro_nc):
            return jsonify({
                'success': False,
                'message': 'El número de nota de crédito debe tener el formato 001-001-0000001 (3-3-7 dígitos).'
            }), 400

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
    
    
    ## listar nota de credito 


@compra_nc_rutas.route('/index-compra-consultar-nc')
def index_compra_consultar_nc():
    segmento = get_segment(request)
    page_title = "Consultar Notas de Crédito"
    fecha_hora_actual = fecha_hora_actual_gmt(-3)  
    fecha_actual = fecha_hora_actual[0]

    return render_template('index-compra-consultar-nc.html',
                            segment=segmento,
                            current_date=fecha_actual,
                            page_title=page_title)


@compra_nc_rutas.route('/get_nc_listar')
def get_nc_listar():
    try:
        dao = NotaCreditoDao()
        
        proveedor_id = request.args.get('proveedor_id')
        estado_id = request.args.get('estado_id')
        fecha_desde = request.args.get('fecha_desde')
        fecha_hasta = request.args.get('fecha_hasta')
        
        notas = dao.get_notas_credito(
            proveedor_id=proveedor_id,
            estado_id=estado_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )
        return jsonify(notas)
    except Exception as e:
        print(f"Error en get_nc_listar: {e}")
        import traceback
        traceback.print_exc()
        return jsonify([]), 500
    

@compra_nc_rutas.route('/get_nc_detalle/<int:id_nc>')
def get_nc_detalle(id_nc):
    try:
        dao = NotaCreditoDao()
        detalle = dao.get_detalle_nc(id_nc)
        if not detalle:
            return jsonify({"success": False, "message": "Nota de crédito no encontrada"}), 404
        return jsonify({"success": True, "cabecera": detalle.get('cabecera', {}), "items": detalle.get('items', [])})
    except Exception as e:
        print(f"Error en get_nc_detalle: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Error interno"}), 500
    

@compra_nc_rutas.route('/anular_nc', methods=['POST'])
def anular_nc():
    try:
        data = request.get_json()
        id_nc = data.get('id_nota_credito')
        motivo = data.get('motivo_anulacion', '')
        id_usuario = session.get('id_usuario')
        
        if not id_nc or not motivo:
            return jsonify({'success': False, 'message': 'Faltan datos (ID o motivo)'}), 400
        
        dao = NotaCreditoDao()
        resultado = dao.anular_nota_credito(id_nc, motivo, id_usuario)
        if resultado['success']:
            return jsonify(resultado)
        else:
            return jsonify(resultado), 400
        
    except Exception as e:
        print(f"Error en anular_nc: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Error interno del servidor'}), 500

@compra_nc_rutas.route('/get_opciones_pago', methods=['GET'])
def get_opciones_pago():
    """
    Endpoint para obtener opciones de cuotas e intervalos desde los ENUMs de la BD.
    Retorna: {success: bool, cuotas: [], intervalos: []}
    """
    try:
        dao = NotaCreditoDao()
        resultado = dao.get_opciones_cuotas_intervalos()
        
        return jsonify({
            'success': resultado['success'],
            'cuotas': resultado['cuotas'],
            'intervalos': resultado['intervalos']
        }), 200
        
    except Exception as e:
        print(f"[ERROR] get_opciones_pago: {e}")
        import traceback
        traceback.print_exc()
        
        # Retornar fallback en caso de error
        return jsonify({
            'success': False,
            'message': 'Error al obtener opciones',
            'cuotas': ['2', '3', '4', '5', '6'],
            'intervalos': ['15', '30', '45', '60']
        }), 500