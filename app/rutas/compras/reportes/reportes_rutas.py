from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash, make_response
from app.router import get_segment
from datetime import datetime
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.compras.orden_de_compra_dao import OrdenDeCompraDAO
from app.dao.compras.nota_credito_debito_dao  import NotaCreditoDebitoDao
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.compras.presupuesto_proveedor_dao import PresupuestoProveedorDAO
from app.dao.ref_compras.ProveedorDao import ProveedorDao
from weasyprint import HTML
import io

reportes_compras_bp = Blueprint('reportes_compras', __name__, template_folder='templates')

@reportes_compras_bp.route('index-reportes-compras')
def index_reportes_compras():
    """Página principal de reportes de compras"""
    segmento = get_segment(request)
    page_title = "Reportes de Compras"
    modo = "consulta_reportes"
    
    # Obtener estados para filtros
    estado_dao = EstadoDao()
    proveedor_dao = ProveedorDao()

    dicc_proveedores = proveedor_dao.getProveedor()


    lista_estados_sin_filtro = estado_dao.getEstado()
    
    # Filtrar solo estados relevantes para compras
    dicc_estados = []
    lista_estados = [item for item in lista_estados_sin_filtro if item[1].lower() in ['pendiente', 'aprobado', 'anulado', 'confirmado']]
    
    if lista_estados:
        for est in lista_estados:
            dicc_estados.append({'id': est[0], 'descripcion': est[1]})
    else:
        dicc_estados.append({'id': 0, 'descripcion': 'No hay estados cargados'})
    
    # Tipos de reportes disponibles
    tipos_reportes = [
        {'id': 'factura_compra', 'nombre': 'Facturas de Compra'},
        {'id': 'orden_compra', 'nombre': 'Órdenes de Compra'},
        {'id': 'nota_credito', 'nombre': 'Notas de Crédito'},
        {'id': 'nota_debito', 'nombre': 'Notas de Débito'},
        {'id': 'pedido_proveedor', 'nombre': 'Pedidos a Proveedores'},
        {'id': 'presupuesto_proveedor', 'nombre': 'Presupuestos de Proveedores'}
    ]
    
    return render_template('index-reportes-compras.html',
                         segment=segmento,
                         page_title=page_title,
                         modo=modo,
                         estados=dicc_estados,
                         tipos_reportes=tipos_reportes,
                         proveedores = dicc_proveedores)


