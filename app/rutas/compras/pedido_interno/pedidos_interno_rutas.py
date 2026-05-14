from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.compras.PedidosInternosDAO import PedidosInternosDAO
from app.dao.ref_sistema.MatrizAprobadoresDAO import MatrizAprobadoresDAO
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date




pedidointmod = Blueprint('pedidointmod', __name__, template_folder='templates')

ESTADO_PENDIENTE = 5
TIPO_PROCESO = "sol_pedido_interno"

@pedidointmod.route('index-pedidos-interno')
def index_pedidos_interno():
    segment = get_segment(request)
    dicc_pedido_interno = []
    dicc_funcionarios = []
    dicc_estados = []
    diccionario_item = []
    modo = "alta"
    pedidoInterno = PedidosInternosDAO()
    funcDao = FuncionarioDao()
    estadoDao = EstadoDao()
    itemDao = ItemDao()
    page_title = "Gestionar Pedidos Internos"

    try:
        listar_funcio = funcDao.getFuncionarios()
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in [ 'pendiente','utilizado','aprobado','anular']]
        lista_items = itemDao.getItemsSinPT()

        if lista_items:
            for item in lista_items:
                # solo los items que son diferente a tipo de insumo 'Producto a Producir'
                if item[7] != 'Producto a Producir':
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
        insumos_js = [to_option(i) for i in diccionario_item]   # «diccionario_item» es tu lista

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
        if listar_funcio:
            for item in listar_funcio:
                dicc_funcionarios.append({
                    'funcionario_id': item[0],
                    'id_persona': item[1],
                    'nombres': item[2],
                    'apellidos': item[3],
                    'nro_legajo': item[4],
                    'fecha_ingreso': item[5],
                    'fecha_egreso': item[6],
                    'estado': item[7],
                    'es_jefe': item[8],
                    'es_gerente': item[9],
                    'id_gerencia': item[10],
                    'nombre_gerencia': item[11],
                    'id_departamento': item[12],
                    'nombre_departamento': item[13],
                    'id_cargo': item[14],
                    'nombre_cargo': item[15],
                    'es_gerente_general': item[16],
                    'cedula': item[17],
                    'id_sucursal': item[18],
                    'nombre_sucursal': item[19]
                })

        lista_pedido = pedidoInterno.getPedidoInternos()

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

        return render_template('index-pedidos-interno.html',
                           segment = segment,
                           dicc_pedido_interno = dicc_pedido_interno,
                           dicc_funcionarios  = dicc_funcionarios,
                           estados = dicc_estados,
                           insumos_js  = insumos_js,
                           modo = modo,
                           page_title = page_title
                           )
    except Exception as e:
        flash(f'Error en la ruta de inde_pedido_interno: {str(e)}', 'error')
        return render_template('index-pedidos-interno.html',
                           segment = segment,
                           dicc_pedido_interno = [],
                           dicc_funcionarios  = [] ,
                           estados = [],
                           modo = modo,
                           insumos_js  = insumos_js,
                           )


def to_option(i):
    """Convierte un registro de la BD en un dict apto para el <select>."""
    return {
        "id":   i["codigo_item"],
        "text": f'{i["descripcion"]} ({i["marca"]})',
        "uni_abre": f'({i["uni_abre"]}) {i["unidad_medida"]}'  # Correcto
    }

##esto es para recuperar pedidos internos 
@pedidointmod.route('/list-pedidos-internos', methods = ['GET'])
def list_pedidos_internos():
    dicc_pedido_interno = []
    pedidoInterno = PedidosInternosDAO()
    try:
        lista_pedido = pedidoInterno.getPedidoInternos()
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
                    'funcionario_registro': item[5],
                    'observacion_saldo': item[6] if item[6] else ''
                })
        return jsonify(dicc_pedido_interno), 200
    except Exception as e:
        print(f"Error en save_pedido_interno: {str(e)}")
        return jsonify({'error': 'Error al procesar solicitud'}), 500



