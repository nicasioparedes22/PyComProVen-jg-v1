from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option
from app.dao.compras.presupuesto_proveedor_dao import PresupuestoProveedorDAO
from app.dao.compras.orden_de_compra_dao import OrdenDeCompraDAO

orden_compra_blueprint = Blueprint('orden_compra', __name__, template_folder='templates')

@orden_compra_blueprint.route('index-orden-compra')
def index_orden_compra():
    segment = get_segment(request)
    dicc_estados = []
    estadoDao = EstadoDao()
    modo = "alta_orden_compra"
    try:
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['creado','aprobado','anular'] ]
        if lista_estados:
               for item in lista_estados:
                   dicc_estados.append({
                        'id_estado': item[0],
                        'estado': item[1]
                        })

        return render_template('index-orden-compra.html',
                                segment = segment,
                                estados = dicc_estados,
                                modo = modo,
                                )
    except Exception as e:
        flash(f"Error al cargar la página: {str(e)}", "danger")
        return render_template('index-orden-compra.html',
                           segment = segment,
                           estados = dicc_estados,
                           modo = modo,
                        )
    
@orden_compra_blueprint.route('get-cotizaciones-aprobadas', methods=['GET'])
def get_cotizaciones_aprobadas():
     PresupuestoProveedor = PresupuestoProveedorDAO()
     try:
        lista = PresupuestoProveedor.obtener_presupuesto_proveedor_aprobada()
        return jsonify({'data': lista}), 200
     except Exception as e:
        flash(f'Error cotizaciones aprobadas : {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500

@orden_compra_blueprint.route('guardar_oc', methods=['POST'])
def guardar_oc():
    data = request.get_json()
    try:
        orden_compra_dao = OrdenDeCompraDAO()
        accion = 'crear' if data.get('modo') == 'alta' else 'editar'
        id_usuario = session.get('id_usuario')
        username_logeado = session.get('username')
        
        if accion == 'crear':
            # Validar si ya existe una orden de compra para la cotización seleccionada
            # falta si se anula igual se puede crear de nuevo la oc con el pedido de compra que fue anulado
            existe_oc = orden_compra_dao.verificar_oc_existente(data.get('id_cotizacion'))
            if existe_oc:
                return jsonify({'error': 'Ya existe una orden de compra para la cotización seleccionada.'}), 400
            resultado = orden_compra_dao.guardar_orden_compra(data, id_usuario, username_logeado)
            if resultado.get('success'):
                return jsonify({'msg': resultado.get('msg')}), 200
            else:
                return jsonify({'error': resultado.get('msg')}), 400
            
    except Exception as e:
        flash(f'Error al guardar orden de compra: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    



@orden_compra_blueprint.route('get-cotizaciones-oc-by-id/<int:id>', methods=['GET'])
def get_cotizaciones_oc_by_id(id):
    if not id:
        return jsonify({'error': 'ID de presupuesto no proporcionado'}), 400
    presupuesto_dao = PresupuestoProveedorDAO()
    try:
        presupuesto = presupuesto_dao.get_presupuesto_by_id(id)
        if presupuesto:
            return jsonify(presupuesto), 200
        else:
            return jsonify({'error': 'Presupuesto no encontrado'}), 404
    except Exception as e:
        flash(f'Error al obtener presupuesto por ID: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    
@orden_compra_blueprint.route('get-sucursales-oc', methods=['GET'])
def get_sucursales_oc():
    orden_compra_dao = OrdenDeCompraDAO()
    try:
        lista = orden_compra_dao.get_all_sucursales_oc()
        return jsonify({'data': lista}), 200
    except Exception as e:
        flash(f'Error al obtener sucursales: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500

@orden_compra_blueprint.route('get-condicion-pago-oc', methods=['GET'])
def get_condicion_pago_oc():
    orden_compra_dao = OrdenDeCompraDAO()
    try:
        lista = orden_compra_dao.get_all_codicion_pago()
        return jsonify({'data': lista}), 200
    except Exception as e:
        flash(f'Error al obtener sucursales: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500


@orden_compra_blueprint.route('get_ordenes_compra', methods=['GET'])
def get_ordenes_compra():
    return "Función para obtener órdenes de compra"

@orden_compra_blueprint.route('get-oc-by-id', methods=['GET'])
def get_oc_by_id():
    return "Función para obtener órdenes de compra"