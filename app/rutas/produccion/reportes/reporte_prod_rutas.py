import os
import io
from io import BytesIO
from datetime import datetime, timedelta
from decimal import Decimal

from flask import (
    Blueprint,
    session,
    render_template,
    request,
    redirect,
    url_for,
    jsonify,
    flash,
    make_response,
    send_file
)

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

from app.router import get_segment

from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.produccion.orden_produccion_dao import OrdenProduccionDao
from app.dao.produccion.costos_produccion_dao import CostosProduccionDao
from app.dao.produccion.gestionar_materia_prima_dao import GestionarMateriaPrimaDao
from app.dao.produccion.control_calidad_dao import ControlCalidadDao
from app.dao.produccion.prod_operaciones_dao import ProdOperacionesDAO
from app.dao.produccion.programa_produccion_dao import ProgramaProduccionDao

from app.rutas.referencial.sistema.complementos.fechas import (
    to_iso_date,
    to_human_date,
    fecha_hora_actual_gmt
)


reportes_produccion_bp = Blueprint('reportes_produccion', __name__, template_folder='templates')

@reportes_produccion_bp.route('index-reportes-produccion')
def index_reportes_produccion():
    """Página principal de reportes de producción"""
    segmento = get_segment(request)
    page_title = "Reportes de Producción"
    modo = "consulta_reportes"
    
    # Obtener estados para filtros
    estado_dao = EstadoDao()
    lista_estados_sin_filtro = estado_dao.getEstado()
    
    # Filtrar solo estados relevantes para producción
    dicc_estados = []
    lista_estados = [item for item in lista_estados_sin_filtro if item[1].lower() in 
                     ['pendiente', 'en proceso', 'finalizado', 'anulado', 'aprobado', 'rechazado']]
    
    if lista_estados:
        for est in lista_estados:
            dicc_estados.append({'id': est[0], 'descripcion': est[1]})
    else:
        dicc_estados.append({'id': 0, 'descripcion': 'No hay estados cargados'})
    
    # Tipos de reportes disponibles
    tipos_reportes = [
        {'id': 'programa_produccion', 'nombre': 'Programa de Producción'},
        {'id': 'ordenes_produccion', 'nombre': 'Órdenes de Producción'},
        {'id': 'costos_produccion', 'nombre': 'Costos de Producción'},
    ]
    
    return render_template('index-reportes-produccion.html',
                         segment=segmento,
                         page_title=page_title,
                         modo=modo,
                         estados=dicc_estados,
                         tipos_reportes=tipos_reportes)