##esto es para guardar pedido formato api rest
@pedidointmod.route('/save-pedido-interno', methods=['POST'])
def save_pedido_interno():
    try:
        data = request.get_json()
        accion = data.get("accion")


        if not accion:
            return jsonify({ 'error': 'Falta la acción' }), 400
        
        if accion == "alta":
            
            id_solicitud = data.get("id_solicitud", 0)
            nroSolcitud = data.get("nroSolicitud", "")
            id_funcionario =data.get("id_funcionario")
            id_estado      = data.get("id_estado",0)
            fechaEntrega   = data.get("fechaEntrega")
            id_usuario     = data.get("id_usuario")
            detalle        = data.get("detalle", [])
            
            errores = []
            if not id_funcionario:
                errores.append("Falta seleccionar funcionario")
            if not id_estado :
                errores.append("Falta seleccionar estado")

            if not fechaEntrega:
                errores.append("Falta Fecha Entrega")
            if not detalle or not isinstance(detalle, list) or len(detalle) == 0:
                errores.append("Falta detalle o esta vacio")

            if id_estado != "5":
                errores.append("El estado debe ser Pendiente")

            
            for i, item in enumerate(detalle):
                if not item.get("id_insumo"):
                    errores.append(f"Falta isnumo en el detalle")
                if not item.get("cantidad"):
                    errores.append(f"Falta cantidad en el datella")
                
            if errores:
                return jsonify({'error': 'Validacion fallido', 'detalle':errores}), 400
            
            ##obtener el el funcionario que creo el pedido 
            funcionario_id  = session.get('funcionario_id')


            dao = PedidosInternosDAO()
            if id_solicitud == 0:
                res = dao.insertarPedidoInterno(
                        id_funcionario,
                        id_estado,
                        fechaEntrega,
                        id_usuario,
                        detalle,
                        funcionario_id
                    )
                if res["status"] == "ok":
                    return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
                else:
                    if res.get("type") == "negocio":
                        return jsonify({'status': 'error', 'msg': res["msg"]}), 409  # Conflicto de negocio
                    else:
                        return jsonify({'status': 'error', 'msg': res["msg"]}), 500  # Error técnico
            else:
                   # Modificación
                res = dao.updatePedidoInterno(
                    id_solicitud,
                    nroSolcitud,
                    id_funcionario,
                    id_estado,
                    fechaEntrega,
                    id_usuario,
                    detalle
                )
                if res["status"] == "ok":
                    return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
                else:
                    if res.get("type") == "negocio":
                        return jsonify({'status': 'error', 'msg': res["msg"]}), 409
                    else:
                        return jsonify({'status': 'error', 'msg': res["msg"]}), 500
                

        else:
                return jsonify({'status': 'error', 'msg': 'Acción no soportada'}), 400

    except Exception as e:
        print(f"Error en save_pedido_interno: {str(e)}")
        return jsonify({'error': 'Error al procesar solicitud'}), 500


