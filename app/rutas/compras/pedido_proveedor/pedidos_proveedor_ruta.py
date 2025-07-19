from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.compras.PedidosInternosDAO import PedidosInternosDAO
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
    modo = "alta"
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
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in [ 'pendiente','generado']]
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
        lista_tipo_documento = tipoDocumentoDao.obtener_datos_documento_by_sucursal(id_sucursal,tipo_docu)
        print(f"Tipo de documento por sucursal: {lista_tipo_documento}")
        if lista_tipo_documento:
            dicc_tipo_documento = [{'id': td[0], 'descripcion': td[3]} for td in lista_tipo_documento]
            return jsonify(dicc_tipo_documento), 200
        else:
            return jsonify(dicc_tipo_documento), 404
    except Exception as e:
        flash(f'Error al obtener tipo de documento por sucursal: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500

