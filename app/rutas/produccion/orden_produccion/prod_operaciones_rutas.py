from flask import Blueprint, session, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, to_human_date, fecha_hora_actual_gmt
from app.dao.produccion.orden_produccion_dao import OrdenProduccionDao
from app.dao.produccion.prod_operaciones_dao import ProdOperacionesDAO
from app.dao.ref_produccion.prod_causas_parada_dao import ProdCausasParadaDao
from app.dao.ref_produccion.prod_etapas_base_dao import ProEtapasBaseDao
from app.dao.ref_produccion.prod_paradas_dao import ProdParadasDao
import json
import logging
from datetime import datetime
from decimal import Decimal

# Configurar logger
logger = logging.getLogger('prod_operaciones')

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

prod_operaciones_rutas = Blueprint("prod_operaciones", __name__, template_folder="templates")

@prod_operaciones_rutas.route('index-prod-operaciones/<int:orden_id>', methods=['GET'])  # ✅ NUEVA
@prod_operaciones_rutas.route('index-prod-operaciones', methods=['GET'])
def index_prod_operaciones(orden_id=None):
    """
    Página principal del formulario de inicio de operaciones
    """
    try:
        segmento = get_segment(request)
        page_title = "Inicio de Operaciones"
        
        # DAOs necesarios
        operaciones_dao = ProdOperacionesDAO()
        causas_dao = ProdCausasParadaDao()
        
        # Usuario actual
        username_creado = session.get('username', 'Usuario')
        id_usuario = session.get('id_usuario', 1)
        
        logger.info(f"👤 Usuario {username_creado} (ID: {id_usuario}) accediendo a inicio de operaciones")
        
        # Obtener órdenes pendientes (estado 5)
        ordenes_pendientes = operaciones_dao.obtener_ordenes_pendientes()
        logger.info(f"📋 Se encontraron {len(ordenes_pendientes)} órdenes pendientes")
        
        # Obtener causas de parada activas
        causas_parada = causas_dao.getCausasParada()
        if causas_parada:
            causas_parada = convert_decimal_to_float(causas_parada)
        
        logger.info(f"⚠️ Se encontraron {len(causas_parada) if causas_parada else 0} causas de parada")
        
        return render_template(
            'index-prod-operaciones.html',
            segmento=segmento,
            page_title=page_title,
            ordenes_pendientes=ordenes_pendientes,
            causas_parada=causas_parada,
            usuario_actual=username_creado,
            usuario_id=id_usuario,
            orden_preseleccionada_id=orden_id  # ✅ AGREGAR ESTE PARÁMETRO
        )
        
    except Exception as e:
        logger.error(f"❌ Error al cargar inicio de operaciones: {str(e)}", exc_info=True)
        return render_template(
            'error.html', 
            segmento=get_segment(request),
            mensaje="Error al cargar la página de operaciones"
        )


