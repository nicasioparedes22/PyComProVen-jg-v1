from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.motivo_ajuste_dao import MotivoAjusteDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, redondear_guaranies
from app.dao.compras.ajuste_stock_dao import AjusteStockDao
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.deposito_dao import DepositoDao
from app.dao.ref_sistema.SucursalDao import SucursalDao

ajuste_stock_rutas = Blueprint('ajuste_stock_rutas', __name__, template_folder='templates')

@ajuste_stock_rutas.route('index-ajuste-stock')
def index_ajuste_stock():
    segmento = get_segment(request)
    page_title = "Gestionar Ajuste de Stock"
    modo = "alta_ajuste_stock"
    # diccionario para pasar 
    dicc_estado = []
    dicc_sucursales = []

    # Obtener datos para combos
    estado_dao = EstadoDao()
    motivo_dao = MotivoAjusteDao()
    sucursalDao = SucursalDao()

    
    lista_estados_sin_filtro = estado_dao.getEstado()
    lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['pendiente','aprobado','anulado'] ]

    #cargar estadps en diccionario
    if lista_estados:
        for est in lista_estados:
            dicc_estado.append({'id': est[0], 'descripcion': est[1]})
    else:
        dicc_estado.append({'id': 0, 'descripcion': 'No hay estados cargados'})

    lista_sucursales = sucursalDao.get_all_sucursales()
    if lista_sucursales:
            for item in lista_sucursales:
                dicc_sucursales.append({
                    'id_sucursal': item[0],
                    'id_establecimiento': item[1],
                    'nombre_sucursal': item[2],
                    'direccion': item[3],
                    'ciudad': item[4],
                    'telefono': item[5],
                    'correo': item[6],
                    'activo': item[7],
                    'nombre_establecimiento': item[8],
                    'ciudad_id': item[9],
                    'punto_expedicion': item[10]
                })

    motivos = motivo_dao.get_all_motivos_ajuste()
    print(f"dicc_estado de ajuste cargados: {dicc_estado}")

   
    
    return render_template('index-ajuste-stock.html',
                           segment=segmento,
                           estados=dicc_estado,
                           motivos=motivos,
                           depositos=[],
                           page_title=page_title,
                           dicc_sucursales=dicc_sucursales,
                           modo=modo
                          )

@ajuste_stock_rutas.route('buscar-producto-con-stock/<int:id_deposito>', methods=['GET'])
def buscar_producto_con_stock(id_deposito):
    try:
        # Capturar el parámetro 'query' enviado desde el frontend
        termino_busqueda = request.args.get('query', '')
        
        if not termino_busqueda:
            return jsonify({
                'success': True,
                'data': []
            }), 200
        
        print(f"Buscar productos en depósito {id_deposito} con término: {termino_busqueda}")
        
        ajuste_stock_dao = AjusteStockDao()
        
        # Llamar al método del DAO para buscar productos con stock
        productos = ajuste_stock_dao.buscar_productos_con_stock(id_deposito, termino_busqueda)
        
        if productos:
            print(f"Productos encontrados: {len(productos)}")
            if len(productos) > 0:
                print(f"Ejemplo de producto: {productos[0]}")
        else:
            print("No se encontraron productos")
            productos = []
        
        return jsonify({
            'success': True,
            'data': productos
        }), 200
        
    except Exception as e:
        print(f"Error en buscar_producto_con_stock: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al buscar productos: {str(e)}',
            'data': []
        }), 500

@ajuste_stock_rutas.route('obtener-stock-lote/<int:id_deposito>/<string:items_codigo>', methods=['GET'])
def obtener_stock_lote(id_deposito, items_codigo):
    try:
        ajuste_stock_dao = AjusteStockDao()
        stock_lotes = ajuste_stock_dao.obtener_stock_lotes_por_producto_deposito(id_deposito, items_codigo)
        
        if stock_lotes:
            return jsonify({
                'success': True,
                'data': stock_lotes
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'No se encontraron lotes con stock para este producto en el depósito seleccionado',
                'data': []
            }), 200
            
    except Exception as e:
        print(f"Error en obtener_stock_lote: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al obtener stock de lotes: {str(e)}',
            'data': []
        }), 500

