from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash, make_response
from app.router import get_segment
from datetime import datetime
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.compras.orden_de_compra_dao import OrdenDeCompraDAO
from app.dao.compras.nota_credito_debito_dao  import NotaCreditoDebitoDao
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.compras.presupuesto_proveedor_dao import PresupuestoProveedorDAO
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
                         tipos_reportes=tipos_reportes)

@reportes_compras_bp.route('obtener-datos-reporte', methods=['POST'])
def obtener_datos_reporte():
    """Obtiene los datos según el tipo de reporte y filtros seleccionados"""
    try:
        data = request.get_json()
        tipo_reporte = data.get('tipo_reporte')
        fecha_desde = data.get('fecha_desde')
        fecha_hasta = data.get('fecha_hasta')
        id_estado = data.get('id_estado')
        
        # Validar tipo de reporte
        if not tipo_reporte:
            return jsonify({
                'success': False,
                'message': 'Debe seleccionar un tipo de reporte'
            }), 400
        
        # Obtener datos según el tipo de reporte usando métodos existentes
        datos = []
        
        if tipo_reporte == 'factura_compra':
            dao = FacturaCompraDAO()
            # Usar método existente get_facturas_con_estado_pago
            facturas = dao.get_facturas_con_estado_pago()
            
            # Filtrar por fechas y estado si se proporcionan
            for factura in facturas:
                incluir = True
                
                # Filtro por fecha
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
                
                # Filtro por estado (Vigente/Anulada)
                if id_estado and str(id_estado) != '':
                    # El método devuelve estado_factura como 'VIGENTE' o 'ANULADA'
                    # Necesitamos mapear el id_estado a estos valores
                    estado_esperado = 'VIGENTE' if int(id_estado) == 15 else 'ANULADA' if int(id_estado) == 14 else None
                    if estado_esperado and factura.get('estado_factura') != estado_esperado:
                        incluir = False
                
                if incluir:
                    datos.append({
                        'nro_factura': factura.get('nro_factura', ''),
                        'fecha': factura.get('fecha_emision', ''),
                        'proveedor': factura.get('razon_social_proveedor', ''),
                        'ruc': factura.get('ruc_proveedor', ''),
                        'estado': factura.get('estado_factura', ''),
                        'total': factura.get('total', 0)
                    })
            
        elif tipo_reporte == 'orden_compra':
            dao = OrdenDeCompraDAO()
            # Usar método existente get_all_ordenes_compra
            ordenes = dao.get_all_ordenes_compra()
            
            # Filtrar y formatear
            for orden in ordenes:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and orden.get('fecha_emision'):
                    if orden['fecha_emision'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and orden.get('fecha_emision'):
                    if orden['fecha_emision'] > fecha_hasta:
                        incluir = False
                
                # Filtro por estado
                if id_estado and str(id_estado) != '':
                    # Comparar con el estado de la orden
                    if orden.get('estado') != get_estado_descripcion(int(id_estado)):
                        incluir = False
                
                if incluir:
                    datos.append({
                        'nro_orden': orden.get('nro_documento', ''),
                        'fecha': orden.get('fecha_emision', ''),
                        'proveedor': orden.get('razon_social', ''),
                        'estado': orden.get('estado', ''),
                        'total': orden.get('total_general', 0)
                    })
            
        elif tipo_reporte == 'nota_credito':
            dao = NotaCreditoDebitoDao()
            # Usar método existente get_notas_credito con filtros
            notas = dao.get_notas_debito(
                proveedor_id=None,
                estado_id=id_estado if id_estado else None,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )
            
            # Formatear datos
            for nota in notas:
                datos.append({
                    'nro_nc': nota.get('nro_nota_credito', ''),
                    'fecha': nota.get('fecha_emision', ''),
                    'proveedor': nota.get('proveedor', ''),
                    'motivo': nota.get('motivo', ''),
                    'total': nota.get('monto_total', 0)
                })
            
        elif tipo_reporte == 'nota_debito':
            dao = NotaCreditoDebitoDao()
            # Usar método existente get_notas_debito con filtros
            notas = dao.get_notas_debito(
                proveedor_id=None,
                estado_id=id_estado if id_estado else None,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )
            
            # Formatear datos
            for nota in notas:
                datos.append({
                    'nro_nd': nota.get('nro_nota_debito', ''),
                    'fecha': nota.get('fecha_emision', ''),
                    'proveedor': nota.get('proveedor', ''),
                    'motivo': nota.get('motivo', ''),
                    'total': nota.get('monto_total', 0)
                })
            
        elif tipo_reporte == 'pedido_proveedor':
            dao = PedidoProveedorDAO()
            # Usar método existente get_pedidos_proveedor
            pedidos = dao.get_pedidos_proveedor()
            
            # Filtrar y formatear
            for pedido in pedidos:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and pedido.get('fecha_alta'):
                    if pedido['fecha_alta'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and pedido.get('fecha_alta'):
                    if pedido['fecha_alta'] > fecha_hasta:
                        incluir = False
                
                # Filtro por estado
                if id_estado and str(id_estado) != '':
                    if pedido.get('estado_id') != int(id_estado):
                        incluir = False
                
                if incluir:
                    datos.append({
                        'nro_pedido': pedido.get('nro_pedido', ''),
                        'fecha': pedido.get('fecha_alta', ''),
                        'proveedor': pedido.get('razon_social', ''),
                        'estado': pedido.get('estado_pedido', ''),
                        'total': 0  # Los pedidos no tienen total en el listado
                    })
            
        elif tipo_reporte == 'presupuesto_proveedor':
            dao = PresupuestoProveedorDAO()
            # Usar método existente obtener_presupuesto_proveedor
            presupuestos = dao.obtener_presupuesto_proveedor()
            
            # Filtrar y formatear
            for presu in presupuestos:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and presu.get('creacion_fecha'):
                    if presu['creacion_fecha'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and presu.get('creacion_fecha'):
                    if presu['creacion_fecha'] > fecha_hasta:
                        incluir = False
                
                # Filtro por estado
                if id_estado and str(id_estado) != '':
                    if presu.get('descripcion_estado_cotizacion') != get_estado_descripcion(int(id_estado)):
                        incluir = False
                
                if incluir:
                    datos.append({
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