from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,to_iso_date_comparar,validar_rango_fechas
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option,redondear_guaranies
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.compras.orden_de_compra_dao import OrdenDeCompraDAO
from app.dao.ref_compras.ItemDao import ItemDao
from decimal import Decimal
from app.dao.ref_sistema.SucursalDao import SucursalDao

factura_compra_blueprint = Blueprint('factura_compra', __name__, template_folder='templates')

@factura_compra_blueprint.route('index-factura-compra')
def index_factura_compra():
    segment = get_segment(request)
    dicc_estados = []
    estadoDao = EstadoDao()
    modo = "alta_factura_compra"
    page_title = "Gestionar Facturas de Compra"
    itemDao = ItemDao()
    diccionario_item = []
    dicc_sucursales = []
    sucursal_dao = SucursalDao()



    try:
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['Aprobado','Anulado'] ]
        lista_items = itemDao.getItems()
        lista_sucursales = sucursal_dao.get_all_sucursales()

        if lista_items:
            for item in lista_items:
                diccionario_item.append({
                    'codigo_item': item[0],
                    'descripcion': item[1],
                    'costo': float(item[2]) if item[2] else 0,  # Convertir Decimal a float
                    'codigo_de_barras': item[3],
                    'stock_minimo': float(item[4]) if item[4] else 0,
                    'stock_maximo': float(item[5]) if item[5] else 0,
                    'fecha_vecimiento': str(item[6]) if item[6] else None,  # Convertir date a string
                    'tipo_insumo': item[7],
                    'unidad_medida': item[8],
                    'impuesto_descripcion': item[9],
                    'impuesto_porcentaje': float(item[10]) if item[10] else 0,
                    'categoria': item[11],
                    'marca': item[12],
                    'estado': item[13],
                    'observaciones': item[14],
                    'fecha_alta': str(item[15]) if item[15] else None,  # Convertir date a string
                    'uni_abre': item[16],
                    'requiere_lote': bool(item[17]) if item[17] else False,
                    'id_impuesto': item[18],
                    'divisor_incluido': float(item[19]) if item[19] else None,
                    'factor_aplicacion': float(item[20]) if item[20] else None
                })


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



        if lista_estados:
               for item in lista_estados:
                   dicc_estados.append({
                        'id_estado': item[0],
                        'estado': item[1]
                        })

        return render_template('index-factura-compra.html',
                                segment = segment,
                                estados = dicc_estados,
                                modo = modo,
                                items_disponibles=diccionario_item,  # Pasar directamente
                                page_title = page_title,
                                sucursales = dicc_sucursales,

                                )
    except Exception as e:
        flash(f"Error al cargar la página: {str(e)}", "danger")
        return render_template('index-factura-compra.html',
                            segment = segment,
                            estados = dicc_estados,
                            modo = modo,
                            items_disponibles=diccionario_item,  # Pasar directamente
                            page_title = page_title,
                            sucursales = dicc_sucursales,
                        )
@factura_compra_blueprint.route('get-timbrado-by-prove/<int:id>', methods=['GET'])
def get_timbrado_by_prove(id):
     if not id:
          return jsonify({'error': 'ID de proveedor no proporcionado'}), 400
     factura_compra_dao = FacturaCompraDAO()
     try:
          timbrado = factura_compra_dao.get_timbrado_by_prove(id)
          if timbrado:
               return jsonify({'data':timbrado}), 200
          else:
               return jsonify({'error': 'Timbrado no encontrado o no activo para el proveedor'}), 404
     except Exception as e:
          flash(f'Error al obtener timbrado por ID: {str(e)}', 'error')
          return jsonify({'error': str(e)}), 500
     
#obtener depositos
@factura_compra_blueprint.route('get-depositos-activos/<int:id_sucu>', methods=['GET'])
def get_depositos_activos(id_sucu):
     factura_compra_dao = FacturaCompraDAO()
     
     try:
          depositos = factura_compra_dao.get_depositos_activos(id_sucu)
          if depositos:
               return jsonify({'data':depositos}), 200
          else:
               return jsonify({'error': 'Depositos no encontrados'}), 404
     except Exception as e:
          flash(f'Error al obtener depositos')
          return jsonify({'error': str(e)}), 500
     

#obtener oc 
@factura_compra_blueprint.route('get-ordenes-compra-fact-por-by-id/<int:id>', methods=['GET'])
def get_ordenes_compra_fact_por_by_id(id):
     if not id:
          return jsonify({'error': 'ID de orden de compra no proporcionado'}), 400
     factura_compra_dao = FacturaCompraDAO()
     try:
          ordenes_compra = factura_compra_dao.get_ordenes_compra_fact_por_by_id(id)
          if ordenes_compra:
               return jsonify({'data': ordenes_compra}), 200
          else:
               return jsonify({'error': 'Ordenes de compra no encontradas'}), 404
     except Exception as e:
          flash(f'Error al obtener ordenes de compra')
          return jsonify({'error': str(e)}), 500
     

