from flask import Blueprint, session, render_template, request, jsonify, send_file
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, to_human_date,fecha_hora_actual_gmt
from app.dao.produccion.gestionar_materia_prima_dao import GestionarMateriaPrimaDao
from app.dao.produccion.programa_produccion_dao import ProgramaProduccionDao
import json
import logging
import math
from app.dao.ref_produccion.prod_causas_parada_dao import ProdCausasParadaDao
from app.dao.ref_produccion.prod_etapas_base_dao import ProEtapasBaseDao
from app.dao.ref_produccion.prod_maquinas_dao import ProMaquinasDao
from app.dao.ref_produccion.prod_paradas_dao import ProdParadasDao
from app.dao.ref_produccion.prod_registros_etapa_dao import ProdRegistrosEtapaDao
from app.dao.produccion.orden_produccion_dao import OrdenProduccionDao
from app.dao.utils.horario_produccion import HorarioProduccion

from datetime import datetime, timedelta 
from io import BytesIO
from weasyprint import HTML
from decimal import Decimal
from io import BytesIO
from jinja2 import Environment, FileSystemLoader
import os


# Configurar logger
logger = logging.getLogger('orden_produccion')

# FUNCIÓN HELPER PARA CONVERTIR DECIMALS A FLOAT
def convert_decimal_to_float(obj):
    """Convierte recursivamente objetos Decimal a float para serialización JSON"""
    if isinstance(obj, list):
        return [convert_decimal_to_float(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: convert_decimal_to_float(value) for key, value in obj.items()}
    elif isinstance(obj, Decimal):
        return float(obj)
    else:
        return obj

orden_produccion_rutas = Blueprint("orden_produccion", __name__, template_folder="templates")

@orden_produccion_rutas.route('index-orden-produccion', methods=['GET'])
def index_orden_produccion():
    segmento = get_segment(request)
    page_title = "Orden de Producción"
    modo = "alta_produccion"

    # Definir los dao a utilizar
    estado_dao = EstadoDao()
    programa = ProgramaProduccionDao()
    maquinas_dao = ProMaquinasDao()
    funcionario_dao = FuncionarioDao()
    fecha_actual, hora = fecha_hora_actual_gmt(-3)
  

       
    dicc_estado = []
    programas_produccion = []
    maquinas = []
    funcionarios = []

    ##usuarios
    username_creado = session.get('username')
    id_usuario = session.get('id_usuario', 0)
    
    estados = estado_dao.getEstado()
    if estados:
        for e in estados:
            if e[1].lower() in ['pendiente', 'completado', 'anulado']:
                dicc_estado.append({'id': e[0], 'descripcion': e[1]})
    else:
        dicc_estado.append({'id': 0, 'descripcion': 'No hay estados cargados'})

    # Listar programa produccion activos
    programas_produccion = programa.listar_programa_produccion_activos()
    
    # Listar máquinas activas - CORREGIDO PARA DECIMALS
    maquinas = maquinas_dao.getMaquinas()
    if maquinas:
        maquinas_converted = convert_decimal_to_float(maquinas)
        maquinas_json = json.dumps(maquinas_converted)
    else:
        maquinas_json = '[]'

    # Listar funcionarios activos - TAMBIÉN CORREGIDO POR SI ACASO
    funcionarios = funcionario_dao.getFuncionariosActivosOperarios()
    if funcionarios:
        funcionarios_converted = convert_decimal_to_float(funcionarios)
        funcionarios_json = json.dumps(funcionarios_converted)
    else:
        funcionarios_json = '[]'

# Después de cargar dicc_estado
    estado_pendiente = next((est for est in dicc_estado if est['descripcion'].lower() == 'pendiente'), None)
    estado_id_default = estado_pendiente['id'] if estado_pendiente else 1
    estado_nombre_default = estado_pendiente['descripcion'] if estado_pendiente else 'PENDIENTE'

    return render_template(
        'index-orden-produccion.html',
        segmento=segmento,
        page_title=page_title,
        modo=modo,
        programas=programas_produccion,
        maquinas_json=maquinas_json,
        funcionarios_json=funcionarios_json,
        fecha_default=fecha_actual,
        hora_default=hora,
        usuario_actual=username_creado,
        estado_id_default=estado_id_default,    # ✅ NUEVO
        estado_nombre_default=estado_nombre_default  # ✅ NUEVO
    )

def validar_datos_calculo(datos):
    """Validación centralizada para el cálculo de lotes"""
    errores = []
    
    if not datos:
        return "No se recibieron datos"
    
    cantidad = datos.get('cantidad_planificada', 0)
    try:
        cantidad = float(cantidad)
        if cantidad <= 0:
            errores.append("Cantidad planificada debe ser mayor a 0")
    except (ValueError, TypeError):
        errores.append("Cantidad planificada debe ser un número válido")
    
    fecha_inicio = datos.get('fecha_inicio', '')
    if not fecha_inicio:
        errores.append("Fecha de inicio es requerida")
    else:
        try:
            datetime.fromisoformat(fecha_inicio.replace('Z', '+00:00').replace('T', ' ').split('+')[0])
        except ValueError:
            errores.append("Formato de fecha inválido")
    
    etapas = datos.get('etapas', [])
    if not etapas or len(etapas) == 0:
        errores.append("Debe incluir al menos una etapa")
    else:
        # Validar cada etapa
        for i, etapa in enumerate(etapas):
            if etapa.get('es_manual', False):
                try:
                    capacidad = float(etapa.get('capacidad_manual', 0))
                    tiempo = float(etapa.get('tiempo_manual', 0))
                    if capacidad <= 0:
                        errores.append(f"Etapa {i+1} manual debe tener capacidad válida")
                    if tiempo <= 0:
                        errores.append(f"Etapa {i+1} manual debe tener tiempo válido")
                except (ValueError, TypeError):
                    errores.append(f"Etapa {i+1} manual tiene valores numéricos inválidos")
    
    return "; ".join(errores) if errores else None

def procesar_etapas_mixtas(etapas):
    """Procesa etapas manuales y con máquina de manera unificada - CON DEBUGGING"""
    print(f"🔍 INICIO procesar_etapas_mixtas - Recibidas {len(etapas)} etapas")
    
    maquinas_dao = ProMaquinasDao()
    etapas_dao = ProEtapasBaseDao()
    
    etapas_procesadas = []
    
    for i, etapa in enumerate(etapas):
        try:
            print(f"\n📋 Procesando etapa {i+1}: {etapa}")
            
            etapa_base_id = etapa.get('etapa_base_id')
            if not etapa_base_id:
                print(f"  ❌ Etapa {i+1}: Sin etapa_base_id")
                continue
                
            # Obtener información de la etapa base
            print(f"  - Consultando etapa base ID: {etapa_base_id}")
            etapa_info = etapas_dao.getEtapaById(etapa_base_id)
            print(f"  - Resultado etapa_info: {etapa_info}")
            
            if not etapa_info:
                print(f"  ❌ Etapa {i+1}: No se encontró etapa con ID: {etapa_base_id}")
                continue
            
            # Procesar según si es manual o con máquina
            es_manual = etapa.get('es_manual', False)
            print(f"  - Es manual: {es_manual}")
            
            if es_manual:
                capacidad_manual = float(etapa.get('capacidad_manual', 1000))
                tiempo_manual = float(etapa.get('tiempo_manual', 60))
                print(f"  - Proceso manual: {capacidad_manual} cap, {tiempo_manual} min")
                
                etapa_procesada = {
                    'id': etapa_info['id'],
                    'nombre': etapa_info['nombre'],
                    'codigo': etapa_info['codigo'],
                    'orden': etapa_info.get('orden', etapa_info['id']),
                    'maquina_id': None,
                    'maquina_nombre': 'PROCESO MANUAL',
                    'capacidad_lote': capacidad_manual,
                    'tiempo_por_lote_min': tiempo_manual,
                    'es_manual': True
                }
                etapas_procesadas.append(etapa_procesada)
                print(f"  ✅ Etapa manual procesada")
                
            else:
                maquina_id = etapa.get('maquina_id')
                print(f"  - Consultando máquina ID: {maquina_id}")
                
                if maquina_id and str(maquina_id).isdigit():
                    # Obtener información de la máquina por separado
                    maquina_info = maquinas_dao.getMaquinaById(int(maquina_id))
                    print(f"  - Resultado maquina_info: {maquina_info}")
                    
                    if maquina_info:
                        etapa_procesada = {
                            'id': etapa_info['id'],
                            'nombre': etapa_info['nombre'],
                            'codigo': etapa_info['codigo'],
                            'orden': etapa_info.get('orden', etapa_info['id']),
                            'maquina_id': maquina_info['id'],
                            'maquina_nombre': maquina_info['nombre'],
                            'capacidad_lote': float(maquina_info['capacidad_lote']),
                            'tiempo_por_lote_min': float(maquina_info['tiempo_por_lote_min']),
                            'es_manual': False
                        }
                        etapas_procesadas.append(etapa_procesada)
                        print(f"  ✅ Etapa con máquina procesada")
                    else:
                        print(f"  ❌ No se encontró máquina con ID: {maquina_id}")
                else:
                    print(f"  ❌ maquina_id inválido: {maquina_id}")
                        
        except Exception as e:
            print(f"  ❌ Error procesando etapa {i+1}: {str(e)}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"\n🏁 FIN procesar_etapas_mixtas - Procesadas {len(etapas_procesadas)} etapas")
    return etapas_procesadas



@orden_produccion_rutas.route('calcular-lotes-etapas', methods=['POST'])
def calcular_lotes_etapas():
    try:
        datos = request.get_json()
        
        cantidad_planificada = float(datos.get('cantidad_planificada', 0))
        fecha_inicio = datos.get('fecha_inicio', '')
        etapas = datos.get('etapas', [])
        operarios_asignados = datos.get('operarios_asignados', {})
        pedido_mp_id = datos.get('pedido_mp_id')  # ✅ NUEVO
        
        etapas_dao = ProEtapasBaseDao()
        maquinas_dao = ProMaquinasDao()
        orden_dao = OrdenProduccionDao()  # ✅ NUEVO
        
        print(f"🔍 Calculando lotes para {cantidad_planificada} unidades")
        print(f"📋 Etapas recibidas: {len(etapas)}")
        print(f"📦 Pedido MP ID: {pedido_mp_id}")
        
        # ✅ OBTENER LITROS A MEZCLAR DESDE EL PEDIDO DE MP
        litros_a_mezclar = orden_dao.obtener_litros_a_mezclar(pedido_mp_id)
        
        if not litros_a_mezclar:
            litros_a_mezclar = cantidad_planificada * 0.5  # Fallback
            print(f"⚠️ Usando estimación: {litros_a_mezclar} litros")
        else:
            print(f"✅ Litros a mezclar desde pedido MP: {litros_a_mezclar}")
        
        etapas_procesadas = []
        
        for etapa in etapas:
            try:
                etapa_base_id = etapa.get('etapa_base_id')
                etapa_info = etapas_dao.getEtapaById(etapa_base_id)
                
                if not etapa_info:
                    print(f"   ❌ ERROR: No se encontró etapa_base_id: {etapa_base_id}")
                    continue
                
                num_operarios = len(operarios_asignados.get(str(etapa_base_id), [1]))
                num_operarios = max(1, num_operarios)
                
                es_manual = etapa.get('es_manual', False)
                
                if es_manual:
                    # ✅ PROCESO MANUAL
                    tiempo_por_lote = float(etapa.get('tiempo_manual', 60))
                    capacidad_lote = float(etapa.get('capacidad_manual', 1000))
                    tiempo_setup = 5  # Default para procesos manuales
                    unidad_capacidad = 'Unidades'
                    
                    # ✅ CALCULAR TIEMPO PROPORCIONAL
                    porcentaje_uso = min(cantidad_planificada / capacidad_lote, 1.0)
                    tiempo_proporcional = tiempo_por_lote * porcentaje_uso
                    tiempo_real = max(tiempo_setup, tiempo_proporcional)
                    
                    # Optimización por operarios
                    if num_operarios > 1:
                        factor_optimizacion = num_operarios ** 0.8
                        tiempo_real = tiempo_real / factor_optimizacion
                    else:
                        factor_optimizacion = 1.0
                    
                    print(f"   👷 MANUAL {etapa_info['nombre']}: {porcentaje_uso*100:.1f}% uso → {tiempo_real:.1f} min")
                    
                    maquina_nombre = "PROCESO MANUAL"
                    maquina_id = None
                    
                else:
                    # ✅ PROCESO AUTOMÁTICO
                    maquina_info = maquinas_dao.getMaquinaById(int(etapa['maquina_id']))
                    
                    if not maquina_info:
                        print(f"   ❌ ERROR: No se encontró máquina ID: {etapa['maquina_id']}")
                        raise Exception(f"No se encontró máquina con ID: {etapa['maquina_id']}")
                    
                    tiempo_por_lote = float(maquina_info.get('tiempo_por_lote_min', 60))
                    capacidad_lote = float(maquina_info.get('capacidad_lote', 1000))
                    tiempo_setup = float(maquina_info.get('tiempo_setup_min', 5))  # ✅ NUEVO CAMPO
                    unidad_capacidad = maquina_info.get('unidad_capacidad', 'Unidades')
                    
                    # ✅ DETERMINAR CANTIDAD SEGÚN UNIDAD
                    if unidad_capacidad.lower() in ('litros', 'litro', 'lt', 'l'):
                        cantidad_para_calculo = litros_a_mezclar
                        print(f"   🧪 {etapa_info['nombre']} - Usando LITROS: {cantidad_para_calculo:.2f}")
                    else:
                        cantidad_para_calculo = cantidad_planificada
                        print(f"   📦 {etapa_info['nombre']} - Usando UNIDADES: {cantidad_para_calculo}")
                    
                    # ✅ CALCULAR TIEMPO PROPORCIONAL
                    porcentaje_uso = min(cantidad_para_calculo / capacidad_lote, 1.0)
                    tiempo_proporcional = tiempo_por_lote * porcentaje_uso
                    tiempo_real = max(tiempo_setup, tiempo_proporcional)
                    factor_optimizacion = 1.0
                    
                    print(f"      Capacidad: {capacidad_lote} {unidad_capacidad}")
                    print(f"      Uso: {porcentaje_uso*100:.2f}%")
                    print(f"      Setup: {tiempo_setup} min | Proporcional: {tiempo_proporcional:.2f} min")
                    print(f"      Tiempo REAL: {tiempo_real:.2f} min")
                    
                    maquina_nombre = maquina_info['nombre']
                    maquina_id = etapa.get('maquina_id')
                
                # ✅ CALCULAR NÚMERO DE LOTES
                if unidad_capacidad.lower() in ('litros', 'litro', 'lt', 'l'):
                    numero_lotes = math.ceil(litros_a_mezclar / capacidad_lote)
                else:
                    numero_lotes = math.ceil(cantidad_planificada / capacidad_lote)
                
                numero_lotes = max(1, numero_lotes)
                
                etapa_procesada = {
                    'id': etapa_info['id'],
                    'etapa_id': etapa_info['id'],
                    'nombre': etapa_info['nombre'],
                    'etapa_nombre': etapa_info['nombre'],
                    'maquina_id': maquina_id,
                    'maquina_nombre': maquina_nombre,
                    'capacidad_lote': int(capacidad_lote),
                    'tiempo_por_lote_min': round(tiempo_real, 2),  # ✅ TIEMPO REAL
                    'es_manual': es_manual,
                    'operarios_asignados': num_operarios,
                    'factor_optimizacion': round(factor_optimizacion, 2),
                    'numero_lotes_real': numero_lotes,
                    'unidad_capacidad': unidad_capacidad
                }
                
                etapas_procesadas.append(etapa_procesada)

                print("cantidad_para_calculo:", cantidad_para_calculo)
                print("capacidad_lote:", capacidad_lote)
                print("tiempo_por_lote:", tiempo_por_lote)
                print("tiempo_setup:", tiempo_setup)

                porcentaje_uso = min(cantidad_para_calculo / capacidad_lote, 1.0)
                tiempo_proporcional = tiempo_por_lote * porcentaje_uso
                tiempo_real = max(tiempo_setup, tiempo_proporcional)

                print("porcentaje_uso:", porcentaje_uso)
                print("tiempo_proporcional:", tiempo_proporcional)
                print("tiempo_estimado_final:", tiempo_real)

                
            except Exception as e:
                print(f"❌ Error procesando etapa {etapa_base_id}: {str(e)}")
                import traceback
                traceback.print_exc()
                continue
        
        # ✅ VALIDAR QUE HAY ETAPAS PROCESADAS
        if not etapas_procesadas:
            return jsonify({
                'success': False,
                'message': 'No se pudieron procesar las etapas. Verifique la configuración de máquinas.'
            }), 400
        
        # ✅ CALCULAR TIEMPOS TOTALES
        resumen_final = []
        total_tiempo_horas = 0
        lotes_de_produccion = 0
        
        for etapa_procesada in etapas_procesadas:
            numero_lotes = etapa_procesada['numero_lotes_real']
            tiempo_total_minutos = numero_lotes * etapa_procesada['tiempo_por_lote_min']
            tiempo_total_horas_etapa = tiempo_total_minutos / 60
            total_tiempo_horas += tiempo_total_horas_etapa
            
            lotes_de_produccion = max(lotes_de_produccion, numero_lotes)
            
            resumen_enriquecido = {
                'etapa_id': etapa_procesada['etapa_id'],
                'etapa_nombre': etapa_procesada['etapa_nombre'],
                'maquina_id': etapa_procesada['maquina_id'],        # ✅ AGREGAR ESTA LÍNEA
                'maquina_nombre': etapa_procesada['maquina_nombre'],
                'capacidad_lote': etapa_procesada['capacidad_lote'],
                'numero_lotes': numero_lotes,
                'tiempo_total_horas': round(tiempo_total_horas_etapa, 2),
                'tiempo_estimado_min': round(tiempo_total_minutos, 2),  
                'es_manual': etapa_procesada['es_manual'],
                'operarios_asignados': etapa_procesada['operarios_asignados'],
                'factor_optimizacion': etapa_procesada['factor_optimizacion'],
                'unidad_capacidad': etapa_procesada.get('unidad_capacidad', 'Litros')
            }
            
            resumen_final.append(resumen_enriquecido)
            
            print(f"   ✅ {etapa_procesada['etapa_nombre']}: {tiempo_total_minutos:.1f} min ({tiempo_total_horas_etapa:.2f} hrs)")
        
        # ✅ CALCULAR FECHA FIN
        try:
            if 'T' in fecha_inicio:
                fecha_obj = datetime.fromisoformat(fecha_inicio.replace('Z', '').split('.')[0])
            else:
                fecha_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d %H:%M')
            
            fecha_fin_obj = fecha_obj + timedelta(hours=total_tiempo_horas)
            fecha_fin_estimada = fecha_fin_obj.isoformat()
        except Exception as fecha_error:
            print(f"⚠️ Error calculando fecha fin: {fecha_error}")
            fecha_fin_estimada = fecha_inicio
        
        print(f"\n📊 RESUMEN FINAL:")
        print(f"   ⏱️ Tiempo total: {total_tiempo_horas:.2f} horas ({total_tiempo_horas*60:.0f} min)")
        print(f"   📦 Lotes: {lotes_de_produccion}")
        print(f"   📅 Fin estimado: {fecha_fin_estimada}")
        
        return jsonify({
            'success': True,
            'resumen_etapas': resumen_final,
            'totales': {
                'total_horas': round(total_tiempo_horas, 2),
                'total_lotes': lotes_de_produccion,
                'lotes_produccion': lotes_de_produccion,
                'total_etapas': len(resumen_final),
                'fecha_fin_estimada': fecha_fin_estimada,
                'cantidad_planificada': cantidad_planificada
            },
            'lotes': [],
            'metadata': {
                'fecha_calculo': datetime.now().isoformat(),
                'capacidades_respetadas': True,
                'calculo_proporcional': True,
                'litros_a_mezclar': litros_a_mezclar
            }
        })
        
    except Exception as e:
        print(f"❌ Error crítico en calcular_lotes_etapas: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}',
            'tipo_error': 'server_error'
        }), 500
    
    

@orden_produccion_rutas.route('obtener-etapas-producto', methods=['GET'])
def obtener_etapas_producto():
    """
    Devuelve TODAS las etapas con sus máquinas sugeridas para armar el proceso completo.
    """
    try:
        print(f"🔍 Obteniendo etapas...")
        etapas_dao = ProEtapasBaseDao()
        etapas = etapas_dao.getEtapasConMaquinasParaProducto()
        
        print(f"📋 Etapas obtenidas: {len(etapas) if etapas else 0}")
        if etapas:
            for etapa in etapas[:3]:  # Mostrar solo las primeras 3 para no saturar logs
                print(f"  - Etapa: {etapa.get('codigo', 'N/A')} - {etapa.get('nombre', 'N/A')}")
        
        # CONVERTIR DECIMALS ANTES DE RETORNAR JSON
        etapas_convertidas = convert_decimal_to_float(etapas)
        
        return jsonify({'success': True, 'etapas': etapas_convertidas})
            
    except Exception as e:
        print(f"❌ Error en obtener_etapas_producto: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})

def validar_orden_completa(datos):
    """Validación integral de la orden antes de crear"""
    if not datos:
        return {'valido': False, 'mensaje': 'No se recibieron datos', 'errores': []}
    
    errores = []
    
    # ✅ CAMPOS REQUERIDOS SIN 'lotes'
    campos_requeridos = ['programa_produccion_id', 'producto_id', 
                        'cantidad_planificada', 'fecha_inicio', 'etapas']
    
    for campo in campos_requeridos:
        if campo not in datos or not datos[campo]:
            errores.append(f'Campo requerido faltante: {campo}')
    
    # Validar cantidad
    try:
        cantidad = float(datos.get('cantidad_planificada', 0))
        if cantidad <= 0:
            errores.append('Cantidad planificada debe ser mayor a 0')
    except (ValueError, TypeError):
        errores.append('Cantidad planificada debe ser un número válido')
    
    # Validar etapas
    if 'etapas' in datos:
        if not isinstance(datos['etapas'], list) or len(datos['etapas']) == 0:
            errores.append('Debe incluir al menos una etapa')
        else:
            # Validar cada etapa
            for i, etapa in enumerate(datos['etapas']):
                if 'funcionarios_ids' not in etapa or not etapa['funcionarios_ids']:
                    errores.append(f'Etapa {i+1} debe tener funcionarios asignados')
                
                if etapa.get('es_manual', False):
                    if not etapa.get('capacidad_manual') or not etapa.get('tiempo_manual'):
                        errores.append(f'Etapa {i+1} manual debe tener capacidad y tiempo definidos')
                
                # Validar que funcionarios_ids sea lista de enteros
                if 'funcionarios_ids' in etapa:
                    try:
                        funcionarios = etapa['funcionarios_ids']
                        if not isinstance(funcionarios, list) or not all(isinstance(f, int) for f in funcionarios):
                            errores.append(f'Etapa {i+1} tiene IDs de funcionarios inválidos')
                    except:
                        errores.append(f'Etapa {i+1} tiene formato de funcionarios incorrecto')
    
    # ✅ ELIMINADA VALIDACIÓN DE LOTES - Ya no es necesaria
    
    return {
        'valido': len(errores) == 0,
        'mensaje': '; '.join(errores) if errores else 'Validación exitosa',
        'errores': errores
    }



def registrar_auditoria_orden(orden_id, usuario_id, accion, datos_adicionales=None):
    """Registra eventos importantes para auditoría"""
    try:
        logger.info(f"AUDITORIA - Usuario {usuario_id}: {accion} - Orden {orden_id}", 
                   extra={'datos_adicionales': datos_adicionales})
    except Exception as e:
        logger.error(f"Error en auditoría: {str(e)}")


# API para obtener productos por programa
@orden_produccion_rutas.route('obtener-productos-programa', methods=['GET'])
def get_productos_por_programa():
    programa_id = request.args.get('programa_id')
    if not programa_id:
        return jsonify({'success': False, 'message': 'ID de programa no proporcionado.'})

    try:
        programa_dao = ProgramaProduccionDao()
        productos = programa_dao.obtener_productos_por_programa(programa_id)
        
        if not productos:
            return jsonify({
                'success': False, 
                'message': 'No se encontraron productos para el programa especificado.'
            })

        # CONVERTIR DECIMALS ANTES DE RETORNAR JSON
        productos_convertidos = convert_decimal_to_float(productos)
        return jsonify({'success': True, 'productos': productos_convertidos})
    
    except Exception as e:
        logger.error(f"Error en get_productos_por_programa: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})

@orden_produccion_rutas.route('/get_necesidad_mp', methods=['GET'])
def get_necesidad_mp():
    """
    Devuelve las necesidades de materia prima desde el DAO,
    consultando los pedidos de MP por programa y producto.
    """
    try:
        programa_id = request.args.get('programa_id')
        producto_id = request.args.get('producto_id')

        if not programa_id or not producto_id:
            return jsonify({
                'success': False,
                'message': 'Faltan parámetros: programa_id y producto_id son obligatorios.'
            })

        dao = GestionarMateriaPrimaDao()
        result = dao.getNecesidadesPorProgramaYProducto(programa_id, producto_id)

        # CONVERTIR DECIMALS ANTES DE RETORNAR JSON
        result_convertido = convert_decimal_to_float(result)
        return jsonify(result_convertido)

    except Exception as e:
        logger.error(f"Error en get_necesidad_mp: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})
    

@orden_produccion_rutas.route('listar-ordenes', methods=['GET'])
def listar_ordenes():
    segmento = get_segment(request)
    page_title = "Órdenes de Producción"
    
    try:
        orden_dao = OrdenProduccionDao()
        ordenes = orden_dao.listar_ordenes()
        estadisticas = orden_dao.obtener_estadisticas_ordenes()  # ✅ AGREGAR
        
        return render_template(
            'listar-ordenes-produccion.html',
            segmento=segmento,
            page_title=page_title,
            ordenes=ordenes,
            estadisticas=estadisticas  # ✅ PASAR AL TEMPLATE
        )
    except Exception as e:
        logger.error(f"Error en listar_ordenes: {str(e)}", exc_info=True)
        
        # ✅ ESTADÍSTICAS VACÍAS EN CASO DE ERROR
        estadisticas_vacias = {
            'total': 0,
            'pendientes': 0, 
            'en_proceso': 0,
            'completadas': 0,
            'anuladas': 0
        }
        
        return render_template(
            'listar-ordenes-produccion.html',
            segmento=segmento,
            page_title=page_title,
            ordenes=[],
            estadisticas=estadisticas_vacias  # ✅ FALLBACK
        )

@orden_produccion_rutas.route('crear-orden', methods=['POST'])
def crear_orden():
    try:
        datos = request.get_json(force=True)
        usuario_id = session.get('id_usuario', 1)

        # ====================================================
        # 🧩 VALIDACIÓN INTEGRAL
        # ====================================================
        resultado_validacion = validar_orden_completa(datos)
        if not resultado_validacion.get('valido', False):
            return jsonify({
                'success': False,
                'message': resultado_validacion['mensaje'],
                'errores': resultado_validacion.get('errores', []),
                'codigo_error': 'VALIDATION_ERROR'
            }), 400

        # ====================================================
        # 🧩 EXTRACCIÓN DE CAMPOS
        # ====================================================
        programa_id = datos.get('programa_produccion_id')
        producto_id = datos.get('producto_id')
        cantidad_planificada = datos.get('cantidad_planificada')
        unidad_medida = datos.get('unidad_medida', 'Unidades')

        fecha_inicio_solo = datos.get('fecha_inicio')
        hora_inicio = datos.get('hora_inicio')
        fecha_fin_solo = datos.get('fecha_fin')
        hora_fin = datos.get('hora_fin')

        fecha_hora_inicio = datos.get('fecha_hora_inicio')
        fecha_hora_fin = datos.get('fecha_hora_fin')

        formula_id = datos.get('formula_id') ,              # ✅ NUEVO
        pedido_mp_id = datos.get('pedido_mp_id')

        estado_id = datos.get('estado_id', 5)
        observaciones = datos.get('observaciones', '')
        etapas = datos.get('etapas', [])
        lotes = datos.get('lotes', [])
        necesidades_mp = datos.get('necesidades_mp', [])

        # ====================================================
        # 🚨 VALIDACIONES CLAVE
        # ====================================================
        if not (fecha_inicio_solo and hora_inicio):
            logger.warning(f"❌ Faltan campos fecha/hora: fecha_inicio='{fecha_inicio_solo}', hora_inicio='{hora_inicio}'")
            return jsonify({
                'success': False,
                'message': 'Los campos fecha_inicio y hora_inicio son obligatorios',
                'codigo_error': 'MISSING_DATETIME_FIELDS'
            }), 400

        if not etapas:
            logger.warning("❌ No se recibieron etapas para la orden")
            return jsonify({
                'success': False,
                'message': 'Debe incluir al menos una etapa en la orden',
                'codigo_error': 'NO_ETAPAS'
            }), 400

        if not lotes:
            logger.warning("❌ No se recibieron lotes para la orden")
            return jsonify({
                'success': False,
                'message': 'Debe incluir lotes calculados para la orden',
                'codigo_error': 'NO_LOTES'
            }), 400

        # ====================================================
        # ⚙️ CREACIÓN DE ORDEN
        # ====================================================
        orden_dao = OrdenProduccionDao()

        logger.info(f"👷 Creando orden de producción - Usuario: {usuario_id}")
        logger.info(f"📦 Programa {programa_id}, Producto {producto_id}, {cantidad_planificada} {unidad_medida}")
        logger.info(f"🕒 Desde {fecha_inicio_solo} {hora_inicio} hasta {fecha_fin_solo} {hora_fin}")
        logger.info(f"🏭 Etapas: {len(etapas)} | Lotes: {len(lotes)}")

        resultado = orden_dao.crear_orden_con_etapas_y_consumo_stock_atomico(
            programa_id=programa_id,
            producto_id=producto_id,
            cantidad_planificada=cantidad_planificada,
            unidad_medida=unidad_medida,
            fecha_inicio_solo=fecha_inicio_solo,
            hora_inicio=hora_inicio,
            fecha_fin_solo=fecha_fin_solo,
            hora_fin=hora_fin,
            fecha_hora_inicio=fecha_hora_inicio,
            fecha_hora_fin=fecha_hora_fin,
            formula_id=formula_id,                          # ✅ NUEVO
            pedido_mp_id=pedido_mp_id, 
            estado_id=estado_id,
            observaciones=observaciones,
            etapas=etapas,
            lotes=lotes,
            usuario_id=usuario_id,
            necesidades_mp=necesidades_mp
        )

        # ====================================================
        # ✅ RESPUESTA
        # ====================================================
        if resultado.get('success'):
            registrar_auditoria_orden(
                orden_id=resultado['orden_id'],
                usuario_id=usuario_id,
                accion='CREAR_ORDEN',
                datos_adicionales={
                    'num_etapas': len(etapas),
                    'num_lotes': len(lotes),
                    'cantidad_planificada': cantidad_planificada,
                    'num_funcionarios_total': sum(len(etapa.get('funcionarios_ids', [])) for etapa in etapas),
                    'fecha_inicio': f"{fecha_inicio_solo} {hora_inicio}",
                    'fecha_fin': f"{fecha_fin_solo} {hora_fin}"
                }
            )

            logger.info(f"✅ Orden {resultado['nro_orden']} creada correctamente (ID: {resultado['orden_id']})")

            return jsonify({
                'success': True,
                'message': 'Orden de producción creada correctamente',
                'nro_orden': resultado['nro_orden'],
                'orden_id': resultado['orden_id'],
                'resumen': resultado.get('resumen', {})
            }), 201

        logger.error(f"❌ Error en DAO: {resultado.get('message', 'Error desconocido')}")
        return jsonify({
            'success': False,
            'message': resultado.get('message', 'Error al crear orden'),
            'codigo_error': 'CREATE_ERROR'
        }), 500

    except Exception as e:
        logger.exception(f"❌ Error crítico en crear_orden: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error interno del servidor: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        }), 500   


# ==================== AGREGAR ESTA RUTA A TU BLUEPRINT ====================
@orden_produccion_rutas.route('generar-pdf-orden-produccion', methods=['GET'])
def generar_pdf_orden_produccion():
    """
    Genera PDF de orden de producción siguiendo el patrón de pedido-mp-pdf
    """
    try:
        id_orden = request.args.get('id_orden', type=int)
        if not id_orden:
            return jsonify({'success': False, 'message': 'Falta ID de orden'}), 400

        orden_dao = OrdenProduccionDao()
        orden_completa = orden_dao.obtener_orden_completa_para_pdf(id_orden)

        print(orden_completa)
        if not orden_completa or not orden_completa.get('success'):
            return jsonify({'success': False, 'message': 'Orden no encontrada'}), 404

        # Render HTML usando mismo patrón que pedido MP
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        template = env.get_template('orden-produccion-pdf.html')

        html_renderizado = template.render(
            orden=orden_completa,
            fecha_generacion=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
            to_human_date=to_human_date
        )

        # Generar PDF en memoria
        pdf_bytes = BytesIO()
        HTML(string=html_renderizado).write_pdf(pdf_bytes)
        pdf_bytes.seek(0)

        nombre_pdf = f"orden_produccion_{orden_completa['cabecera']['nro_orden']}.pdf"
        response = send_file(
            pdf_bytes,
            mimetype='application/pdf',
            as_attachment=False,  # 👈 abrir en navegador
            download_name=nombre_pdf
        )
        response.headers['Content-Disposition'] = f'inline; filename="{nombre_pdf}"'
        return response

    except Exception as e:
        print(f"Error al generar PDF orden: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
    
@orden_produccion_rutas.route('obtener-detalle-orden/<int:orden_id>', methods=['GET'])
def obtener_detalle_orden(orden_id):
        """
        Obtiene detalles completos de una orden para mostrar en modal
        """
        try:
            orden_dao = OrdenProduccionDao()
            orden_completa = orden_dao.obtener_orden_completa_para_pdf(orden_id)
            print(f"🔍 Detalles obtenidos para orden ID {orden_id}: {orden_completa}")
            
             # CONVERTIR DECIMALES ANTES DE RETORNAR JSON
            if orden_completa and orden_completa.get('success'):
                return jsonify({
                    'success': True,
                    'orden': orden_completa
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Orden no encontrada'
                }), 404
                
        except Exception as e:
            logger.error(f"Error al obtener detalles: {str(e)}", exc_info=True)
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500

@orden_produccion_rutas.route('anular-orden', methods=['POST'])
def anular_orden():
    """
    Anula una Orden de Producción en estado Pendiente.
    ✅ Revierte stock automáticamente
    ✅ Transacción atómica
    """
    try:
        datos      = request.get_json(force=True)
        usuario_id = session.get('id_usuario', 1)

        # ══════════════════════════════════════════════
        # VALIDACIONES
        # ══════════════════════════════════════════════
        orden_id         = datos.get('orden_id')
        motivo_anulacion = datos.get('motivo_anulacion', '').strip()

        if not orden_id:
            return jsonify({
                'success': False,
                'message': 'El ID de la orden es obligatorio'
            }), 400

        if not motivo_anulacion:
            return jsonify({
                'success': False,
                'message': 'El motivo de anulación es obligatorio'
            }), 400

        if len(motivo_anulacion) < 5:
            return jsonify({
                'success': False,
                'message': 'El motivo debe tener al menos 5 caracteres'
            }), 400

        # ══════════════════════════════════════════════
        # EJECUTAR ANULACIÓN
        # ══════════════════════════════════════════════
        logger.info(f"🚫 Usuario {usuario_id} anulando orden {orden_id}")
        logger.info(f"📝 Motivo: {motivo_anulacion}")

        orden_dao  = OrdenProduccionDao()
        resultado  = orden_dao.anular_orden(
            orden_id         = int(orden_id),
            motivo_anulacion = motivo_anulacion,
            usuario_id       = usuario_id
        )

        # ══════════════════════════════════════════════
        # RESPUESTA
        # ══════════════════════════════════════════════
        if resultado.get('success'):
            logger.info(f"✅ Orden {resultado.get('nro_orden')} anulada correctamente")
            return jsonify({
                'success' : True,
                'message' : resultado.get('message'),
                'nro_orden': resultado.get('nro_orden'),
                'resumen' : resultado.get('resumen', {})
            }), 200
        else:
            logger.warning(f"⚠️ No se pudo anular: {resultado.get('message')}")
            return jsonify({
                'success': False,
                'message': resultado.get('message', 'No se pudo anular la orden')
            }), 400

    except Exception as e:
        logger.exception(f"❌ Error crítico en anular_orden: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error interno del servidor: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        }), 500