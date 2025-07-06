from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.dao.ref_sistema.GerenciaDao import GerenciaDao
from app.dao.ref_sistema.DepartamentoDao import DepartamentoDao
from app.dao.ref_sistema.CargoDao import CargoDao
from app.dao.ref_sistema.PersonaDao import PersonaDao
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.compras.PedidosInternosDAO import PedidosInternosDAO




pedidointmod = Blueprint('pedidointmod', __name__, template_folder='templates')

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

    try:
        listar_funcio = funcDao.getFuncionarios()
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in [ 'pendiente']]
        lista_items = itemDao.getItems()
        lista_items = itemDao.getItems()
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
                    'fecha_alta': item[15]
                    })
        insumos_js = [to_option(i) for i in diccionario_item]   # «diccionario_item» es tu lista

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
                dicc_pedido_interno.append({
                    'id_solicitud': item[0],
                    'nro_solicitud': item[1]
                })
        print(insumos_js)
        return render_template('index-pedidos-interno.html',
                           segment = segment,
                           dicc_pedido_interno = dicc_pedido_interno,
                           dicc_funcionarios  = dicc_funcionarios,
                           estados = dicc_estados,
                           insumos_js  = insumos_js,
                           modo = modo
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
        "text": f'{i["descripcion"]} ({i["marca"]})'
    }


##esto es para gaurdar pedido
@pedidointmod.route('/save_pedido_interno', methods=['POST'])
def save_pedido_interno():
    try:
        data = request.get_json()
        accion = data.get("accion")

        if not accion:
            return jsonify({ 'error': 'Falta la acción' }), 400
        
        if accion == "alta":
            nroSolcitud = data.get("nroSolicitud", "")
            id_funcionario =data.get("id_funcionario")
            id_estado      = data.get("id_estado")
            fechaEntrega   = data.get("fechaEntrega")
            id_usuario     = data.get("id_usuario")
            detalle        = data.get("detalle", [])
            
            errores = []
            if not id_funcionario:
                errores.append("Falta seleccionar funcionario")
            if not id_estado:
                errores.append("Falta seleccionar estado")
            if not fechaEntrega:
                errores.append("Falta Fecha Entrega")
            if not detalle or not isinstance(detalle, list) or len(detalle) == 0:
                errores.append("Falta detalle o esta vacio")
            
            for i, item in enumerate(detalle):
                if not item.get("id_insumo"):
                    errores.append(f"Falta isnumo en el detalle")
                if not item.get("cantidad"):
                    errores.append(f"Falta cantidad en el datella")
                
            if errores:
                return jsonify({'error': 'Validacion fallido', 'detalle':errores}), 400
            
            return jsonify({'status': 'ok', 'msg': 'Validación correcta, listo para guardar'}), 200
        
        else:
            return jsonify({'error': 'Acción no soportada'}), 400

    except Exception as e:
        print(f"Error en save_pedido_interno: {str(e)}")
        return jsonify({'error': 'Error al procesar solicitud'}), 500

