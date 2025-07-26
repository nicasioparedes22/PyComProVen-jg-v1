from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.compras.PedidosInternosDAO import PedidosInternosDAO
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.ref_sistema.MatrizAprobadoresDAO import MatrizAprobadoresDAO
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
from app.dao.ref_compras.ProveedorDao import ProveedorDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option



pedidoprovemod = Blueprint('pedidoprovemod', __name__, template_folder='templates')

@pedidoprovemod.route('index-pedidos-proveedor')
def index_pedidos_proveedor():
    segment = get_segment(request)
    dicc_pedido_interno = []
    dicc_proveedores = []
    dicc_pedidos_proveedores = []
    dicc_sucursales = []
    dicc_estados = []
    diccionario_item = []
    modo = "alta_pedido_proveedor"
    PedidoInterno = PedidosInternosDAO()
    estadoDao = EstadoDao()
    itemDao = ItemDao()
    proveedorDao = ProveedorDao()
    sucursalDao = SucursalDao()

    try:
        dicc_proveedores = proveedorDao.getProveedor()
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_pedido = PedidoInterno.getPedidoInternos()
        lista_sucursales = sucursalDao.get_all_sucursales()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['generado','anular','aprobado'] ]
        lista_items = itemDao.getItems()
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
        if lista_items:
            for item in lista_items:
                diccionario_item.append({
                    'codigo_item': item[0],
                    'descripcion': item[1],
                    'costo': item[2],
                    'codigo_de_barras': item[3],
                    'stock_minimo': item[4],
                    'stock_maximo': item[5],
                    'fecha_vecimiento': item[6],
                    'tipo_insumo': item[7],
                    'unidad_medida': item[8],
                    'impuesto_descripcion': item[9],
                    'impuesto_porcentaje': item[10],
                    'categoria': item[11],
                    'marca': item[12],
                    'estado': item[13],
                    'observaciones': item[14],
                    'fecha_alta': item[15],
                    'uni_abre': item[16]
                    })
        insumos_js = [comple_to_option(i) for i in diccionario_item]   # «diccionario_item» es tu lista

        if lista_items:
            for item in lista_items:
                diccionario_item.append({
                    'codigo_item': item[0].strip() if isinstance(item[0], str) else item[0],
                    'descripcion':  item[1].strip() if isinstance(item[1], str) else item[1],
                    'costo': item[2],
                    'codigo_de_barras': item[3].strip() if isinstance(item[3], str) else item[3],
                    'stock_minimo': item[4],
                    'stock_maximo': item[5],
                    'fecha_vecimiento': item[6].strip() if isinstance(item[6], str) else item[6],
                    'tipo_insumo': item[7],
                    'unidad_medida': item[8],
                    'impuesto_descripcion': item[9],
                    'impuesto_porcentaje': item[10],
                    'categoria': item[11],
                    'marca': item[12].strip() if isinstance(item[12], str) else item[6],
                    'estado': item[13],
                    'observaciones': item[14],
                    'fecha_alta': item[15]
                    })
        if lista_estados:
                    for item in lista_estados:
                        dicc_estados.append({
                            'id_estado': item[0],
                            'estado': item[1]
                        })
        if lista_pedido:
            for item in lista_pedido:
                raw_fecha = item[2]
                try:
                    fecha_iso = to_iso_date(raw_fecha)
                except (ValueError, TypeError) as e:
                    fecha_iso = None  
                dicc_pedido_interno.append({
                    'id_solicitud': item[0],
                    'nro_solicitud': item[1],
                    'fecha': fecha_iso,
                    'nombres': item[3],
                    'estado': item[4],
                })

        return render_template('index-pedido-proveedor.html',
                                segment = segment,
                                dicc_pedido_interno = dicc_pedido_interno,
                                dicc_proveedores  = dicc_proveedores,
                                estados = dicc_estados,
                                insumos_js  = insumos_js,
                                modo = modo,
                                dicc_sucursales = dicc_sucursales
                                )
    except Exception as e:
        flash(f'Error en la ruta de index_pedidos_proveedor: {str(e)}', 'error')
        return render_template('index-pedido-proveedor.html',
                           segment = segment,
                           dicc_pedido_interno = [],
                           dicc_proveedores  = [] ,
                           estados = [],
                           modo = modo,
                           insumos_js  = insumos_js,
                           dicc_sucursales = []
                           )
    