@reportes_compras_bp.route('obtener-datos-reporte', methods=['POST'])
def obtener_datos_reporte():
    """Obtiene los datos según el tipo de reporte y filtros seleccionados"""
    try:
        data = request.get_json()
        tipo_reporte = data.get('tipo_reporte')
        fecha_desde = data.get('fecha_desde')
        fecha_hasta = data.get('fecha_hasta')
        id_estado = data.get('id_estado')
        id_proveedor = data.get('id_proveedor')


       
        if not tipo_reporte:
            return jsonify({
                'success': False,
                'message': 'Debe seleccionar un tipo de reporte'
            }), 400

        datos = []

        if tipo_reporte == 'factura_compra':
            dao = FacturaCompraDAO()
            facturas = dao.get_facturas_con_estado_pago()
      

            for factura in facturas:
                incluir = True
           

                if fecha_desde and factura.get('fecha_emision'):
                    fecha_fac = datetime.strptime(factura['fecha_emision'], '%Y-%m-%d').date()
                    fecha_desde_dt = datetime.strptime(fecha_desde, '%Y-%m-%d').date()
                    if fecha_fac < fecha_desde_dt:
                        incluir = False

                if fecha_hasta and factura.get('fecha_emision'):
                    fecha_fac = datetime.strptime(factura['fecha_emision'], '%Y-%m-%d').date()
                    fecha_hasta_dt = datetime.strptime(fecha_hasta, '%Y-%m-%d').date()
                    if fecha_fac > fecha_hasta_dt:
                        incluir = False

                if id_estado and str(id_estado) != '':
                    estado_esperado = 'VIGENTE' if int(id_estado) == 15 else 'ANULADA' if int(id_estado) == 14 else None
                    if estado_esperado and factura.get('estado_factura') != estado_esperado:
                        incluir = False

                if id_proveedor and str(id_proveedor) != '':
                    if str(factura.get('id_proveedor')) != str(id_proveedor):
                        incluir = False

                if incluir:
                    datos.append({
                        'id': factura.get('id',0),
                        'nro_factura': factura.get('nro_factura', ''),
                        'fecha': factura.get('fecha_emision', ''),
                        'proveedor': factura.get('razon_social_proveedor', ''),
                        'ruc': factura.get('ruc_proveedor', ''),
                        'estado': factura.get('estado_factura', ''),
                        'total': factura.get('total', 0)
                    })

        elif tipo_reporte == 'orden_compra':
            dao = OrdenDeCompraDAO()
            ordenes = dao.get_all_ordenes_compra()
            
            for orden in ordenes:
                incluir = True

                if fecha_desde and orden.get('fecha_emision'):
                    if orden['fecha_emision'] < fecha_desde:
                        incluir = False

                if fecha_hasta and orden.get('fecha_emision'):
                    if orden['fecha_emision'] > fecha_hasta:
                        incluir = False

                if id_estado and str(id_estado) != '':
                    if orden.get('estado') != get_estado_descripcion(int(id_estado)):
                        incluir = False

                if id_proveedor and str(id_proveedor) != '':
                    if str(orden.get('id_proveedor')) != str(id_proveedor):
                        incluir = False

                if incluir:
                    datos.append({
                        'id': orden.get('id_orden_compra', ''),
                        'nro_orden': orden.get('nro_documento', ''),
                        'fecha': orden.get('fecha_emision', ''),
                        'proveedor': orden.get('razon_social', ''),
                        'estado': orden.get('estado', ''),
                        'total': orden.get('total_general', 0)
                    })
            

        elif tipo_reporte == 'nota_credito':
            dao = NotaCreditoDebitoDao()
            notas = dao.get_notas_credito_reporte(
                proveedor_id=id_proveedor if id_proveedor else None,
                estado_id=id_estado if id_estado else None,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )

            for nota in notas:
                datos.append({
                    'id': nota.get('id_nota_credito',0),
                    'nro_nc': nota.get('nro_nota_credito', ''),
                    'fecha': nota.get('fecha_emision', ''),
                    'proveedor': nota.get('proveedor', ''),
                    'motivo': nota.get('motivo', ''),
                    'total': nota.get('monto_total', 0)
                })

        elif tipo_reporte == 'nota_debito':
            dao = NotaCreditoDebitoDao()
            notas = dao.get_notas_debito(
                proveedor_id=id_proveedor if id_proveedor else None,
                estado_id=id_estado if id_estado else None,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )

            for nota in notas:
                datos.append({
                    'id': nota.get('id_nota_debito',0),
                    'nro_nd': nota.get('nro_nota_debito', ''),
                    'fecha': nota.get('fecha_emision', ''),
                    'proveedor': nota.get('proveedor', ''),
                    'motivo': nota.get('motivo', ''),
                    'total': nota.get('monto_total', 0)
                })

        elif tipo_reporte == 'pedido_proveedor':
            dao = PedidoProveedorDAO()
            pedidos = dao.get_pedidos_proveedor()

            for pedido in pedidos:
                incluir = True

                if fecha_desde and pedido.get('fecha_alta'):
                    if pedido['fecha_alta'] < fecha_desde:
                        incluir = False

                if fecha_hasta and pedido.get('fecha_alta'):
                    if pedido['fecha_alta'] > fecha_hasta:
                        incluir = False

                if id_estado and str(id_estado) != '':
                    if pedido.get('estado_id') != int(id_estado):
                        incluir = False

                if id_proveedor and str(id_proveedor) != '':
                    if str(pedido.get('proveedor_id')) != str(id_proveedor):
                        incluir = False

                if incluir:
                    datos.append({
                        'id': pedido.get('id_pedido_compra',0),
                        'nro_pedido': pedido.get('nro_pedido', ''),
                        'fecha': pedido.get('fecha_alta', ''),
                        'proveedor': pedido.get('razon_social', ''),
                        'estado': pedido.get('estado_pedido', ''),
                        'total': 0
                    })

        elif tipo_reporte == 'presupuesto_proveedor':
            dao = PresupuestoProveedorDAO()
            presupuestos = dao.obtener_presupuesto_proveedor()
            for presu in presupuestos:
                incluir = True

                if fecha_desde and presu.get('creacion_fecha'):
                    if presu['creacion_fecha'] < fecha_desde:
                        incluir = False

                if fecha_hasta and presu.get('creacion_fecha'):
                    if presu['creacion_fecha'] > fecha_hasta:
                        incluir = False

                if id_estado and str(id_estado) != '':
                    if presu.get('descripcion_estado_cotizacion') != get_estado_descripcion(int(id_estado)):
                        incluir = False

                if id_proveedor and str(id_proveedor) != '':
                    if str(presu.get('id_proveedor')) != str(id_proveedor):
                        incluir = False

                if incluir:
                    datos.append({
                        'id': presu.get('id_cotizacion_proveedor', 0),
                        'nro_presupuesto': presu.get('nro_presupuesto', ''),
                        'fecha': presu.get('creacion_fecha', ''),
                        'proveedor': presu.get('nombre_proveedor', ''),
                        'vigencia': presu.get('fecha_vencimiento', ''),
                        'total': presu.get('total_cotizacion', 0) if 'total_cotizacion' in presu else 0
                    })

        return jsonify({
            'success': True,
            'data': datos,
            'total_registros': len(datos)
        }), 200

    except Exception as e:
        print(f"Error en obtener_datos_reporte: {str(e)}")
        import traceback
        traceback.print_exc()

        return jsonify({
            'success': False,
            'message': f'Error al obtener datos: {str(e)}'
        }), 500
    
