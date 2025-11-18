# app/utils/horario_produccion.py

from datetime import datetime, timedelta

class HorarioProduccion:
    """
    Clase para manejar cálculos de horarios de producción.
    Horario laboral: Lunes a Viernes, 7:00 - 17:00 (10 horas diarias)
    """
    
    HORA_INICIO = 7  # 7:00 AM
    HORA_FIN = 17    # 5:00 PM
    HORAS_POR_DIA = 10
    MINUTOS_POR_DIA = 600  # 10 horas * 60 minutos
    
    @staticmethod
    def es_dia_laboral(fecha):
        """
        Verifica si una fecha es día laboral (lunes a viernes).
        0=Lunes, 4=Viernes, 5=Sábado, 6=Domingo
        """
        return fecha.weekday() < 5
    
    @staticmethod
    def ajustar_a_horario_laboral(fecha):
        """
        Ajusta una fecha al próximo horario laboral válido.
        """
        # Si es fin de semana, mover al lunes siguiente
        while not HorarioProduccion.es_dia_laboral(fecha):
            fecha = fecha + timedelta(days=1)
        
        # Ajustar hora
        if fecha.hour < HorarioProduccion.HORA_INICIO:
            fecha = fecha.replace(hour=HorarioProduccion.HORA_INICIO, minute=0, second=0)
        elif fecha.hour >= HorarioProduccion.HORA_FIN:
            # Mover al siguiente día laboral
            fecha = fecha + timedelta(days=1)
            fecha = fecha.replace(hour=HorarioProduccion.HORA_INICIO, minute=0, second=0)
            # Verificar si el nuevo día es laboral
            while not HorarioProduccion.es_dia_laboral(fecha):
                fecha = fecha + timedelta(days=1)
        
        return fecha
    
    @staticmethod
    def calcular_fecha_fin(fecha_inicio, minutos_necesarios):
        """
        Calcula la fecha de fin considerando solo horarios laborales.
        """
        fecha_actual = HorarioProduccion.ajustar_a_horario_laboral(fecha_inicio)
        minutos_restantes = minutos_necesarios
        
        while minutos_restantes > 0:
            # Calcular minutos disponibles en el día actual
            hora_fin_dia = fecha_actual.replace(hour=HorarioProduccion.HORA_FIN, minute=0, second=0)
            minutos_hasta_fin_dia = int((hora_fin_dia - fecha_actual).total_seconds() / 60)
            
            if minutos_restantes <= minutos_hasta_fin_dia:
                # Termina en el día actual
                fecha_actual = fecha_actual + timedelta(minutes=minutos_restantes)
                minutos_restantes = 0
            else:
                # Continúa al siguiente día laboral
                minutos_restantes -= minutos_hasta_fin_dia
                fecha_actual = fecha_actual + timedelta(days=1)
                fecha_actual = fecha_actual.replace(hour=HorarioProduccion.HORA_INICIO, minute=0, second=0)
                
                # Saltar fines de semana
                while not HorarioProduccion.es_dia_laboral(fecha_actual):
                    fecha_actual = fecha_actual + timedelta(days=1)
        
        return fecha_actual
    
    @staticmethod
  # CORRECCIÓN: El cálculo debe considerar el proceso SECUENCIAL
    def calcular_lotes_por_etapa(cantidad_total, etapas_con_maquinas, fecha_inicio_str, operarios_por_etapa=None):
        """
        CORREGIDO: Optimización solo para procesos manuales - máquinas mantienen velocidad fija
        """
        try:
            # 🔧 CORRECCIÓN: Definir fecha_inicio al inicio
            # Convertir string a datetime
            if 'T' in fecha_inicio_str:
                # Para formato datetime-local: "2024-11-08T10:00"
                if len(fecha_inicio_str) == 16:  # Sin segundos
                    fecha_inicio_str += ':00'  # Agregar segundos
                fecha_inicio = datetime.fromisoformat(fecha_inicio_str.replace('Z', ''))
            else:
                # Para formato normal: "2024-11-08 10:00:00"
                fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d %H:%M:%S')
            
            # Ajustar a horario laboral
            fecha_inicio = HorarioProduccion.ajustar_a_horario_laboral(fecha_inicio)
            
            print(f"📅 Fecha inicio procesada: {fecha_inicio}")
            
        except Exception as e:
            # 🔧 CORRECCIÓN: Si hay error, usar fecha por defecto
            print(f"⚠️ Error procesando fecha '{fecha_inicio_str}': {e}")
            fecha_inicio = datetime.now().replace(
                hour=HorarioProduccion.HORA_INICIO, 
                minute=0, 
                second=0, 
                microsecond=0
            )
            print(f"📅 Usando fecha por defecto: {fecha_inicio}")

        # Validar que fecha_inicio esté definida
        if 'fecha_inicio' not in locals():
            raise ValueError("No se pudo procesar la fecha de inicio")

        # 🔄 PROCESO SECUENCIAL CORREGIDO
        # Calcular número total de lotes basado en capacidad mínima
        capacidades = []
        for etapa in etapas_con_maquinas:
            try:
                if etapa.get('es_manual', False):
                    cap = float(etapa.get('capacidad_manual', 1000))
                else:
                    cap = float(etapa.get('capacidad_lote', 12500))
                capacidades.append(cap)
            except (ValueError, TypeError):
                capacidades.append(12500)  # Valor por defecto
        
        if not capacidades:
            raise ValueError("No se encontraron capacidades válidas en las etapas")
        
        capacidad_minima = min(capacidades)
        numero_lotes_total = max(1, int((cantidad_total + capacidad_minima - 1) // capacidad_minima))
        
        print(f"📊 CÁLCULO INICIAL:")
        print(f"   - Cantidad total: {cantidad_total}")
        print(f"   - Capacidades: {capacidades}")
        print(f"   - Capacidad mínima: {capacidad_minima}")
        print(f"   - Número de lotes: {numero_lotes_total}")

        lotes = []
        resumen_etapas = []
        fecha_actual = fecha_inicio  # 🔧 USAR LA VARIABLE CORRECTA
        total_minutos = 0

        # Procesar cada lote secuencialmente
        for nro_lote in range(1, numero_lotes_total + 1):
            # Cantidad para este lote
            cantidad_restante = cantidad_total - ((nro_lote - 1) * capacidad_minima)
            cantidad_lote_actual = min(capacidad_minima, cantidad_restante)
            
            print(f"\n🔢 PROCESANDO LOTE {nro_lote}: {cantidad_lote_actual} unidades")
            
            # Este lote pasa por cada etapa
            for etapa in etapas_con_maquinas:
                try:
                    etapa_id = etapa['id']
                    es_manual = etapa.get('es_manual', False)
                    
                    # Obtener tiempo base
                    if es_manual:
                        tiempo_base_min = float(etapa.get('tiempo_manual', 60))
                    else:
                        tiempo_base_min = float(etapa.get('tiempo_por_lote_min', 60))
                    
                    # Calcular operarios
                    num_operarios = 1
                    if operarios_por_etapa and str(etapa_id) in operarios_por_etapa:
                        operarios_lista = operarios_por_etapa[str(etapa_id)]
                        if isinstance(operarios_lista, list):
                            num_operarios = len(operarios_lista)
                        else:
                            num_operarios = int(operarios_lista) if operarios_lista else 1
                        num_operarios = max(1, num_operarios)
                    
                    # ✅ OPTIMIZACIÓN SOLO PARA PROCESOS MANUALES
                    if es_manual and num_operarios > 1:
                        # Solo procesos manuales se optimizan con más operarios
                        factor_tiempo = 1 / (num_operarios ** 0.8)
                        tiempo_optimizado_min = tiempo_base_min * factor_tiempo
                        print(f"⚙️ MANUAL {etapa.get('nombre', 'Etapa')}: {num_operarios} op → {tiempo_optimizado_min:.1f}min (-{((1-factor_tiempo)*100):.1f}%)")
                    elif not es_manual and num_operarios > 1:
                        # Máquinas NO se optimizan - velocidad fija
                        tiempo_optimizado_min = tiempo_base_min  # Sin cambios
                        print(f"🤖 MÁQUINA {etapa.get('nombre', 'Etapa')}: {num_operarios} op → {tiempo_optimizado_min:.1f}min (velocidad fija)")
                    else:
                        # 1 operario (manual o máquina)
                        tiempo_optimizado_min = tiempo_base_min
                        tipo_proceso = "👷 Manual" if es_manual else "🤖 Máquina"
                        print(f"{tipo_proceso} {etapa.get('nombre', 'Etapa')}: 1 op → {tiempo_optimizado_min:.1f}min")
                    
                    # Calcular fecha fin usando HorarioProduccion
                    fecha_fin_lote = HorarioProduccion.calcular_fecha_fin(fecha_actual, tiempo_optimizado_min)
                    
                    # Crear registro de lote
                    lotes.append({
                        'etapa_id': etapa_id,
                        'nro_lote': nro_lote,
                        'cantidad_lote': cantidad_lote_actual,
                        'fecha_inicio': fecha_actual.isoformat(),
                        'fecha_fin': fecha_fin_lote.isoformat(),
                        'operarios_asignados': num_operarios,
                        'tiempo_lote_min': round(tiempo_optimizado_min, 2),
                        'tiempo_original_min': tiempo_base_min,
                        'es_manual': es_manual,
                        'optimizado': es_manual and num_operarios > 1
                    })
                    
                    # Actualizar para siguiente etapa
                    fecha_actual = fecha_fin_lote
                    total_minutos += tiempo_optimizado_min
                    
                except Exception as e:
                    print(f"❌ Error procesando etapa {etapa.get('id', 'N/A')}: {e}")
                    continue

        # Generar resumen por etapa
        for etapa in etapas_con_maquinas:
            try:
                etapa_id = etapa['id']
                es_manual = etapa.get('es_manual', False)
                
                # Datos base
                if es_manual:
                    tiempo_base_min = float(etapa.get('tiempo_manual', 60))
                    capacidad_etapa = float(etapa.get('capacidad_manual', 1000))
                else:
                    tiempo_base_min = float(etapa.get('tiempo_por_lote_min', 60))
                    capacidad_etapa = float(etapa.get('capacidad_lote', 12500))
                
                # Operarios
                num_operarios = 1
                if operarios_por_etapa and str(etapa_id) in operarios_por_etapa:
                    operarios_lista = operarios_por_etapa[str(etapa_id)]
                    if isinstance(operarios_lista, list):
                        num_operarios = len(operarios_lista)
                    else:
                        num_operarios = int(operarios_lista) if operarios_lista else 1
                    num_operarios = max(1, num_operarios)
                
                # ✅ OPTIMIZACIÓN EN RESUMEN - SOLO MANUALES
                if es_manual and num_operarios > 1:
                    factor_tiempo = 1 / (num_operarios ** 0.8)
                    tiempo_optimizado_min = tiempo_base_min * factor_tiempo
                    optimizado = True
                    mejora_porcentaje = round((1 - factor_tiempo) * 100, 1)
                    tipo_proceso = "Manual"
                else:
                    tiempo_optimizado_min = tiempo_base_min  # Máquina = velocidad fija
                    optimizado = False
                    mejora_porcentaje = 0
                    tipo_proceso = "Manual" if es_manual else "Máquina"
                
                tiempo_total_etapa = numero_lotes_total * tiempo_optimizado_min
                
                resumen_etapas.append({
                    'etapa_id': etapa_id,
                    'etapa_nombre': etapa.get('nombre', f'Etapa {etapa_id}'),
                    'etapa_codigo': etapa.get('codigo', ''),
                    'maquina_nombre': etapa.get('maquina_nombre', 'N/A'),
                    'capacidad_lote': capacidad_etapa,
                    'numero_lotes': numero_lotes_total,
                    'tiempo_total_horas': round(tiempo_total_etapa / 60, 2),
                    'tiempo_por_lote_min': round(tiempo_optimizado_min, 2),
                    'tiempo_original_min': tiempo_base_min,
                    'operarios_asignados': num_operarios,
                    'es_manual': es_manual,
                    'tipo_proceso': tipo_proceso,
                    'optimizado': optimizado,
                    'mejora_tiempo_porcentaje': mejora_porcentaje,
                    'razon_optimizacion': f"{'Proceso manual optimizable' if es_manual else 'Máquina con velocidad fija'}"
                })
                
            except Exception as e:
                print(f"❌ Error en resumen de etapa {etapa.get('id', 'N/A')}: {e}")
                continue

        # 🔧 RESULTADO FINAL CON fecha_inicio DEFINIDA
        total_operarios_calculado = 0
        etapas_optimizadas = 0
        
        if operarios_por_etapa:
            for ops in operarios_por_etapa.values():
                if isinstance(ops, list):
                    total_operarios_calculado += len(ops)
                else:
                    total_operarios_calculado += ops if ops else 1
        else:
            total_operarios_calculado = len(etapas_con_maquinas)  # 1 por etapa por defecto
        
        # Contar etapas optimizadas
        for etapa in resumen_etapas:
            if etapa['optimizado']:
                etapas_optimizadas += 1
        
        resultado = {
            'lotes': lotes,
            'resumen_etapas': resumen_etapas,
            'totales': {
                'total_lotes': numero_lotes_total,
                'total_horas': round(total_minutos / 60, 2),
                'total_minutos': total_minutos,
                'fecha_inicio': fecha_inicio.isoformat(),
                'fecha_fin_estimada': fecha_actual.isoformat(),
                'cantidad_total': cantidad_total,
                'total_operarios': total_operarios_calculado,
                'etapas_optimizadas': etapas_optimizadas,
                'etapas_manuales': sum(1 for e in etapas_con_maquinas if e.get('es_manual', False)),
                'etapas_maquina': sum(1 for e in etapas_con_maquinas if not e.get('es_manual', False)),
                'proceso_tipo': 'secuencial'
            }
        }
        
        print(f"\n✅ CÁLCULO COMPLETADO:")
        print(f"   - Total lotes: {numero_lotes_total}")
        print(f"   - Tiempo total: {round(total_minutos/60, 1)} horas")
        print(f"   - Total operarios: {total_operarios_calculado}")
        print(f"   - Etapas optimizadas: {etapas_optimizadas} de {len(etapas_con_maquinas)}")
        print(f"   - Máquinas: {resultado['totales']['etapas_maquina']}, Manuales: {resultado['totales']['etapas_manuales']}")
        print(f"   - Fecha inicio: {fecha_inicio}")
        print(f"   - Fecha fin: {fecha_actual}")
        
        return resultado