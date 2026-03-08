from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,fecha_hora_actual_gmt,validar_rango_fechas
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option
from app.dao.compras.presupuesto_proveedor_dao import PresupuestoProveedorDAO
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.ref_sistema.MatrizAprobadoresDAO import MatrizAprobadoresDAO

presupuesto_proveedor_blueprint = Blueprint('presupuesto_proveedor', __name__, template_folder='templates')
TIPO_PROCESO_PRESUPUESTO = "apr_presupuesto"

@presupuesto_proveedor_blueprint.route('index-presupuesto-proveedor')
def index_presupuesto_proveedor():
    segment = get_segment(request)
    dicc_estados = []
    modo = "alta_pedido_proveedor"
    page_title = "Gestionar Presupuestos de Proveedor"
    estadoDao = EstadoDao()
    fecha_actual, hora = fecha_hora_actual_gmt(-3)

    try:
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['creado','aprobado','anular'] ]
        if lista_estados:
               for item in lista_estados:
                   dicc_estados.append({
                        'id_estado': item[0],
                        'estado': item[1]
                        })

        return render_template('index-presupuesto-proveedor.html',
                                segment = segment,
                                estados = dicc_estados,
                                modo = modo,
                                page_title = page_title,
                                fecha_actual = fecha_actual,
                                )
    except Exception as e:
        flash(f"Error al cargar la página: {str(e)}", "danger")
        return render_template('index-presupuesto-proveedor.html',
                           segment = segment,
                           estados = dicc_estados,
                           modo = modo,
                           fecha_actual = fecha_actual,
                           page_title = page_title
                        )
   

#obtener todos los presupuestos proveedores
@presupuesto_proveedor_blueprint.route('/get-presupuesto-proveedor')
def get_presupuesto_proveedor():
     try:
          presupuesto_dao = PresupuestoProveedorDAO()
          lista = presupuesto_dao.obtener_presupuesto_proveedor()
          return jsonify({'data': lista}), 200
     except Exception as e:
          flash(f'Error presupuestos : {str(e)}', 'error')
          return jsonify({'error': str(e)}), 500
     
@presupuesto_proveedor_blueprint.route('/get-pedido-presu-proveedor-by-id/<int:id>')
def get_pedido_presu_proveedor_by_id(id):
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
        return jsonify({'errore': str(e)}), 500
     