@pedidointmod.route('/get-pedido-interno-by-id', methods=['GET'])
def get_pedido_interno_by_id():
    try:
        # 1) Leer id_solicitud de la URL: /...?id_solicitud=123
        id_solicitud = request.args.get('id_solicitud', type=int)
        if not id_solicitud:
            return jsonify(error='Falta id_solicitud'), 400

        # 2) Instanciar DAOs y recuperar datos
        pedDao = PedidosInternosDAO()
        matDao = MatrizAprobadoresDAO()
        pedido = pedDao.get_by_id(id_solicitud)
        if not pedido:
            return jsonify(error='No existe esa solicitud'), 404

        detalle_rows = pedDao.get_detalle(id_solicitud)

         # Convertir fecha para el date-picker
        try:
            pedido['fecha_entrega'] = to_iso_date(pedido.get('fecha_entrega'))
        except (ValueError, TypeError) as e:
            return jsonify(status='error', msg=str(e)), 400
        # 3) Obtener lista de aprobadores para este solicitante y proceso
        print(f" pedid funcionario credor id: { pedido['id_funcionario_creador_pedido']}")

        aprobadores = matDao.get_approvers(
            pedido['id_funcionario_creador_pedido'],
            TIPO_PROCESO
        )

        # 4) Calcular permisos modificar ver que utilizar el u
        user_id     = session.get('funcionario_id')
        is_pendiente = (pedido['id_estado'] == ESTADO_PENDIENTE)
        can_modificar = is_pendiente
        can_approve   = is_pendiente and (user_id in aprobadores)

        # 5) Devolver todo en JSON
        return jsonify({
            'pedido'      : pedido,
            'detalle'     : detalle_rows,
            'aprobadores' : aprobadores,
            'can_modify'  : can_modificar,
            'can_approve' : can_approve
        })

    except Exception as e:
        # Registrar el error y devolver un 500 genérico
        print(f"Error en save_pedido_interno: {str(e)}")
        return jsonify(error='Error interno del servidor'), 500
    
@pedidointmod.route('/pedido_interno/<int:id>/anular', methods=['PUT'])
def anular_pedido_interno(id):
    data = request.get_json() or {}
    id_usuario = data.get('id_usuario')
    user_id  = session.get('funcionario_id')
    if not id_usuario:
        return jsonify(msg='Falta id_usuario'), 400
    
    dao_pedido = PedidosInternosDAO()
    matDao = MatrizAprobadoresDAO()
    # 1) Verifico que exista y esté pendiente

    pedido = dao_pedido.get_by_id(id)
    if not pedido or pedido['id_estado'] != ESTADO_PENDIENTE:
        return jsonify(msg='No se puede anular este pedido', type='negocio'), 400
    # 2) Verifico que el usuario tenga permiso
    aprobadores = matDao.get_approvers(pedido['id_funcionario_creador_pedido'], TIPO_PROCESO)
    if user_id not in aprobadores:
        return jsonify(msg='No tienes permiso para anular', type='negocio'), 403
   # 3) Llamo al DAO que hace el UPDATE
    res = dao_pedido.anularPedidoInterno(id, id_usuario,user_id)

    if res["status"] == "ok":
        return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
    else:
        if res.get("type") == "negocio":
            return jsonify({'status': 'error', 'msg': res["msg"]}), 409
        else:
            return jsonify({'status': 'error', 'msg': res["msg"]}), 500



@pedidointmod.route('/pedido_interno/<int:id>/aprobar', methods=['PUT'])
def aprobar_pedido_interno(id):
    data = request.get_json() or {}
    id_usuario = data.get('id_usuario')
    user_id  = session.get('funcionario_id')

    if not id_usuario:
        return jsonify(msg='Falta id_usuario'), 400
      # 1) Verifico que exista y esté pendiente
    dao_pedido = PedidosInternosDAO()
    matDao = MatrizAprobadoresDAO()

    pedido = dao_pedido.get_by_id(id)
    if not pedido or pedido['id_estado'] != ESTADO_PENDIENTE:
        return jsonify(msg='No se puede aprobar este pedido', type='negocio'), 409
    
    # 2) Verifico que el usuario tenga permiso
    aprobadores = matDao.get_approvers(pedido['id_funcionario_creador_pedido'], TIPO_PROCESO)

    if user_id not in aprobadores:
        return jsonify(msg='No tienes permiso para aprobar', type='negocio'), 403
   
   # 3) Llamo al DAO que hace el UPDATE
    res = dao_pedido.aprobarPedidoInterno(id, id_usuario, user_id)

    if res["status"] == "ok":
        return jsonify({'status': 'ok', 'msg': res["msg"]}), 200
    else:
        if res.get("type") == "negocio":
            return jsonify({'status': 'error', 'msg': res["msg"]}), 409
        else:
            return jsonify({'status': 'error', 'msg': res["msg"]}), 500



    
    
    
    