#metodo registrar facturas 
#metodo registrar facturas 
@factura_compra_blueprint.route('registrar-factura', methods=['POST'])
def registrar_factura():
    data = request.get_json()
    id_usuario = session.get('id_usuario')
    username_logeado = session.get('username')

    if not data:
        return jsonify({'error': 'Datos no proporcionados'}), 400

    errores = {}
    sin_oc = bool(data.get('sin_oc', False))

    campos_requeridos = [
            'nro_factura',
            'fecha_emision',
            'fecha_recepcion',
            'id_condicion_pago',
            'id_metodo_pago',
            'items',
            'nro_timbrado',
            'fecha_vigencia_timbrado'
        ]
    
    if not sin_oc:
        campos_requeridos.append('id_orden_compra')
    else:
        campos_requeridos.extend(['id_proveedor', 'id_sucursal'])

    for campo in campos_requeridos:
        if campo not in data or data[campo] in [None, '', []]:
            errores[campo] = 'Este campo es requerido'

    es_factura_electronica = bool(data.get('es_factura_electronica', False))
    fecha_vigencia_timbrado = data.get('fecha_vigencia_timbrado')
    fecha_vencimiento_timbrado = data.get('fecha_vencimiento_timbrado')

    if not es_factura_electronica:
        if not fecha_vencimiento_timbrado:
            errores['fecha_vencimiento_timbrado'] = 'Este campo es requerido para factura no electrónica.'

    # Validar cantidad de cuotas si la condición de pago es 2 (Crédito)
    if 'id_condicion_pago' in data and data.get('id_condicion_pago') == 2:
        if 'cantidad_cuotas' not in data or not data.get('cantidad_cuotas'):
            errores['cantidad_cuotas'] = 'La cantidad de cuotas es obligatoria para pagos a crédito.'
        if 'intervalo_dias' not in data or not data.get('intervalo_dias'):
            errores['intervalo_dias'] = 'El intervalo de días es obligatorio para pagos a crédito.'

    # Validar fechas principales
    fecha_emision = data.get('fecha_emision')
    fecha_recepcion = data.get('fecha_recepcion')

    if fecha_emision and fecha_recepcion:
        if to_iso_date_comparar(fecha_recepcion) < to_iso_date_comparar(fecha_emision):
            errores['fecha_recepcion'] = 'La fecha de recepción no puede ser anterior a la fecha de emisión.'

    # Validar fechas de timbrado
# Validar fechas de timbrado solo para factura no electrónica
   # VALIDAR RANGO DE TIMBRADO (APLICA A TODOS)
    if fecha_vigencia_timbrado and fecha_emision:
        if to_iso_date_comparar(fecha_emision) < to_iso_date_comparar(fecha_vigencia_timbrado):
            errores['fecha_emision'] = 'La fecha de emisión no puede ser anterior a la vigencia del timbrado.'

    # VALIDAR VENCIMIENTO SOLO SI EXISTE (factura física)
    if fecha_vigencia_timbrado and fecha_vencimiento_timbrado:
        if to_iso_date_comparar(fecha_vencimiento_timbrado) < to_iso_date_comparar(fecha_vigencia_timbrado):
            errores['fecha_vencimiento_timbrado'] = 'La fecha de vencimiento del timbrado no puede ser anterior a la vigencia.'

        if fecha_emision and to_iso_date_comparar(fecha_emision) > to_iso_date_comparar(fecha_vencimiento_timbrado):
            errores['fecha_emision'] = 'La fecha de emisión no puede ser posterior al vencimiento del timbrado.'
    if errores:
        return jsonify({'error': errores}), 400


    if sin_oc:
        if not data.get('id_proveedor') or int(data.get('id_proveedor', 0)) == 0:
            errores['id_proveedor'] = 'Debe seleccionar un proveedor'

        if not data.get('id_sucursal') or int(data.get('id_sucursal', 0)) == 0:
            errores['id_sucursal'] = 'Debe seleccionar una sucursal'

    # validar items
    if 'items' in data and isinstance(data['items'], list):
        for index, item in enumerate(data['items']):
            item_campos_requeridos = [
                'codigo_item',
                'cantidad_recibida',
                'precio_unitario',
                'fecha_vencimiento',
                'id_deposito',
                'id_impuesto',
                'porcentaje'
            ]

            if item.get('requiere_lote') is True:
                item_campos_requeridos.append('lote')

            for campo in item_campos_requeridos:
                if item.get(campo) in [None, '', []]:
                    errores[f"items[{index}].{campo}"] = f"El campo '{campo}' es obligatorio en el ítem {index + 1}."
    else:
        errores['items'] = "Debe proporcionar al menos un ítem válido."

    if errores:
        return jsonify({'success': False, 'errors': errores}), 400

    try:
        factura_compra = FacturaCompraDAO()

        existe_factura = factura_compra.verificar_factura_existente(
            data.get('nro_factura'),
            data.get('id_proveedor')
        )

        if existe_factura:
            return jsonify({
                'success': False,
                'errors': 'Ya existe una factura con ese número para el proveedor seleccionado.',
                'nro_factura': data.get('nro_factura')
            }), 400
      
        resultado = factura_compra.registrar_factura(data, id_usuario, username_logeado)

        if resultado['success'] is True:
            return jsonify({
                'success': True,
                'msg': resultado['message'],
                'nro_factura': resultado['nro_factura']
            }), 200
        else:
            return jsonify({
                'success': False,
                'errors': resultado['message'],
                'nro_factura': resultado['nro_factura']
            }), 400

    except Exception as e:
        flash(f'Error al registrar la factura: {str(e)}')
        return jsonify({
            'error': False,
            'errors': f'Error al registrar la factura: {str(e)}'
        }), 500