#obtener tipo de documento por sucursal
@pedidoprovemod.route('/get-documento-by-sucursal/<int:id_sucursal>')
def get_documento_by_sucursal(id_sucursal):
    tipoDocumentoDao = TipoDocumentoDAO()
    dicc_tipo_documento = []
    try:
        tipo_docu = """PED-EXT"""
        lista_tipo_documento = tipoDocumentoDao.obtener_datos_documento_by_sucursal_por_tipo_docu(id_sucursal,tipo_docu)
        if lista_tipo_documento:
            dicc_tipo_documento = [{'id': td[0], 'descripcion': td[3]} for td in lista_tipo_documento]
            return jsonify(dicc_tipo_documento), 200
        else:
            return jsonify(dicc_tipo_documento), 404
    except Exception as e:
        flash(f'Error al obtener tipo de documento por sucursal: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    

#obtener proveedor por id
@pedidoprovemod.route('/get-proveedor')
def get_proveedor():
    proveedorDao = ProveedorDao()
    proveedor = proveedorDao.getProveedor()
    dicc_proveedor = []
    try:
        if proveedor:
            for item in proveedor:
                dicc_proveedor.append({
                    'id_proveedor': item['id_proveedor'],
                    'ruc': item['ruc'],
                    'razon_social': item['razon_social'],
                    'direccion': item['direccion'],
                    'email': item['email'],
                    'telefono': item['telefono']
                })
            return jsonify(dicc_proveedor), 200
        else:
            return jsonify({'error': 'Proveedor no encontrado'}), 404
    except Exception as e:
        flash(f'Error al obtener proveedor por ID: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    

#obtener pedido proveedor por id
@pedidoprovemod.route('/get-pedido-proveedor')
def get_pedido_proveedor():
    pedido_proveedor_dao = PedidoProveedorDAO()
    try:
        pedidos_proveedor = pedido_proveedor_dao.get_pedidos_proveedor()
        if pedidos_proveedor:
            return jsonify(pedidos_proveedor), 200
        else:
            return jsonify({'error': 'Pedido no obteneido'}), 404
    except Exception as e:
        flash(f'Error al obtener proveedor por ID: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    

##esto es para guardar pedido formato api rest
@pedidoprovemod.route('/registrar-pedido', methods=['POST'])
def registrar_pedido():
    pedido_proveedor_dao = PedidoProveedorDAO()
    errores = []
    try:
        datos = request.get_json()
        accion = datos.get('accion', 'registrar')
        username_creado = session.get('username')

        if not accion:
            return jsonify({ 'error': 'Falta la acción' }), 400
        if accion == "alta":
            id_pedido = datos.get('id_pedido', 0)
            sucursalId = datos.get('sucursalId', 0)
            tipo_docu = datos.get('tipo_docu', '')
            sucursal = datos.get('sucursal', '')
            id_tipo_docu = datos.get('id_tipo_docu', 0)
            id_solicitud = datos.get('id_solicitud') or None
            id_proveedor = datos.get('id_proveedor', 0)
            nroSolicitud = datos.get('nroSolicitud', '')
            id_usuario = datos.get('id_usuario', 0)
            id_estado = datos.get('id_estado', 0)
            fechaEntrega = datos.get('fechaEntrega', '')
            detalle = datos.get('detalle', [])
            force = datos.get('force', False)

            if not id_tipo_docu or not sucursalId  or not id_proveedor  or not id_usuario or not id_estado or not fechaEntrega or not username_creado :
                return jsonify({'error': 'Faltan datos obligatorios'}), 400
            
            for i, item in enumerate(detalle):
                if not item.get('id_insumo') or not item.get('cantidad'):
                    errores.append(f"Falta el código del insumo o la cantidad en el detalle {i+1}")
            if errores:
                return jsonify({'error': 'Errores en el detalle del pedido', 'detalles': errores}), 400
            if not force:
                dup = pedido_proveedor_dao.validar_todo_duplicado(id_proveedor, id_solicitud, fechaEntrega, detalle, 0)

                # en la parte de validar cabecera
                if dup['cabecera']:
                    return jsonify({
                        'status': 'confirm',
                        'msg':    'Ya existe un pedido para este proveedor y fecha de entrega.',
                        'tipo':   'cabecera',
                        'items':  []    # <— incluso vacío
                    }), 409

                # en la parte de validar detalle
                if dup['items']:
                    return jsonify({
                        'status': 'confirm',
                        'msg':    'Algunos ítems ya existen para este proveedor y fecha de entrega:',
                        'tipo':   'detalle',
                        'items':  dup['items']
                    }), 409
                
            # Aquí puedes agregar la lógica para guardar el pedido en la base de datos
            res = pedido_proveedor_dao.insertar_pedido_proveedor(
                    sucursalId,
                    id_tipo_docu,
                    id_solicitud,
                    id_proveedor,
                    id_usuario,
                    id_estado,
                    fechaEntrega,
                    detalle,
                    username_creado,
                    tipo_docu,
                    sucursal
                )
            if res["status"] == "ok":
                    return jsonify({'status': 'ok', 'msg':  res["msg"]}), 200
            else:
                if res.get("type") == "negocio":
                    return jsonify({'status': 'error', 'msg': res["msg"]}), 409  # Conflicto de negocio
                else:
                    return jsonify({'status': 'error', 'msg': res["msg"]}), 500  # Error técnico
        elif accion == "editar":
   
            id_pedido = datos.get('id_pedido', 0)
            sucursalId = datos.get('sucursalId', 0)
            tipo_docu = datos.get('tipo_docu', '')
            sucursal = datos.get('sucursal', '')
            id_tipo_docu = datos.get('id_tipo_docu', 0)
            id_solicitud = datos.get('id_solicitud') or None
            id_proveedor = datos.get('id_proveedor', 0)
            nroSolicitud = datos.get('nroSolicitud', '')
            id_usuario = datos.get('id_usuario', 0)
            id_estado = datos.get('id_estado', 0)
            fechaEntrega = datos.get('fechaEntrega', '')
            detalle = datos.get('detalle', [])
            force = datos.get('force', False)
  

            if not id_pedido or not id_tipo_docu or not sucursalId or not id_proveedor or not id_usuario or not id_estado or not fechaEntrega or not username_creado:
                return jsonify({'error': 'Faltan datos obligatorios'}), 400
            
            for i, item in enumerate(detalle):
                if not item.get('id_insumo') or not item.get('cantidad'):
                    errores.append(f"Falta el código del insumo o la cantidad en el detalle {i+1}")
            if errores:
                return jsonify({'error': 'Errores en el detalle del pedido', 'detalles': errores}), 400
            

            if not force:
       
                dup = pedido_proveedor_dao.validar_todo_duplicado(id_proveedor, id_solicitud, fechaEntrega, detalle, id_pedido)
                # en la parte de validar cabecera
                if dup['cabecera']:
                    return jsonify({
                        'status': 'confirm',
                        'msg':    'Ya existe un pedido para este proveedor y fecha de entrega.',
                        'tipo':   'cabecera',
                        'items':  []    # <— incluso vacío
                    }), 409

                # en la parte de validar detalle
                if dup['items']:
                    return jsonify({
                        'status': 'confirm',
                        'msg':    'Algunos ítems ya existen para este proveedor y fecha de entrega:',
                        'tipo':   'detalle',
                        'items':  dup['items']
                    }), 409
                


            res = pedido_proveedor_dao.editar_pedido_proveedor(
                    id_pedido,
                    sucursalId,
                    id_tipo_docu,
                    id_solicitud,
                    id_proveedor,
                    id_usuario,
                    id_estado,
                    fechaEntrega,
                    detalle,
                    username_creado,
                    tipo_docu,
                    sucursal
                )
            if res["status"] == "ok":
                return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
            else:
                if res.get("type") == "negocio":
                    return jsonify({'status': 'error', 'msg': res["msg"]}), 409
                else:
                    return jsonify({'status': 'error', 'msg': res["msg"]}), 500
    
    except Exception as e:
        print(f"Error al registrar pedido: {e}")
        return jsonify({'error': str(e)}), 500
    return jsonify({'error': 'Acción no reconocida'}), 400
   

#obtener-pedidos-proveedor
@pedidoprovemod.route('/obtener-pedidos-proveedor')
def obtener_pedidos_proveedor():
    pedido_proveedor_dao = PedidoProveedorDAO()
    try:
        pedidos = pedido_proveedor_dao.get_pedidos_proveedor()
        if pedidos:
            return jsonify(pedidos), 200
        else:
            return jsonify({'error': 'No se encontraron pedidos de proveedor'}), 404
    except Exception as e:
        flash(f'Error al obtener pedidos de proveedor: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500

@pedidoprovemod.route('/get-pedido-proveedor-by-id/<int:id>')
def get_pedido_proveedor_by_id(id):
    if not id:
        return jsonify({'error': 'ID de pedido no proporcionado'}), 400
    pedido_proveedor_dao = PedidoProveedorDAO()
    try:
        pedido = pedido_proveedor_dao.get_pedido_proveedor_completo_by_id(id)

        if pedido:
            return jsonify(pedido), 200
        else:
            return jsonify({'error': 'Pedido no encontrado'}), 404
    except Exception as e:
        flash(f'Error al obtener pedido por ID: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500


 
@pedidoprovemod.route('/anular-pedido-proveedor/<int:id>/anular', methods=['PUT'])
def anular_pedido_proveedor(id):
    data = request.get_json() or {}
    id_usuario = data.get('id_usuario')
    username_logeado = session.get('username')
    if not id_usuario or not username_logeado:
        return jsonify({'error': 'Faltan datos para anular el pedido'}), 400
    pedido_proveedor_dao = PedidoProveedorDAO()
    try:
        res = pedido_proveedor_dao.anular_pedido_proveedor(id, id_usuario, username_logeado)
        if res["status"] == "ok":
            return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
        else:
            return jsonify({'status': 'error', 'msg': res["msg"]}), 500
    except Exception as e:
        flash(f'Error al anular el pedido: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500