@prod_operaciones_rutas.route('obtener-etapas-orden', methods=['GET'])
def obtener_etapas_orden():
    """
    Obtiene las etapas de una orden específica con información completa
    """
    try:
        orden_id = request.args.get('orden_id')
        
        if not orden_id:
            logger.warning("❌ Solicitud sin orden_id")
            return jsonify({'success': False, 'message': 'ID de orden requerido'})
        
        logger.info(f"🔍 Obteniendo ciclos físicos para orden ID: {orden_id}")
        
        operaciones_dao = ProdOperacionesDAO()
        ciclos = operaciones_dao.obtener_etapas_orden(orden_id)

        if not ciclos:
            logger.warning(f"⚠️ No se encontraron ciclos para la orden {orden_id}")
            return jsonify({
                'success': False, 
                'message': f'No se encontraron ciclos para la orden {orden_id}'
            })
        
        # Convertir decimals para JSON
        ciclos_convertidos = convert_decimal_to_float(ciclos)  # ✅ CORREGIDO: ciclos en lugar de etapas
        
        logger.info(f"✅ Se encontraron {len(ciclos)} ciclos físicos para la orden {orden_id}")  # ✅ CORREGIDO: ciclos
        
        return jsonify({
            'success': True,
            'etapas': ciclos_convertidos,  # ✅ Mantener nombre 'etapas' para compatibilidad con frontend
            'message': f'Se encontraron {len(ciclos)} ciclos físicos'  # ✅ CORREGIDO: ciclos
        })
        
    except Exception as e:
        logger.error(f"❌ Error al obtener ciclos de orden: {str(e)}", exc_info=True)  # ✅ CORREGIDO: ciclos
        return jsonify({
            'success': False, 
            'message': f'Error interno: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })
    

@prod_operaciones_rutas.route('iniciar-etapa', methods=['POST'])
def iniciar_etapa():
    """
    Inicia una etapa de producción (cambia estado de pendiente a en proceso)
    """
    try:
        ciclo_id = request.form.get('etapa_id')  # ✅ Frontend envía como 'etapa_id' pero es realmente ciclo_id
        observaciones = request.form.get('observaciones', '').strip()
        usuario_id = request.form.get('usuario_id')
        
        # Validaciones
        if not ciclo_id or not usuario_id:
            logger.warning(f"❌ Datos incompletos - ciclo_id: {ciclo_id}, usuario_id: {usuario_id}")
            return jsonify({
                'success': False, 
                'message': 'Datos incompletos: ciclo_id y usuario_id son requeridos'
            })
        
        try:
            ciclo_id = int(ciclo_id)  # ✅ Cambiar nombre de variable
            usuario_id = int(usuario_id)
        except ValueError:
            logger.warning(f"❌ IDs inválidos - ciclo_id: {ciclo_id}, usuario_id: {usuario_id}")
            return jsonify({
                'success': False, 
                'message': 'Los IDs deben ser números válidos'
            })
        
        logger.info(f"🚀 Iniciando ciclo {ciclo_id} por usuario {usuario_id}")  # ✅ Actualizar mensaje
        if observaciones:
            logger.info(f"📝 Observaciones: {observaciones}")
        
        operaciones_dao = ProdOperacionesDAO()
        resultado = operaciones_dao.iniciar_etapa_produccion(
            ciclo_id=ciclo_id,  # ✅ CAMBIO PRINCIPAL: Pasar como ciclo_id
            usuario_id=usuario_id,
            observaciones_inicio=observaciones
        )
        
        if resultado.get('success'):
            logger.info(f"✅ Ciclo {ciclo_id} iniciado exitosamente")  # ✅ Actualizar mensaje
        else:
            logger.warning(f"⚠️ No se pudo iniciar ciclo {ciclo_id}: {resultado.get('message')}")
        
        return jsonify(resultado)
        
    except Exception as e:
        logger.error(f"❌ Error crítico al iniciar ciclo: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno del servidor: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })

@prod_operaciones_rutas.route('registrar-avance', methods=['POST'])
def registrar_avance():
    try:
        # ✅ 1. OBTENER DATOS CON DEFAULTS SEGUROS
        etapa_id = request.form.get('etapa_id')
        usuario_id = request.form.get('usuario_id')
        observaciones = request.form.get('observaciones', '').strip()
        
        cantidad_producida = request.form.get('cantidad_producida', '0')
        cantidad_merma = request.form.get('cantidad_merma', '0')
        cantidad_rechazada = request.form.get('cantidad_rechazada', '0')
        cantidad_perdida = request.form.get('cantidad_perdida', '0')
        
        # ✅ NUEVO: Mermas por insumo
        mermas_insumos_json = request.form.get('mermas_insumos')
        mermas_insumos = []
        if mermas_insumos_json:
            try:
                mermas_insumos = json.loads(mermas_insumos_json)
                logger.info(f"📦 Mermas por insumos recibidas: {len(mermas_insumos)}")
            except json.JSONDecodeError:
                logger.warning("⚠️ Error al decodificar mermas_insumos JSON")
        
        # ✅ 2. VALIDACIONES BÁSICAS
        if not etapa_id or not usuario_id:
            return jsonify({
                'success': False,
                'message': 'Faltan datos obligatorios (etapa_id o usuario_id)'
            })
        
        # ✅ 3. CONVERSIONES SEGURAS CON TRY/EXCEPT
        try:
            ciclo_id = int(etapa_id)
            usuario_id = int(usuario_id)
            
            # Convertir cantidades de forma segura
            cantidad_producida = float(cantidad_producida) if cantidad_producida else 0.0
            cantidad_merma = float(cantidad_merma) if cantidad_merma else 0.0
            cantidad_rechazada = float(cantidad_rechazada) if cantidad_rechazada else 0.0
            cantidad_perdida = float(cantidad_perdida) if cantidad_perdida else 0.0
            
        except (ValueError, TypeError) as e:
            logger.error(f"❌ Error al convertir datos numéricos: {str(e)}")
            return jsonify({
                'success': False,
                'message': 'Error: Los datos numéricos no son válidos'
            })
        
        # ✅ 4. LOG DE DATOS RECIBIDOS
        logger.info(f"\n📥 Registrar avance - Datos recibidos:")
        logger.info(f"   - ciclo_id: {ciclo_id}")
        logger.info(f"   - cantidad_producida: {cantidad_producida}")
        logger.info(f"   - cantidad_merma: {cantidad_merma}")
        logger.info(f"   - cantidad_rechazada: {cantidad_rechazada}")
        logger.info(f"   - cantidad_perdida: {cantidad_perdida}")
        logger.info(f"   - usuario_id: {usuario_id}")
        logger.info(f"   - mermas_insumos: {len(mermas_insumos)} items" if mermas_insumos else "   - mermas_insumos: None")
        
        # ✅ 5. Verificar tipo de etapa
        operaciones_dao_temp = ProdOperacionesDAO()
        es_etapa_preparacion = operaciones_dao_temp.verificar_tipo_etapa(ciclo_id)
        
        if es_etapa_preparacion:
            logger.info(f"🧪 Etapa de preparación detectada - procesando mermas por insumo")
        else:
            logger.info(f"🏭 Etapa de producción normal")
        
        # ✅ 6. Llamar al DAO
        operaciones_dao = ProdOperacionesDAO()
        resultado = operaciones_dao.registrar_avance_etapa(
            ciclo_id=ciclo_id,
            cantidad_producida=cantidad_producida,
            cantidad_merma=cantidad_merma,
            cantidad_perdida=cantidad_perdida,
            cantidad_rechazada=cantidad_rechazada,
            observaciones=observaciones,
            usuario_id=usuario_id,
            mermas_insumos=mermas_insumos
        )
        
        # ✅ 7. Log de resultado
        if resultado.get('success'):
            logger.info(f"✅ Avance registrado exitosamente")
        else:
            logger.warning(f"⚠️ Avance no registrado: {resultado.get('message')}")
        
        return jsonify(resultado)
        
    except Exception as e:
        logger.error(f"❌ Error crítico al registrar avance: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno del servidor: {str(e)}'
        })


@prod_operaciones_rutas.route('registrar-parada', methods=['POST'])
def registrar_parada():
    """
    Registra una parada en la producción con causa y tiempos
    """
    try:
        # Extraer datos del formulario
        ciclo_id = request.form.get('etapa_id')  # ✅ Frontend envía 'etapa_id' pero es ciclo_id
        tipo_parada = request.form.get('tipo_parada')
        causa_id = request.form.get('causa_id')
        hora_inicio = request.form.get('hora_inicio')  # "21:08"
        hora_fin = request.form.get('hora_fin', '').strip()  # "21:20" o ""
        descripcion = request.form.get('descripcion', '').strip()
        observaciones = request.form.get('observaciones', '').strip()
        usuario_id = request.form.get('usuario_id')
        
        # Validaciones básicas
        campos_requeridos = {
            'ciclo_id': ciclo_id,
            'tipo_parada': tipo_parada,
            'causa_id': causa_id,
            'hora_inicio': hora_inicio,
            'descripcion': descripcion,
            'usuario_id': usuario_id
        }
        
        campos_faltantes = [campo for campo, valor in campos_requeridos.items() if not valor]
        if campos_faltantes:
            logger.warning(f"❌ Campos requeridos faltantes: {campos_faltantes}")
            return jsonify({
                'success': False, 
                'message': f'Campos requeridos faltantes: {", ".join(campos_faltantes)}'
            })
        
        # Conversiones numéricas
        try:
            ciclo_id = int(ciclo_id)
            causa_id = int(causa_id)
            usuario_id = int(usuario_id)
        except ValueError:
            logger.warning(f"❌ Error en conversión de IDs numéricos")
            return jsonify({
                'success': False, 
                'message': 'Los IDs deben ser números válidos'
            })
        
        # Validación de formato de hora HH:MM
        try:
            datetime.strptime(hora_inicio, '%H:%M')
            if hora_fin:
                datetime.strptime(hora_fin, '%H:%M')
        except ValueError:
            logger.warning(f"❌ Formato de hora inválido: inicio={hora_inicio}, fin={hora_fin}")
            return jsonify({
                'success': False, 
                'message': 'Formato de hora inválido (debe ser HH:MM)'
            })
        
        logger.info(f"⏸️ Registrando parada - Ciclo: {ciclo_id}, Tipo: {tipo_parada}, Causa: {causa_id}")
        logger.info(f"⏰ Horarios - Inicio: {hora_inicio}, Fin: {hora_fin or 'No especificado'}")
        
        operaciones_dao = ProdOperacionesDAO()
        resultado = operaciones_dao.registrar_parada_etapa(
            ciclo_id=ciclo_id,
            tipo_parada=tipo_parada,
            causa_id=causa_id,
            descripcion=descripcion,
            hora_inicio=hora_inicio,  # "21:08" - El DAO agregará fecha y segundos
            hora_fin=hora_fin if hora_fin else None,  # "21:20" o None
            observaciones=observaciones,
            usuario_id=usuario_id
        )
        
        if resultado.get('success'):
            logger.info(f"✅ Parada registrada exitosamente para ciclo {ciclo_id}")
        else:
            logger.warning(f"⚠️ Error al registrar parada: {resultado.get('message')}")
        
        return jsonify(resultado)
        
    except Exception as e:
        logger.error(f"❌ Error crítico al registrar parada: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno del servidor: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })
    
@prod_operaciones_rutas.route('finalizar-etapa', methods=['POST'])
def finalizar_etapa():
    """
    Finaliza una etapa de producción (cambia estado a completado)
    """
    try:
        ciclo_id = request.form.get('etapa_id')  # ✅ Frontend envía 'etapa_id' pero es ciclo_id
        observaciones = request.form.get('observaciones', '').strip()
        usuario_id = request.form.get('usuario_id')
        
        # Validaciones
        if not ciclo_id or not usuario_id:
            logger.warning(f"❌ Datos incompletos - ciclo_id: {ciclo_id}, usuario_id: {usuario_id}")
            return jsonify({
                'success': False, 
                'message': 'Datos incompletos: ciclo_id y usuario_id son requeridos'
            })
        
        try:
            ciclo_id = int(ciclo_id)
            usuario_id = int(usuario_id)
        except ValueError:
            logger.warning(f"❌ IDs inválidos - ciclo_id: {ciclo_id}, usuario_id: {usuario_id}")
            return jsonify({
                'success': False, 
                'message': 'Los IDs deben ser números válidos'
            })
        
        logger.info(f"🏁 Finalizando ciclo {ciclo_id} por usuario {usuario_id}")
        if observaciones:
            logger.info(f"📝 Observaciones finales: {observaciones}")
        
        operaciones_dao = ProdOperacionesDAO()
        resultado = operaciones_dao.finalizar_etapa_produccion(
            ciclo_id=ciclo_id,  # ✅ IMPORTANTE: Usar ciclo_id, no etapa_id
            usuario_id=usuario_id,
            observaciones_fin=observaciones
        )
        
        if resultado.get('success'):
            logger.info(f"✅ Ciclo {ciclo_id} finalizado exitosamente")
        else:
            logger.warning(f"⚠️ No se pudo finalizar ciclo {ciclo_id}: {resultado.get('message')}")
        
        return jsonify(resultado)
        
    except Exception as e:
        logger.error(f"❌ Error crítico al finalizar ciclo: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno del servidor: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })

@prod_operaciones_rutas.route('ver-paradas-etapa', methods=['GET'])
def ver_paradas_etapa():
    """
    Obtiene el historial de paradas de una etapa específica
    """
    try:
        etapa_id = request.args.get('etapa_id')
        
        if not etapa_id:
            logger.warning("❌ Solicitud sin etapa_id")
            return jsonify({'success': False, 'message': 'ID de etapa requerido'})
        
        try:
            etapa_id = int(etapa_id)
        except ValueError:
            return jsonify({'success': False, 'message': 'ID de etapa debe ser un número válido'})
        
        logger.info(f"📊 Consultando paradas para etapa {etapa_id}")
        
        operaciones_dao = ProdOperacionesDAO()
        paradas = operaciones_dao.obtener_paradas_etapa(etapa_id)
        
        # Convertir decimals para JSON
        paradas_convertidas = convert_decimal_to_float(paradas)
        
        logger.info(f"✅ Se encontraron {len(paradas)} paradas para la etapa {etapa_id}")
        
        return jsonify({
            'success': True,
            'paradas': paradas_convertidas,
            'message': f'Se encontraron {len(paradas)} paradas'
        })
        
    except Exception as e:
        logger.error(f"❌ Error al obtener paradas de etapa: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })

@prod_operaciones_rutas.route('resumen-orden', methods=['GET'])
def resumen_orden():
    """
    Obtiene un resumen completo del estado de una orden de producción
    """
    try:
        orden_id = request.args.get('orden_id')
        
        if not orden_id:
            logger.warning("❌ Solicitud sin orden_id")
            return jsonify({'success': False, 'message': 'ID de orden requerido'})
        
        try:
            orden_id = int(orden_id)
        except ValueError:
            return jsonify({'success': False, 'message': 'ID de orden debe ser un número válido'})
        
        logger.info(f"📈 Generando resumen para orden {orden_id}")
        
        operaciones_dao = ProdOperacionesDAO()
        resumen = operaciones_dao.obtener_resumen_orden(orden_id)
        
        if not resumen:
            logger.warning(f"⚠️ No se encontró información para la orden {orden_id}")
            return jsonify({
                'success': False, 
                'message': f'No se encontró información para la orden {orden_id}'
            })
        
        # Convertir decimals para JSON
        resumen_convertido = convert_decimal_to_float(resumen)
        
        logger.info(f"✅ Resumen generado exitosamente para orden {orden_id}")
        
        return jsonify({
            'success': True,
            'resumen': resumen_convertido
        })
        
    except Exception as e:
        logger.error(f"❌ Error al generar resumen de orden: {str(e)}", exc_info=True)
        return jsonify({
            'success': False, 
            'message': f'Error interno: {str(e)}',
            'codigo_error': 'SERVER_ERROR'
        })

def registrar_auditoria_operacion(etapa_id, usuario_id, accion, datos_adicionales=None):
    """Registra eventos importantes de operaciones para auditoría"""
    try:
        logger.info(
            f"AUDITORIA_OPERACIONES - Usuario {usuario_id}: {accion} - Etapa {etapa_id}", 
            extra={'datos_adicionales': datos_adicionales}
        )
    except Exception as e:
        logger.error(f"Error en auditoría de operaciones: {str(e)}")


@prod_operaciones_rutas.route('obtener-insumos-preparacion', methods=['GET'])
def obtener_insumos_preparacion():
    """
    Devuelve la lista de insumos requeridos para la orden seleccionada.
    ciclo_id se recibe solo por compatibilidad con el frontend.
    """
    try:
        orden_id = request.args.get('orden_id')
        ciclo_id = request.args.get('ciclo_id')  # no usado, pero se acepta

        if not orden_id:
            return jsonify({'success': False, 'message': 'orden_id es requerido'})

        orden_id = int(orden_id)

        dao = ProdOperacionesDAO()
        insumos = dao.obtener_lista_preparacion_mp(orden_id)

        # 🔥🔥🔥 SOLUCIÓN DEL ERROR DECIMAL 🔥🔥🔥
        insumos = convert_decimal_to_float(insumos)

        return jsonify({
            'success': True,
            'insumos': insumos,
            'ciclo_id': ciclo_id
        })

    except Exception as e:
        logger.error(f"❌ Error obtener-insumos-preparacion: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'message': 'Error interno'})

    


@prod_operaciones_rutas.route('marcar-insumo-preparado', methods=['POST'])
def marcar_insumo_preparado():
    """
    Marca un insumo como preparado dentro de la etapa de Preparación de MP
    """
    try:
        item_id = request.form.get('item_id')
        usuario_id = request.form.get('usuario_id')
        observaciones = request.form.get('observaciones', '').strip()

        if not item_id or not usuario_id:
            return jsonify({'success': False, 'message': 'item_id y usuario_id son requeridos'})

        try:
            item_id = int(item_id)
            usuario_id = int(usuario_id)
        except ValueError:
            return jsonify({'success': False, 'message': 'IDs inválidos'})

        operaciones_dao = ProdOperacionesDAO()
        resp = operaciones_dao.marcar_item_preparado(
            item_id=item_id,
            usuario_id=usuario_id,
            observaciones=observaciones
        )

        return jsonify(resp)

    except Exception as e:
        logger.error(f"❌ Error marcar-insumo-preparado: {str(e)}")
        return jsonify({'success': False, 'message': 'Error interno'})