@presupuesto_proveedor_blueprint.route('/get-presupuesto-by-id/<int:id>')
def get_presupuesto_by_id(id):
    if not id:
        return jsonify({'error': 'ID de presupuesto no proporcionado'}), 400
    presupuesto_dao = PresupuestoProveedorDAO()
    matriz_dao = MatrizAprobadoresDAO() # Instanciamos el DAO de la matriz
    try:
        presupuesto = presupuesto_dao.get_presupuesto_by_id(id)
        if presupuesto:
            # LÓGICA DE PERMISO
            user_id_logueado = session.get('funcionario_id')
            # Buscamos quiénes son los autorizados para este proceso (debe retornar [10])
            aprobadores_autorizados = matriz_dao.get_presupuesto_aprobador(TIPO_PROCESO_PRESUPUESTO)
            print(aprobadores_autorizados)
            # Verificamos si el que está usando la PC es el Gerente
            can_approve = (user_id_logueado in aprobadores_autorizados)
            presupuesto['can_approve'] = (user_id_logueado in aprobadores_autorizados)
   
            return jsonify(presupuesto), 200
        else:
            return jsonify({'error': 'Presupuesto no encontrado'}), 404
    except Exception as e:
        flash(f'Error al obtener presupuesto por ID: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    







@presupuesto_proveedor_blueprint.route('/registrar-cotizacion', methods=['POST'])
def registrar_cotizacion():
    try:
        pedido_proveedor_dao = PresupuestoProveedorDAO()
        if request.method == 'POST':
            datos = request.get_json()
            accion = datos.get('accion')
            username_creado = session.get('username')
            id_usuario = session.get('id_usuario', 0)
       
            if not accion:
                return jsonify({ 'error': 'Falta la acción' }), 400
            if accion == "alta":
                pedido_presupuesto_id = datos.get('pedido_presupuesto_id', 0)
                nro_presupuesto = datos.get('nro_presupuesto', 0)
                id_proveedor = datos.get('id_proveedor', 0)
                pedido_compra_id = datos.get('pedido_compra_id', 0)
                estado_id = datos.get('estado_id', '')
                fecha_vigencia = datos.get('fecha_vigencia', '')
                fecha_vencimiento = datos.get('fecha_vencimiento', '')
                fecha_entrega = datos.get('fecha_entrega', '')
                observacion = datos.get('observacion', '')
                id_solicitud = int(datos.get('id_solicitud') or 0)
                detalle = datos.get('detalle', [])
              
          

                if not validar_rango_fechas(fecha_entrega, fecha_vigencia, fecha_vencimiento):
                    return jsonify({ 'error': 'La fecha de entrega no puede ser menor a la fecha de vigencia ni mayor a la fecha de vencimiento.' }), 400

                pedido_presu = pedido_proveedor_dao.registrar_cotizacion(
                    pedido_presupuesto_id,
                    nro_presupuesto,
                    id_proveedor,
                    pedido_compra_id,
                    estado_id,
                    fecha_vigencia,
                    fecha_vencimiento,
                    fecha_entrega,
                    observacion,
                    id_solicitud,
                    detalle,
                    username_creado,
                    id_usuario
                )
                if pedido_presu:
                    return jsonify(pedido_presu), 200
                else:
                    return jsonify({'error': 'Pedido no encontrado'}), 404
                
            if accion == "editar":
                pedido_presupuesto_id = datos.get('pedido_presupuesto_id', 0)
                nro_presupuesto = datos.get('nro_presupuesto', 0)
                id_proveedor = datos.get('id_proveedor', 0)
                pedido_compra_id = datos.get('pedido_compra_id', 0)
                estado_id = datos.get('estado_id', '')
                fecha_vigencia = datos.get('fecha_vigencia', '')
                fecha_vencimiento = datos.get('fecha_vencimiento', '')
                fecha_entrega = datos.get('fecha_entrega', '')
                observacion = datos.get('observacion', '')
                id_solicitud = int(datos.get('id_solicitud') or 0)
                detalle = datos.get('detalle', [])


                pedido_presu = pedido_proveedor_dao.actualizar_cotizacion(
                    pedido_presupuesto_id,
                    nro_presupuesto,
                    id_proveedor,
                    pedido_compra_id,
                    estado_id,
                    fecha_vigencia,
                    fecha_vencimiento,
                    fecha_entrega,
                    observacion,
                    id_solicitud,
                    detalle,
                    username_creado,
                    id_usuario
                )
                
                if pedido_presu:
                    return jsonify(pedido_presu), 200
                else:
                    return jsonify({'error': 'Pedido no encontrado'}), 404
                
            if accion == "aprobar":
                pedido_presupuesto_id = datos.get('pedido_presupuesto_id', 0)
                nro_presupuesto = datos.get('nro_presupuesto', 0)
                id_proveedor = datos.get('id_proveedor', 0)
                pedido_compra_id = datos.get('pedido_compra_id', 0)
                estado_id = datos.get('estado_id', '')
                fecha_vigencia = datos.get('fecha_vigencia', '')
                fecha_vencimiento = datos.get('fecha_vencimiento', '')
                fecha_entrega = datos.get('fecha_entrega', '')
                observacion = datos.get('observacion', '')
                id_solicitud = int(datos.get('id_solicitud') or 0)

                id_estado = 3 #aprobado
                
                pedido_presu = pedido_proveedor_dao.actualizar_estado(pedido_presupuesto_id,id_estado)
                if pedido_presu:
                    return jsonify(pedido_presu), 200
                else:
                    return jsonify(pedido_presu), 404
                
            if accion == "anular":
                pedido_presupuesto_id = datos.get('pedido_presupuesto_id', 0)
                nro_presupuesto = datos.get('nro_presupuesto', 0)
                id_proveedor = datos.get('id_proveedor', 0)
                pedido_compra_id = datos.get('pedido_compra_id', 0)
                estado_id = datos.get('estado_id', '')
                fecha_vigencia = datos.get('fecha_vigencia', '')
                fecha_vencimiento = datos.get('fecha_vencimiento', '')
                fecha_entrega = datos.get('fecha_entrega', '')
                observacion = datos.get('observacion', '')
                id_solicitud = int(datos.get('id_solicitud') or 0)

                id_estado = 4 #anulado
                
                pedido_presu = pedido_proveedor_dao.actualizar_estado(pedido_presupuesto_id,id_estado)
                if pedido_presu:
                    return jsonify(pedido_presu), 200
                else:
                    return jsonify(pedido_presu), 404


                

    except Exception as e:
        flash(f'Error al registrar cotización: {str(e)}', 'error')
        return jsonify({'error': str(e)}), 500
    



         
    