def get_estado_descripcion(id_estado):
    """Helper para obtener descripción de estado por ID"""
    estado_dao = EstadoDao()
    estados = estado_dao.getEstado()
    for estado in estados:
        if estado[0] == id_estado:
            return estado[1]
    return ''

@reportes_compras_bp.route('generar-pdf-reporte', methods=['POST'])
def generar_pdf_reporte():
    """Genera el PDF del reporte con los datos proporcionados"""
    try:
        data = request.get_json()
        tipo_reporte = data.get('tipo_reporte')
        fecha_desde = data.get('fecha_desde')
        fecha_hasta = data.get('fecha_hasta')
        datos = data.get('datos', [])
        
        if not datos:
            return jsonify({
                'success': False,
                'message': 'No hay datos para generar el reporte'
            }), 400
        
        # Títulos según tipo de reporte
        titulos = {
            'factura_compra': 'Reporte de Facturas de Compra',
            'orden_compra': 'Reporte de Órdenes de Compra',
            'nota_credito': 'Reporte de Notas de Crédito',
            'nota_debito': 'Reporte de Notas de Débito',
            'pedido_proveedor': 'Reporte de Pedidos a Proveedores',
            'presupuesto_proveedor': 'Reporte de Presupuestos de Proveedores'
        }
        
        titulo = titulos.get(tipo_reporte, 'Reporte de Compras')
        
        # Calcular totales
        total_general = sum(float(item.get('total', 0)) for item in datos)
        
        # Renderizar template HTML
        html_content = render_template(
            'reporte-compras-pdf.html',
            titulo=titulo,
            tipo_reporte=tipo_reporte,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            datos=datos,
            total_general=total_general,
            fecha_generacion=datetime.now().strftime('%d/%m/%Y %H:%M')
        )
        
        # Generar PDF
        pdf_file = HTML(string=html_content).write_pdf()
        
        # Crear respuesta
        response = make_response(pdf_file)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=reporte_{tipo_reporte}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        
        return response
        
    except Exception as e:
        print(f"Error en generar_pdf_reporte: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'Error al generar PDF: {str(e)}'
        }), 500
    


@reportes_compras_bp.route('/generar-detalle-pdf/<tipo_reporte>/<int:id_movimiento>')
def generar_detalle_pdf(tipo_reporte, id_movimiento):
    try:
        cabecera = None
        detalle = []
        titulo = ''

        if tipo_reporte == 'factura_compra':
            dao = FacturaCompraDAO()
            titulo = 'Factura de Compra'
            facturas = dao.get_facturas_con_estado_pago()
            cabecera = next(
                (f for f in facturas if int(f.get('id')) == int(id_movimiento)),
                None
            )


            detalle = dao.get_detalle_factura_por_id(id_movimiento)['items']
          

        elif tipo_reporte == 'orden_compra':
            dao = OrdenDeCompraDAO()
            titulo = 'Orden de Compra'
            cabecera = dao.get_orden_compra_by_id(id_movimiento)

            detalle = cabecera['detalle_oc']

        elif tipo_reporte == 'pedido_proveedor':
            dao = PedidoProveedorDAO()
            titulo = 'Pedido a Proveedor'
            cabecera = dao.get_pedido_proveedor_completo_by_id(id_movimiento)
            detalle = cabecera['detalle']

        elif tipo_reporte == 'presupuesto_proveedor':
            dao = PresupuestoProveedorDAO()
            titulo = 'Presupuesto de Proveedor'
            cabecera = dao.get_presupuesto_by_id(id_movimiento)
            detalle = cabecera.get('detalle', [])

        elif tipo_reporte == 'nota_credito':
            dao = NotaCreditoDebitoDao()
            titulo = 'Nota de Crédito'
            data_nc = dao.get_detalle_nc(id_movimiento)

            cabecera = data_nc['cabecera']
            detalle = data_nc['items']

           # detalle = dao.get_detalle_nota_credito(id_movimiento)

        elif tipo_reporte == 'nota_debito':
            dao = NotaCreditoDebitoDao()
            titulo = 'Nota de Débito'
           
            data_nd = dao.get_detalle_nd(id_movimiento)

            cabecera = data_nd['cabecera']
            detalle = data_nd['items']

        else:
            return 'Tipo de reporte no válido', 400

        if not cabecera:
            return 'No se encontró la cabecera del movimiento', 404

        html = render_template(
            'detalle-reporte-compras-pdf.html',
            titulo=titulo,
            tipo_reporte=tipo_reporte,
            cabecera=cabecera,
            detalle=detalle
        )

        pdf = HTML(string=html).write_pdf()

        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = 'inline; filename=detalle_reporte_compras.pdf'
        return response

    except Exception as e:
        print(f"Error generando detalle PDF: {str(e)}")
        return f"Error generando detalle PDF: {str(e)}", 500
    