#ruta para consultar facturas
@factura_compra_blueprint.route('consultar-facturas')
def consultar_facturas():
     segment = get_segment(request)
     modo = "consulta_factura_compra"
     return render_template('index-consultar-factura-compra.html',
                               segment = segment,
                               modo = modo,
                               )


@factura_compra_blueprint.route('facturas-registradas', methods=['GET'])
def get_facturas_registradas():
    """API para obtener todas las facturas registradas con su estado de pago"""
    factura_compra_dao = FacturaCompraDAO()
    try:
        facturas = factura_compra_dao.get_facturas_con_estado_pago()
        print(facturas)

        return jsonify({'data': facturas}), 200
    except Exception as e:
        return jsonify({'error': f'Error al obtener facturas: {str(e)}'}), 500
    

@factura_compra_blueprint.route('proveedores-facturas', methods=['GET'])
def get_proveedores_con_facturas():
    """Obtener proveedores que tienen facturas registradas"""
    factura_compra_dao = FacturaCompraDAO()
    try:
        proveedores = factura_compra_dao.get_proveedores_con_facturas()
        return jsonify({'data': proveedores}), 200
    except Exception as e:
        return jsonify({'error': f'Error al obtener proveedores: {str(e)}'}), 500



@factura_compra_blueprint.route('validar-anulacion/<int:factura_id>', methods=['GET'])
def validar_anulacion_factura(factura_id):
    """Validar si una factura puede ser anulada (sin pagos realizados)"""
    if not factura_id:
        return jsonify({'error': 'ID de factura no proporcionado'}), 400
    
    factura_compra_dao = FacturaCompraDAO()
    try:
        validacion = factura_compra_dao.validar_puede_anular(factura_id)
        return jsonify(validacion), 200
    except Exception as e:
        return jsonify({'error': f'Error al validar anulación: {str(e)}'}), 500

@factura_compra_blueprint.route('api/anular-factura/<int:factura_id>', methods=['POST'])
def anular_factura(factura_id):
    """Anular factura de compra (solo si no tiene pagos)"""
    if not factura_id:
        return jsonify({'error': 'ID de factura no proporcionado'}), 400
    
    data = request.get_json()
    motivo_anulacion = data.get('motivo', 'Sin motivo especificado')
    id_usuario = session.get('id_usuario')
    username_logeado = session.get('username')
    
    factura_compra_dao = FacturaCompraDAO()
    try:
        # Primero validar que se puede anular
        validacion = factura_compra_dao.validar_puede_anular(factura_id)
        
        if not validacion['puede_anular']:
            return jsonify({
                'success': False, 
                'message': validacion['mensaje'],
                'requiere_nota_credito': True
            }), 400
        
        # Proceder con la anulación
        resultado = factura_compra_dao.anular_factura(
            factura_id, 
            motivo_anulacion, 
            id_usuario, 
            username_logeado
        )
        
        if resultado['success']:
            return jsonify({
                'success': True,
                'message': resultado['message'],
                'nro_factura': resultado['nro_factura']
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': resultado['message']
            }), 400
            
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': f'Error al anular factura: {str(e)}'
        }), 500
    
#ruta para editar facturas
@factura_compra_blueprint.route('ver-detalle-factura/<int:factura_id>', methods=['GET'])
def ver_detalle_factura(factura_id):
    
    """Obtener detalle completo de una factura específica"""
    if not factura_id:
        return jsonify({'error': 'ID de factura no proporcionado'}), 400
    factura_compra_dao = FacturaCompraDAO()
    try:
        detalle = factura_compra_dao.get_detalle_factura_por_id(factura_id)
        if detalle:
            return jsonify({'success': True, 'data': detalle}), 200
        else:
            return jsonify({'success': False, 'message': 'Factura no encontrada'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error al obtener detalle: {str(e)}'}), 500
    


@factura_compra_blueprint.route('get-opciones-pago-factura', methods=['GET'])
def get_opciones_pago_factura():
    factura_compra_dao = FacturaCompraDAO()
    try:
        resultado = factura_compra_dao.get_opciones_cuotas_intervalos()
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error al obtener opciones de pago: {str(e)}'
        }), 500