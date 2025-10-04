from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option,redondear_guaranies
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.compras.nota_remision_compra_dao import NotaRemisionCompraDao
from app.dao.ref_sistema.SucursalDao import SucursalDao

nota_remision_compra_rutas = Blueprint('nota_remision_compra_rutas', __name__, template_folder='templates')

@nota_remision_compra_rutas.route('index-nota-remision')
def index_nota_remision():
    segmento = get_segment(request)
    sucursalDao = SucursalDao()
    page_title = "Gestionar Nota de Remisión trnasferencia de Items"
    modo = "gestion_nota_remision"
    dicc_sucursales = []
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

    return render_template('index-nota-remision.html',
                           segment=segmento,
                           dicc_sucursales=dicc_sucursales,
                            page_title=page_title,
                            modo=modo
                           )


@nota_remision_compra_rutas.route('get-fact-nota-remision', methods=['GET'])
def get_fact_nota_remision():
    facturaDao = FacturaCompraDAO()
    facturas = facturaDao.get_facturas_compra_registradas()
    if facturas is not None:
            # DataTable espera un objeto con 'data'
            return jsonify({'data': facturas}), 200
    else:
            # También devolver en formato esperado incluso cuando está vacío
            return jsonify({'data': []}), 200
    

@nota_remision_compra_rutas.route('get-factura-compra-detalle/<int:id>', methods=['GET'])
def get_factura_compra_detalle(id):
    nota_remision_Dao = NotaRemisionCompraDao()
    factura = nota_remision_Dao.obtener_factura_detalle_por_id(id)
    if factura is not None:
        return jsonify({'data': factura}), 200

    else:
        return jsonify({'error': 'Factura no encontrada'}), 404


@nota_remision_compra_rutas.route('get-stock-actual-items', methods=['GET'])
def get_stock_actual_items():
    pass
@nota_remision_compra_rutas.route('guardar-transferencia-remision', methods=['POST'])
def guardar_verificacion_remision():
    pass


@nota_remision_compra_rutas.route('procesar-ajustes-stock', methods=['POST'])
def procesar_ajustes_stock():
    pass
@nota_remision_compra_rutas.route('consultar-verificaciones', methods=['GET'])
def consultar_verificaciones():
    pass


    
@nota_remision_compra_rutas.route('buscar-producto-con-stock/<int:id_deposito>', methods=['GET'])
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
        
        nota_remision_Dao = NotaRemisionCompraDao()
        
        # Llamar al método del DAO que ya maneja lotes
        productos = nota_remision_Dao.buscar_productos_con_stock(id_deposito, termino_busqueda)
        
        if productos:
            print(f"Productos encontrados: {len(productos)}")
            # Log para debug - ver estructura de datos
            if len(productos) > 0:
                print(f"Ejemplo de producto: {productos[0]}")
        else:
            print("No se encontraron productos")
            productos = []
        
        # IMPORTANTE: Agregar 'success' para que el frontend lo procese correctamente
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


@nota_remision_compra_rutas.route('guardar-transferencia-stock', methods=['POST'])
def guardar_transferencia_stock():
    data = request.get_json()
    id_usuario = session.get('id_usuario')
    if not id_usuario:
        return jsonify({'error': 'Usuario no autenticado'}), 400
    username = session.get('username')



    data['id_usuario_creador'] = id_usuario
    data['username'] = username
    data['id_tipo_documento'] = 6  # Tipo de documento para Nota de Remisión
    # si id_nota
    if str(data.get('id_nota_remision')) != '0':
        return jsonify({'error': 'La nota de remisión ya existe.'}), 400


    nota_remision_Dao = NotaRemisionCompraDao()

    resultado = nota_remision_Dao.guardar_verificacion_remision(data)
   
    if resultado['success']:
        return jsonify({'success':True,'message': 'Verificación guardada con éxito'}), 200
    else:
        return jsonify({'error': resultado.get('error', 'Error al guardar la verificación')}), 400

@nota_remision_compra_rutas.route('consultar-transferencias', methods=['GET'])
def consultar_transferencias():
    nota_remision_Dao = NotaRemisionCompraDao()
    transferencias = nota_remision_Dao.consultar_nota_remision()
    if transferencias is not None:
        return jsonify({'data': transferencias}), 200
    else:
        return jsonify({'data': []}), 200
    
# obtener detalle de la transferencia
@nota_remision_compra_rutas.route('obtener-detalle-transferencia/<int:id_nota_remision>', methods=['GET'])
def obtener_detalle_transferencia(id_nota_remision):
    nota_remision_Dao = NotaRemisionCompraDao()
    detalles = nota_remision_Dao.obtener_detalle_nota_remision(id_nota_remision)
    if detalles is not None:
        return jsonify({'success': True, 'detalles': detalles}), 200
    else:
            # Si no hay detalles, se devuelve una lista vacía para evitar errores.
        return jsonify({'success': False, 'detalles': []}), 200
    




# confirmar transferencia
@nota_remision_compra_rutas.route('confirmar-transferencia', methods=['POST'])
def confirmar_transferencia():
    id_usuario = session.get('id_usuario')
    if not id_usuario:
        return jsonify({'error': 'Usuario no autenticado'}), 401

    datajson = request.get_json()
    if not datajson:
        return jsonify({'error': 'Datos no recibidos'}), 400

    # Extraer datos del JSON
 
    id_nota_remision = datajson.get('id_nota_remision')
    id_deposito_origen = datajson.get('id_deposito_origen')
    id_deposito_destino = datajson.get('id_deposito_destino')
    items = datajson.get('items', [])


    
    if not id_nota_remision or not items:
        return jsonify({'error': 'Datos incompletos'}), 400
    
    if id_deposito_origen == id_deposito_destino:
        return jsonify({'error': 'El depósito de origen y destino no pueden ser el mismo'}), 400

    

    nota_remision_Dao = NotaRemisionCompraDao()
    resultado = nota_remision_Dao.confirmar_nota_remision(
        id_nota_remision=id_nota_remision,
        id_usuario=id_usuario,
        id_deposito_origen=id_deposito_origen,
        id_deposito_destino=id_deposito_destino,
        items=items
    )

    if resultado['success']:
        return jsonify({'success': True, 'message': 'Transferencia confirmada con éxito'}), 200
    else:
        return jsonify({'error': resultado.get('error', 'Error al confirmar la transferencia')}), 400
  