@ajuste_stock_rutas.route('guardar-ajuste-stock', methods=['POST'])
def guardar_ajuste_stock():
    try:
        data = request.get_json()
        id_usuario = session.get('id_usuario')
        
        if not id_usuario:
            return jsonify({'error': 'Usuario no autenticado'}), 401
        
        username = session.get('username')
        
        # Añadir información del usuario al objeto de datos
        data['usuario_creador_id'] = id_usuario
        data['username'] = username

        
        # Verificar si es un ajuste nuevo o una actualización
        if data.get('id_ajuste') and data.get('id_ajuste') != 0:
            # Es una actualización de un ajuste existente
            data['usuario_modificador_id'] = id_usuario

        # Validar estado del ajuste que si esta vacio o es diferente de pendiente (5) no se puede guardar
        estado_id = data.get('id_estado')
        if not estado_id or estado_id != 5:
            return jsonify({
                'success': False,
                'message': 'El estado del ajuste debe ser "Pendiente" para poder guardarlo.'
            }), 200
        
         # Validar que haya al menos un detalle en el ajuste


        ajuste_stock_dao = AjusteStockDao()
        resultado = ajuste_stock_dao.guardar_ajuste_stock(data)
        
        if resultado['success']:
            return jsonify({
                'success': True,
                'message': 'Ajuste de stock guardado con éxito',
                'id_ajuste': resultado.get('id_ajuste')
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': resultado.get('error', 'Error al guardar el ajuste de stock')
            }), 200
            
    except Exception as e:
        print(f"Error en guardar_ajuste_stock: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al procesar el ajuste de stock: {str(e)}'
        }), 500

@ajuste_stock_rutas.route('consultar-ajustes', methods=['GET'])
def consultar_ajustes():
    try:
        ajuste_stock_dao = AjusteStockDao()
        ajustes = ajuste_stock_dao.consultar_ajustes_stock()
        
        if ajustes is not None:
            return jsonify({'data': ajustes}), 200
        else:
            return jsonify({'data': []}), 200
            
    except Exception as e:
        print(f"Error en consultar_ajustes: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al consultar ajustes: {str(e)}',
            'data': []
        }), 500

@ajuste_stock_rutas.route('obtener-detalle-ajuste/<int:id_ajuste>', methods=['GET'])
def obtener_detalle_ajuste(id_ajuste):
    try:
        ajuste_stock_dao = AjusteStockDao()
        detalles = ajuste_stock_dao.obtener_detalle_ajuste(id_ajuste)
        
        if detalles is not None:
            return jsonify({
                'success': True,
                'detalles': detalles
            }), 200
        else:
            return jsonify({
                'success': False,
                'detalles': []
            }), 200
            
    except Exception as e:
        print(f"Error en obtener_detalle_ajuste: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al obtener detalles del ajuste: {str(e)}',
            'detalles': []
        }), 500


@ajuste_stock_rutas.route('anular-ajuste', methods=['POST'])
def anular_ajuste():
    try:
        id_usuario = session.get('id_usuario')
        if not id_usuario:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        data = request.get_json()
        if not data:
            return jsonify({'error': 'Datos no recibidos'}), 400

        id_ajuste = data.get('id_ajuste')
        
        if not id_ajuste:
            return jsonify({'error': 'ID de ajuste no recibido'}), 400

        ajuste_stock_dao = AjusteStockDao()
        resultado = ajuste_stock_dao.anular_ajuste(
            id_ajuste=id_ajuste,
            id_usuario=id_usuario
                            )

        if resultado['success']:
            return jsonify({
                'success': True,
                'message': 'Ajuste anulado con éxito'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': resultado.get('error', 'Error al anular el ajuste')
            }), 400
            
    except Exception as e:
        print(f"Error en anular_ajuste: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al procesar la anulación: {str(e)}'
        }), 500
    
 