@reportes_produccion_bp.route('obtener-datos-reporte', methods=['POST'])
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
        
        # Obtener datos según el tipo de reporte
        datos = []

        if tipo_reporte == 'programa_produccion':
            dao = ProgramaProduccionDao()
            programas = dao.listar_programa_produccion_activos_reporte()
            print(programas)

            for programa in programas:
                incluir = True

                if fecha_desde and programa.get('fecha_programa'):
                    if programa['fecha_programa'] < fecha_desde:
                        incluir = False

                if fecha_hasta and programa.get('fecha_programa'):
                    if programa['fecha_programa'] > fecha_hasta:
                        incluir = False

                if id_estado and str(id_estado) != '':
                    if programa.get('id_estado') != int(id_estado):
                        incluir = False

                if incluir:
                    datos.append({
                        'id': programa.get('id_programa'),
                        'nombre_produccion': programa.get('nombre_produccion', ''),
                        'periodo_producir': programa.get('periodo_producir', ''),
                        'fecha_programa': programa.get('fecha_programa', ''),
                        'total_producir': programa.get('total_producir', 0),
                        'estado': programa.get('estado', ''),
                        'usuario': programa.get('username_creador', ''),
                        'observaciones': programa.get('observaciones', '')
                    })
                
        elif tipo_reporte == 'ordenes_produccion':
            dao = OrdenProduccionDao()
            # Obtener todas las órdenes de producción
            ordenes = dao.get_all_ordenes()
            
            # Filtrar por fechas y estado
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
                    if orden.get('id_estado') != int(id_estado):
                        incluir = False
                
                if incluir:
                    # Calcular porcentaje de avance
                    cant_planificada = float(orden.get('cantidad_planificada', 0))
                    cant_producida = float(orden.get('cantidad_producida', 0))
                    porcentaje = (cant_producida / cant_planificada * 100) if cant_planificada > 0 else 0
                    
                    datos.append({
                        'nro_orden': orden.get('nro_orden_produccion', ''),
                        'fecha': orden.get('fecha_emision', ''),
                        'producto': orden.get('descripcion_producto', ''),
                        'cant_planificada': cant_planificada,
                        'cant_producida': cant_producida,
                        'porcentaje': round(porcentaje, 2),
                        'estado': orden.get('descripcion_estado', ''),
                        'maquina': orden.get('descripcion_maquina', ''),
                        'id': orden.get('id_orden_produccion',0)
                    })
            
        elif tipo_reporte == 'consumo_materia_prima':
            dao = GestionarMateriaPrimaDao()
            # Obtener consumos de materia prima
            consumos = dao.get_consumos_por_periodo(fecha_desde, fecha_hasta)
            
            # Agrupar por producto/materia prima
            for consumo in consumos:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and consumo.get('fecha_consumo'):
                    if consumo['fecha_consumo'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and consumo.get('fecha_consumo'):
                    if consumo['fecha_consumo'] > fecha_hasta:
                        incluir = False
                
                if incluir:
                    datos.append({
                        'nro_orden': consumo.get('nro_orden_produccion', ''),
                        'fecha': consumo.get('fecha_consumo', ''),
                        'materia_prima': consumo.get('descripcion_materia_prima', ''),
                        'lote': consumo.get('nro_lote', ''),
                        'cantidad_consumida': float(consumo.get('cantidad_consumida', 0)),
                        'unidad_medida': consumo.get('unidad_medida', ''),
                        'producto_final': consumo.get('producto_final', '')
                    })
            
        elif tipo_reporte == 'produccion_por_producto':
            dao = OrdenProduccionDao()
            ordenes = dao.get_all_ordenes()
            
            # Agrupar por producto
            productos_dict = {}
            
            for orden in ordenes:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and orden.get('fecha_emision'):
                    if orden['fecha_emision'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and orden.get('fecha_emision'):
                    if orden['fecha_emision'] > fecha_hasta:
                        incluir = False
                
                # Solo órdenes finalizadas para este reporte
                if orden.get('descripcion_estado', '').lower() not in ['finalizado', 'aprobado']:
                    incluir = False
                
                if incluir:
                    cod_producto = orden.get('codigo_producto', '')
                    desc_producto = orden.get('descripcion_producto', '')
                    cant_producida = float(orden.get('cantidad_producida', 0))
                    
                    if cod_producto not in productos_dict:
                        productos_dict[cod_producto] = {
                            'codigo': cod_producto,
                            'producto': desc_producto,
                            'cantidad_total': 0,
                            'nro_ordenes': 0
                        }
                    
                    productos_dict[cod_producto]['cantidad_total'] += cant_producida
                    productos_dict[cod_producto]['nro_ordenes'] += 1
            
            # Convertir diccionario a lista
            datos = list(productos_dict.values())
            
        elif tipo_reporte == 'control_calidad':
            dao = ControlCalidadDao()
            # Obtener inspecciones de calidad
            inspecciones = dao.get_inspecciones_por_periodo(fecha_desde, fecha_hasta)
            
            for inspeccion in inspecciones:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and inspeccion.get('fecha_inspeccion'):
                    if inspeccion['fecha_inspeccion'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and inspeccion.get('fecha_inspeccion'):
                    if inspeccion['fecha_inspeccion'] > fecha_hasta:
                        incluir = False
                
                # Filtro por estado (Aprobado/Rechazado)
                if id_estado and str(id_estado) != '':
                    if inspeccion.get('id_estado') != int(id_estado):
                        incluir = False
                
                if incluir:
                    datos.append({
                        'nro_orden': inspeccion.get('nro_orden_produccion', ''),
                        'fecha': inspeccion.get('fecha_inspeccion', ''),
                        'producto': inspeccion.get('descripcion_producto', ''),
                        'lote': inspeccion.get('nro_lote', ''),
                        'cantidad_inspeccionada': float(inspeccion.get('cantidad_inspeccionada', 0)),
                        'cantidad_aprobada': float(inspeccion.get('cantidad_aprobada', 0)),
                        'cantidad_rechazada': float(inspeccion.get('cantidad_rechazada', 0)),
                        'resultado': inspeccion.get('resultado', ''),
                        'observaciones': inspeccion.get('observaciones', ''),
                        'id': inspeccion.get('id', 0)
                    })
            
        elif tipo_reporte == 'costos_produccion':
            dao = CostosProduccionDao()
            # Obtener costos de producción por orden
            costos = dao.get_costos_por_periodo(fecha_desde, fecha_hasta)
            
            for costo in costos:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and costo.get('fecha_orden'):
                    if costo['fecha_orden'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and costo.get('fecha_orden'):
                    if costo['fecha_orden'] > fecha_hasta:
                        incluir = False
                
                if incluir:
                    costo_mp = float(costo.get('costo_materia_prima', 0))
                    costo_mo = float(costo.get('costo_mano_obra', 0))
                    costo_indirecto = float(costo.get('costo_indirecto', 0))
                    costo_total = costo_mp + costo_mo + costo_indirecto
                    
                    datos.append({
                               'id': costo.get('orden_id', 0),
                                'nro_orden': costo.get('nro_orden', ''),
                                'fecha': costo.get('fecha_fin', ''),
                                'producto': costo.get('producto_descripcion', ''),
                                'cantidad_planificada': float(costo.get('cantidad_planificada') or 0),
                                'cantidad_aprobada': float(costo.get('cantidad_aprobada') or 0),
                                'estado_costo': costo.get('costo_estado', 'Sin costo'),
                                'nro_revision': costo.get('nro_revision', ''),
                                'costo_total': float(costo.get('costo_total') or 0),
                                'costo_unitario': float(costo.get('costo_unitario') or 0),
                                'usuario_confirmo': costo.get('usuario_confirmo', ''),
                                'fecha_confirmacion': costo.get('fecha_confirmacion', '')
                    })
            
        elif tipo_reporte == 'eficiencia_maquinas':
            dao = ProdOperacionesDAO()
            # Obtener operaciones por máquina
            operaciones = dao.get_operaciones_por_periodo(fecha_desde, fecha_hasta)
            
            # Agrupar por máquina
            maquinas_dict = {}
            
            for operacion in operaciones:
                incluir = True
                
                # Filtro por fecha
                if fecha_desde and operacion.get('fecha_inicio'):
                    if operacion['fecha_inicio'] < fecha_desde:
                        incluir = False
                
                if fecha_hasta and operacion.get('fecha_fin'):
                    if operacion['fecha_fin'] > fecha_hasta:
                        incluir = False
                
                if incluir:
                    id_maquina = operacion.get('id_maquina', 0)
                    desc_maquina = operacion.get('descripcion_maquina', '')
                    tiempo_planificado = float(operacion.get('tiempo_planificado', 0))
                    tiempo_real = float(operacion.get('tiempo_real', 0))
                    
                    if id_maquina not in maquinas_dict:
                        maquinas_dict[id_maquina] = {
                            'maquina': desc_maquina,
                            'nro_operaciones': 0,
                            'tiempo_planificado_total': 0,
                            'tiempo_real_total': 0,
                            'eficiencia': 0
                        }
                    
                    maquinas_dict[id_maquina]['nro_operaciones'] += 1
                    maquinas_dict[id_maquina]['tiempo_planificado_total'] += tiempo_planificado
                    maquinas_dict[id_maquina]['tiempo_real_total'] += tiempo_real
            
            # Calcular eficiencia y convertir a lista
            for maquina_data in maquinas_dict.values():
                if maquina_data['tiempo_real_total'] > 0:
                    maquina_data['eficiencia'] = round(
                        (maquina_data['tiempo_planificado_total'] / maquina_data['tiempo_real_total']) * 100, 2
                    )
                datos.append(maquina_data)
        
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

@reportes_produccion_bp.route('generar-pdf-reporte', methods=['POST'])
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
            'ordenes_produccion': 'Reporte de Órdenes de Producción',
            'consumo_materia_prima': 'Reporte de Consumo de Materia Prima',
            'produccion_por_producto': 'Reporte de Producción por Producto',
            'control_calidad': 'Reporte de Control de Calidad',
            'costos_produccion': 'Reporte de Costos de Producción',
            'eficiencia_maquinas': 'Reporte de Eficiencia por Máquina'
        }
        
        titulo = titulos.get(tipo_reporte, 'Reporte de Producción')
        
        # Calcular totales según tipo de reporte
        totales = calcular_totales(tipo_reporte, datos)
        
        # Renderizar template HTML
        html_content = render_template(
            'reporte-produccion-pdf.html',
            titulo=titulo,
            tipo_reporte=tipo_reporte,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            datos=datos,
            totales=totales,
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

def calcular_totales(tipo_reporte, datos):
    """Calcula los totales según el tipo de reporte"""
    totales = {}
    
    if tipo_reporte == 'ordenes_produccion':
        totales['total_ordenes'] = len(datos)
        totales['total_planificado'] = sum(float(item.get('cant_planificada', 0)) for item in datos)
        totales['total_producido'] = sum(float(item.get('cant_producida', 0)) for item in datos)
        totales['porcentaje_cumplimiento'] = (totales['total_producido'] / totales['total_planificado'] * 100) if totales['total_planificado'] > 0 else 0
        
    elif tipo_reporte == 'consumo_materia_prima':
        totales['total_consumos'] = len(datos)
        totales['total_cantidad'] = sum(float(item.get('cantidad_consumida', 0)) for item in datos)
        
    elif tipo_reporte == 'produccion_por_producto':
        totales['total_productos'] = len(datos)
        totales['total_cantidad'] = sum(float(item.get('cantidad_total', 0)) for item in datos)
        totales['total_ordenes'] = sum(int(item.get('nro_ordenes', 0)) for item in datos)
        
    elif tipo_reporte == 'control_calidad':
        totales['total_inspecciones'] = len(datos)
        totales['total_inspeccionado'] = sum(float(item.get('cantidad_inspeccionada', 0)) for item in datos)
        totales['total_aprobado'] = sum(float(item.get('cantidad_aprobada', 0)) for item in datos)
        totales['total_rechazado'] = sum(float(item.get('cantidad_rechazada', 0)) for item in datos)
        totales['porcentaje_aprobacion'] = (totales['total_aprobado'] / totales['total_inspeccionado'] * 100) if totales['total_inspeccionado'] > 0 else 0
        
    elif tipo_reporte == 'costos_produccion':
        totales['total_ordenes'] = len(datos)
        totales['total_costo_mp'] = sum(float(item.get('costo_mp', 0)) for item in datos)
        totales['total_costo_mo'] = sum(float(item.get('costo_mo', 0)) for item in datos)
        totales['total_costo_indirecto'] = sum(float(item.get('costo_indirecto', 0)) for item in datos)
        totales['total_costo_general'] = totales['total_costo_mp'] + totales['total_costo_mo'] + totales['total_costo_indirecto']
        
    elif tipo_reporte == 'eficiencia_maquinas':
        totales['total_maquinas'] = len(datos)
        totales['eficiencia_promedio'] = sum(float(item.get('eficiencia', 0)) for item in datos) / len(datos) if len(datos) > 0 else 0
        totales['total_operaciones'] = sum(int(item.get('nro_operaciones', 0)) for item in datos)
    
    return totales



@reportes_produccion_bp.route('/generar-detalle-pdf/<tipo_reporte>/<int:id_movimiento>')
def generar_detalle_pdf(tipo_reporte, id_movimiento):
    detalle_materia_prima = []
    detalle_mano_obra = []
    try:
        cabecera = None
        detalle = []
        titulo = ''

        if tipo_reporte == 'programa_produccion':
            dao = ProgramaProduccionDao()
            titulo = 'Programa de Producción'

            data  = dao.obtener_reporte_programa_produccion(id_movimiento)
           
            cabecera = data['cabecera']
            detalle = data['detalle']

        elif tipo_reporte == 'costos_produccion':
            dao = CostosProduccionDao()
            titulo = 'Costo de Producción'

            data = dao.obtener_reporte_costo_produccion(id_movimiento)

            cabecera = data['cabecera']
            detalle_materia_prima = data['detalle_materia_prima']
            detalle_mano_obra = data['detalle_mano_obra']



        elif tipo_reporte == 'ordenes_produccion':
            id_orden = id_movimiento

            orden_dao = OrdenProduccionDao()
            orden_completa = orden_dao.obtener_orden_completa_para_pdf(id_orden)

            if not orden_completa or not orden_completa.get('success'):
                return 'Orden no encontrada', 404

            current_dir = os.path.dirname(os.path.abspath(__file__))

            template_dir = os.path.abspath(os.path.join(
                current_dir,
                '..',
                'orden_produccion',
                'templates'
            ))

            env = Environment(
                loader=FileSystemLoader(template_dir),
                autoescape=True
            )

            env.filters['to_human_date'] = to_human_date
            env.filters['to_iso_date'] = to_iso_date

            template = env.get_template('orden-produccion-pdf.html')

            html_renderizado = template.render(
                orden=orden_completa,
                fecha_generacion=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
                to_human_date=to_human_date,
                to_iso_date=to_iso_date
            )

            pdf_bytes = BytesIO()
            HTML(string=html_renderizado).write_pdf(pdf_bytes)
            pdf_bytes.seek(0)

            nombre_pdf = f"orden_produccion_{orden_completa['cabecera']['nro_orden']}.pdf"

            response = send_file(
                pdf_bytes,
                mimetype='application/pdf',
                as_attachment=False,
                download_name=nombre_pdf
            )

            response.headers['Content-Disposition'] = f'inline; filename="{nombre_pdf}"'
            return response


        else:
            return 'Tipo de reporte no válido', 400

        if not cabecera:
            return 'No se encontró la cabecera del movimiento', 404

        html = render_template(
            'detalle-reporte-produccion-pdf.html',
            titulo=titulo,
            tipo_reporte=tipo_reporte,
            cabecera=cabecera,
            detalle=detalle,
            detalle_materia_prima=detalle_materia_prima,
            detalle_mano_obra=detalle_mano_obra
        )

        pdf = HTML(string=html).write_pdf()

        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = 'inline; filename=detalle_reporte_produccion.pdf'
        return response

    except Exception as e:
        print(f"Error generando detalle PDF producción: {str(e)}")
        return f"Error generando detalle PDF producción: {str(e)}", 500