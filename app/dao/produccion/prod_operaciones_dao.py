from app.conexion.Conexion import Conexion
from datetime import datetime
from app.dao.produccion.programa_produccion_dao import ProgramaProduccionDao

class ProdOperacionesDAO:

    # ================================
    #   OBTENER ÓRDENES PENDIENTES
    # ================================
    def obtener_ordenes_pendientes(self):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:

            cur.execute("""
                SELECT 
                    id,
                    nro_orden,
                    producto_id,
                    cantidad_planificada,
                    (SELECT descripcion FROM items WHERE codigo_item = producto_id) AS producto_descripcion
                FROM orden_produccion_cabecera
                WHERE estado_id in(5, 18) AND activo = TRUE
                ORDER BY fecha_creacion DESC
            """)

            columnas = [col[0] for col in cur.description]
            return [dict(zip(columnas, fila)) for fila in cur.fetchall()]

        except Exception as e:
            print(f"❌ Error obtener_ordenes_pendientes: {str(e)}")
            return []
        finally:
            cur.close()
            con.close()

    def iniciar_etapa_produccion(self, ciclo_id, usuario_id, observaciones_inicio=""):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            print(f"🔍 DEBUG: Iniciando ciclo_id={ciclo_id} por usuario={usuario_id}")
            
            # ✅ CORRECCIÓN: Capturar TIMESTAMP completo + campos separados
            ahora = datetime.now()
            fecha_timestamp = ahora              # ✅ TIMESTAMP completo: 2025-11-16 22:37:49.707
            fecha_solo = ahora.date()            # ✅ Solo fecha: 2025-11-16
            hora = ahora.strftime("%H:%M:%S")    # ✅ Solo hora: 22:37:49

            # ✅ 1. Actualizar el ciclo físico directamente
            cur.execute("""
                UPDATE prod_lotes_ciclos_fisicos
                SET 
                    estado = 'en_proceso',
                    estado_id = 18,  -- ← AGREGAR ESTA LÍNEA
                    fecha_inicio = NOW()
                WHERE id = %s
            """, (ciclo_id,))
            
            filas_ciclo = cur.rowcount
            print(f"🔍 DEBUG: Ciclo físico - filas afectadas: {filas_ciclo}")

            # ✅ 2. CORRECCIÓN: Actualizar etapa con TIMESTAMP completo
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET 
                    fecha_inicio = %s,           -- ✅ TIMESTAMP completo
                    fecha_inicio_solo = %s,      -- ✅ Solo fecha
                    hora_inicio = %s,            -- ✅ Solo hora
                    observaciones = CONCAT(COALESCE(observaciones, ''), '\nInicio: ', %s),
                    usuario_modificador_id = %s
                WHERE id = (
                    SELECT etapa_id FROM prod_lotes_ciclos_fisicos WHERE id = %s
                )
            """, (fecha_timestamp, fecha_solo, hora, observaciones_inicio, usuario_id, ciclo_id))
            
            filas_etapa = cur.rowcount
            print(f"🔍 DEBUG: Etapa - filas afectadas: {filas_etapa}")
            # ✅ NUEVO: Obtener etapa_id para recalcular estado
            cur.execute("SELECT etapa_id FROM prod_lotes_ciclos_fisicos WHERE id = %s", (ciclo_id,))
            etapa_id = cur.fetchone()[0]
            
            # ✅ NUEVO: Recalcular estado de la etapa basado en TODOS los ciclos
            self._actualizar_estado_etapa(etapa_id, cur, con)


            # ✅ 3. ACTUALIZAR ORDEN (SOLO SI ES LA PRIMERA ETAPA)
            cur.execute("""
                UPDATE orden_produccion_cabecera 
                SET 
                    estado_id = 18,                                          -- Siempre actualizar estado
                    fecha_inicio = COALESCE(fecha_inicio, %s),               -- ✅ Solo si es NULL
                    fecha_inicio_solo = COALESCE(fecha_inicio_solo, %s),     -- ✅ Solo si es NULL
                    hora_inicio = COALESCE(hora_inicio, %s)                  -- ✅ Solo si es NULL
                WHERE id = (
                    SELECT orden_produccion_id 
                    FROM prod_lotes_ciclos_fisicos 
                    WHERE id = %s
                )
            """, (fecha_timestamp, fecha_solo, hora, ciclo_id))

            filas_orden = cur.rowcount
            print(f"🔄 Orden actualizada: {filas_orden} fila(s)")

            if filas_ciclo == 0:
                print(f"❌ WARNING: No se encontró ciclo con ID {ciclo_id}")
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}


              # ✅ NUEVO 4: ACTUALIZAR ESTADO DEL DETALLE DEL PROGRAMA A 'EN_PROCESO'
            cur.execute("""
                UPDATE programa_produccion_detalle
                    SET 
                        estado_op = 'EN_PROCESO',
                        fecha_modificacion = NOW()
                    WHERE id_programa = (
                        SELECT opc.programa_produccion_id
                        FROM orden_produccion_cabecera opc
                        INNER JOIN prod_lotes_ciclos_fisicos plcf 
                        ON plcf.orden_produccion_id = opc.id
                        WHERE plcf.id = %s
                        AND opc.programa_produccion_id IS NOT NULL  ) and 
                        codigo_item  = (
                        SELECT opc.producto_id 
                        FROM orden_produccion_cabecera opc
                        INNER JOIN prod_lotes_ciclos_fisicos plcf 
                        ON plcf.orden_produccion_id = opc.id
                        WHERE plcf.id = %s
                        AND opc.programa_produccion_id IS NOT NULL ) 
            """, (ciclo_id,ciclo_id,))
            
            filas_programa_detalle = cur.rowcount
            print(f"🔄 Programa detalle actualizado: {filas_programa_detalle} fila(s)")
            
            # ✅ Opcional: Log si no se actualizó (puede que no haya programa vinculado)
            if filas_programa_detalle == 0:
                print(f"ℹ️ INFO: No se actualizó programa_produccion_detalle - puede que no haya vinculación o ya esté EN_PROCESO")

            if filas_ciclo == 0:
                print(f"❌ WARNING: No se encontró ciclo con ID {ciclo_id}")
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}

            con.commit()
            print(f"✅ DEBUG: Ciclo {ciclo_id} iniciado exitosamente")
            return {'success': True, 'message': 'Ciclo iniciado correctamente'}

        except Exception as e:
            con.rollback()
            print(f"❌ Error iniciar_etapa_produccion: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()
    # ================================
    #   REGISTRAR AVANCE
    # ================================
    def registrar_avance_etapa(self, ciclo_id, cantidad_producida, cantidad_merma, cantidad_perdida,
                cantidad_rechazada, observaciones, usuario_id, mermas_insumos=None):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            print(f"\n🔍 ===== DEBUG REGISTRAR AVANCE =====")
            print(f"📋 Parámetros recibidos:")
            print(f"   - ciclo_id: {ciclo_id}")
            print(f"   - cantidad_producida: {cantidad_producida}")
            print(f"   - cantidad_merma: {cantidad_merma}")
            print(f"   - cantidad_perdida: {cantidad_perdida}")
            print(f"   - cantidad_rechazada: {cantidad_rechazada}")
            print(f"   - observaciones: '{observaciones}'")
            print(f"   - usuario_id: {usuario_id}")
            
            # ✅ 1. Obtener información del ciclo CON DESPERDICIOS ACUMULADOS DE LA ETAPA
            cur.execute("""
                SELECT 
                    lc.etapa_id,
                    lc.cantidad_planificada,
                    eb.orden as orden_etapa,
                    -- ✅ DISPONIBLE REAL: buenas de etapa anterior
                    CASE 
                        WHEN eb.orden = 1 THEN lc.cantidad_planificada
                        ELSE COALESCE((
                            SELECT SUM(lc_anterior.cantidad_real_producida)
                            FROM prod_lotes_ciclos_fisicos lc_anterior
                            INNER JOIN prod_orden_produccion_etapas e_anterior ON lc_anterior.etapa_id = e_anterior.id
                            INNER JOIN prod_etapas_base eb_anterior ON eb_anterior.id = e_anterior.etapa_base_id
                            WHERE e_anterior.orden_produccion_id = e.orden_produccion_id
                            AND eb_anterior.orden = eb.orden - 1
                            AND e_anterior.activo = TRUE
                        ), lc.cantidad_planificada)
                    END as cantidad_disponible_real,
                    COALESCE(lc.cantidad_real_producida, 0) as cantidad_buenas_producidas,
                    COALESCE(e.total_merma, 0) as total_merma_etapa,
                    COALESCE(e.total_rechazado, 0) as total_rechazado_etapa,
                    COALESCE(e.total_perdida, 0) as total_perdida_etapa
                FROM prod_lotes_ciclos_fisicos lc
                LEFT JOIN prod_orden_produccion_etapas e ON lc.etapa_id = e.id
                LEFT JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                WHERE lc.id = %s
            """, (ciclo_id,))

            resultado = cur.fetchone()
            if not resultado:
                print(f"❌ ERROR: No se encontró ciclo con ID {ciclo_id}")
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}

            etapa_id = resultado[0]
            cantidad_planificada_original = float(resultado[1])
            orden_etapa = resultado[2]
            cantidad_disponible_real = float(resultado[3])
            cantidad_buenas_producidas = float(resultado[4])
            total_merma_acumulada = float(resultado[5])
            total_rechazado_acumulado = float(resultado[6])
            total_perdida_acumulada = float(resultado[7])

            # ✅ CALCULAR TOTAL PROCESADO (buenas + TODOS los desperdicios)
            total_ya_procesado = (cantidad_buenas_producidas + 
                                total_merma_acumulada + 
                                total_rechazado_acumulado + 
                                total_perdida_acumulada)

            print(f"🔗 Ciclo {ciclo_id} → Etapa {etapa_id} (Orden {orden_etapa})")
            print(f"📊 Cantidad planificada original: {cantidad_planificada_original}")
            print(f"✅ Cantidad disponible REAL: {cantidad_disponible_real}")
            print(f"📈 Desglose ya procesado:")
            print(f"   - Buenas: {cantidad_buenas_producidas}")
            print(f"   - Merma: {total_merma_acumulada}")
            print(f"   - Rechazado: {total_rechazado_acumulado}")
            print(f"   - Pérdida: {total_perdida_acumulada}")
            print(f"📦 TOTAL YA PROCESADO: {total_ya_procesado}")

            # ✅ 2. CALCULAR TOTAL A REGISTRAR AHORA (buenas + TODOS los desperdicios)
            total_a_registrar_ahora = (float(cantidad_producida) + 
                                    float(cantidad_merma) + 
                                    float(cantidad_rechazada) + 
                                    float(cantidad_perdida))

            print(f"➕ A registrar ahora:")
            print(f"   - Buenas: {cantidad_producida}")
            print(f"   - Merma: {cantidad_merma}")
            print(f"   - Rechazado: {cantidad_rechazada}")
            print(f"   - Pérdida: {cantidad_perdida}")
            print(f"📦 TOTAL A REGISTRAR: {total_a_registrar_ahora}")

            # 🔥 CRÍTICO: VERIFICAR SI ES ETAPA DE PREPARACIÓN ANTES DE VALIDAR
            es_preparacion = self.verificar_tipo_etapa(ciclo_id)
            print(f"🧪 ¿Es etapa de preparación? {es_preparacion}")

            # ✅ 3. VALIDACIÓN CONTRA DISPONIBLE REAL
            # 🔥 IMPORTANTE: Para etapas de preparación, permitir registro aunque total = 0
            if not es_preparacion and total_a_registrar_ahora == 0:
                mensaje_error = (
                    f"❌ NO SE PUEDE REGISTRAR AVANCE VACÍO\n\n"
                    f"Debe registrar al menos una cantidad en algún campo."
                )
                print(f"\n{mensaje_error}")
                return {'success': False, 'message': mensaje_error, 'validacion': True}

            # ✅ Para etapas de preparación con total = 0, es VÁLIDO (preparación perfecta, sin mermas)
            if es_preparacion and total_a_registrar_ahora == 0:
                print(f"\n🧪 Etapa de preparación SIN mermas - Registro válido (preparación perfecta)")

            cantidad_total_propuesta = total_ya_procesado + total_a_registrar_ahora
            cantidad_disponible = cantidad_disponible_real - total_ya_procesado

            print(f"\n🧮 VALIDACIÓN DE CAPACIDAD:")
            print(f"   - Total ya procesado: {total_ya_procesado}")
            print(f"   - Total a registrar: {total_a_registrar_ahora}")
            print(f"   - Total propuesto: {cantidad_total_propuesta}")
            print(f"   - Disponible REAL: {cantidad_disponible_real}")
            print(f"   - Aún disponible: {cantidad_disponible}")

            if cantidad_total_propuesta > cantidad_disponible_real:
                exceso = cantidad_total_propuesta - cantidad_disponible_real
                
                mensaje_error = (
                    f"❌ EXCESO DE MATERIA PRIMA PROCESADA\n\n"
                    f"No se puede procesar más de lo disponible.\n\n"
                    f"📊 PLANIFICADO ORIGINAL: {int(cantidad_planificada_original):,} unidades\n"
                    f"✅ DISPONIBLE REAL: {int(cantidad_disponible_real):,} unidades\n"
                    f"   (Basado en output de etapa {orden_etapa - 1 if orden_etapa > 1 else 'inicial'})\n\n"
                    f"📈 YA PROCESADO (TOTAL):\n"
                    f"   • Buenas: {int(cantidad_buenas_producidas):,}\n"
                    f"   • Merma: {int(total_merma_acumulada):,}\n"
                    f"   • Rechazado: {int(total_rechazado_acumulado):,}\n"
                    f"   • Pérdida: {int(total_perdida_acumulada):,}\n"
                    f"   • SUBTOTAL: {int(total_ya_procesado):,}\n\n"
                    f"➕ INTENTANDO REGISTRAR:\n"
                    f"   • Buenas: {int(cantidad_producida):,}\n"
                    f"   • Merma: {int(cantidad_merma):,}\n"
                    f"   • Rechazado: {int(cantidad_rechazada):,}\n"
                    f"   • Pérdida: {int(cantidad_perdida):,}\n"
                    f"   • SUBTOTAL: {int(total_a_registrar_ahora):,}\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"📊 TOTAL PROPUESTO: {int(cantidad_total_propuesta):,} unidades\n"
                    f"🔴 EXCESO: {int(exceso):,} unidades\n"
                    f"✅ DISPONIBLE: {int(cantidad_disponible):,} unidades"
                )
                
                print(f"\n{mensaje_error}")
                print(f"===== FIN DEBUG CON VALIDACIÓN FALLIDA =====\n")
                
                return {
                    'success': False,
                    'message': mensaje_error,
                    'validacion': True,
                    'detalle': {
                        'planificado_original': cantidad_planificada_original,
                        'disponible_real': cantidad_disponible_real,
                        'ya_procesado': total_ya_procesado,
                        'intentando_registrar': total_a_registrar_ahora,
                        'disponible': cantidad_disponible,
                        'exceso': exceso
                    }
                }

            print(f"✅ Validación OK: {cantidad_total_propuesta} <= {cantidad_disponible_real}")
            
            # ✅ 4. PROCESAR MERMAS POR INSUMO (solo en etapas de preparación)
            if es_preparacion and mermas_insumos:
                print(f"\n📦 PROCESANDO MERMAS POR INSUMO...")
                print(f"   Cantidad de mermas recibidas: {len(mermas_insumos)}")
                
                for i, merma in enumerate(mermas_insumos, 1):
                    print(f"\n   🧪 Procesando merma {i}/{len(mermas_insumos)}:")
                    print(f"      - consumo_id: {merma.get('consumo_id')}")
                    print(f"      - insumo_code: {merma.get('insumo_code')}")
                    print(f"      - cantidad_merma: {merma.get('cantidad_merma')}")
                    print(f"      - cantidad_planificada: {merma.get('cantidad_planificada')}")
                    
                    consumo_id = merma.get('consumo_id')
                    cantidad_merma_item = float(merma.get('cantidad_merma', 0))
                    cantidad_planificada_merma = float(merma.get('cantidad_planificada', 1))
                    insumo_code = merma.get('insumo_code')
                    
                    if cantidad_merma_item > 0:
                        # ✅ PASO 1: Obtener merma actual de la BD
                        cur.execute("""
                            SELECT cantidad_merma, cantidad_planificada 
                            FROM prod_consumos_detalle_mp 
                            WHERE id = %s
                        """, (consumo_id,))
                        
                        resultado_insumo = cur.fetchone()
                        merma_anterior = float(resultado_insumo[0]) if resultado_insumo and resultado_insumo[0] else 0
                        cantidad_planificada_bd = float(resultado_insumo[1]) if resultado_insumo else cantidad_planificada_merma
                        
                        # ✅ PASO 2: Calcular nueva merma total
                        nueva_merma_total = merma_anterior + cantidad_merma_item
                        
                        # ✅ PASO 3: Porcentaje basado en MERMA TOTAL ACUMULADA
                        porcentaje_merma_total = (nueva_merma_total / cantidad_planificada_bd) * 100 if cantidad_planificada_bd > 0 else 0
                        
                        print(f"      - merma_anterior: {merma_anterior}")
                        print(f"      - cantidad_merma_nueva: {cantidad_merma_item}")
                        print(f"      - nueva_merma_total: {nueva_merma_total}")
                        print(f"      - cantidad_planificada: {cantidad_planificada_bd}")
                        print(f"      - porcentaje_merma_total: {porcentaje_merma_total:.2f}%")
                        
                     
                        cur.execute("""
                                UPDATE prod_consumos_detalle_mp
                                SET 
                                    cantidad_merma = cantidad_merma + %s,
                                    porcentaje_merma = %s,                    -- ← Porcentaje TOTAL corregido
                                    fecha_merma_registro = NOW()
                                WHERE id = %s
                            """, (
                        cantidad_merma_item,
                        round(porcentaje_merma_total, 9),   
                        consumo_id
                        ))
                            
                        filas_afectadas = cur.rowcount
                        print(f"      - ✅ UPDATE exitoso. Filas afectadas: {filas_afectadas}")
                            
                        if filas_afectadas > 0:
                            print(f"      - ✅ Merma {insumo_code}: +{cantidad_merma_item} (Total: {nueva_merma_total}, {porcentaje_merma_total:.1f}%)")
                        else:
                            print(f"      - ⚠️ ADVERTENCIA: No se afectaron filas. ¿consumo_id {consumo_id} existe?")
                            
                print(f"\n✅ Procesamiento de mermas completado")
        
            else:
                print(f"🏭 No es etapa de preparación - saltando procesamiento de mermas por insumo")
            
            # ✅ 5. INSERT en prod_registros_etapa
            print(f"\n📝 Insertando registro en prod_registros_etapa...")
            cur.execute("""
                INSERT INTO prod_registros_etapa (
                    etapa_id, fecha_registro, hora_inicio, hora_fin,
                    cantidad_producida, cantidad_merma, cantidad_perdida,
                    cantidad_rechazada, observaciones, usuario_registro_id
                ) VALUES (
                    %s, CURRENT_DATE, CURRENT_TIME, CURRENT_TIME,
                    %s, %s, %s, %s, %s, %s
                )
            """, (
                etapa_id, cantidad_producida, cantidad_merma, 
                cantidad_perdida, cantidad_rechazada, observaciones, usuario_id
            ))
            print(f"✅ INSERT en prod_registros_etapa exitoso")
            
            # ✅ 6. Actualizar totales en etapa
            print(f"\n📈 Actualizando totales en prod_orden_produccion_etapas...")
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET 
                    total_producido = COALESCE(total_producido, 0) + %s,
                    total_merma = COALESCE(total_merma, 0) + %s,
                    total_perdida = COALESCE(total_perdida, 0) + %s,
                    total_rechazado = COALESCE(total_rechazado, 0) + %s
                WHERE id = %s
            """, (cantidad_producida, cantidad_merma, cantidad_perdida, cantidad_rechazada, etapa_id))
            
            filas_etapa = cur.rowcount
            print(f"✅ UPDATE prod_orden_produccion_etapas: {filas_etapa} fila(s)")
            
            # ✅ 7. Actualizar ciclo físico
            print(f"\n🔄 Actualizando prod_lotes_ciclos_fisicos...")
            cur.execute("""
                UPDATE prod_lotes_ciclos_fisicos
                SET cantidad_real_producida = COALESCE(cantidad_real_producida, 0) + %s
                WHERE id = %s
            """, (cantidad_producida, ciclo_id))
            
            filas_ciclo = cur.rowcount
            print(f"✅ UPDATE prod_lotes_ciclos_fisicos: {filas_ciclo} fila(s)")
            
            # ✅ 8. PREPARAR MENSAJE ANTES DEL COMMIT
            mensaje_resultado = 'Avance registrado correctamente'
            mermas_procesadas = 0

            if es_preparacion and mermas_insumos:
                mermas_con_cantidad = [m for m in mermas_insumos if float(m.get('cantidad_merma', 0)) > 0]
                mermas_procesadas = len(mermas_con_cantidad)
                if mermas_procesadas > 0:
                    mensaje_resultado += f' con {mermas_procesadas} mermas de insumos registradas'
            
           # ✅ 8.5. RECALCULAR ESTADO DE LA ETAPA
            print(f"\n🔄 Recalculando estado de la etapa...")
            resultado_estado = self._actualizar_estado_etapa(etapa_id,cur, con)
            if resultado_estado['success']:
                print(f"✅ Estado recalculado: {resultado_estado['nuevo_estado_desc']}")
            
            # ✅ 9. COMMIT - Todo exitoso
            con.commit()
            print(f"\n💾 COMMIT EXITOSO")
            print(f"🎉 RESULTADO FINAL: {mensaje_resultado}")
            print(f"===== FIN DEBUG REGISTRAR AVANCE =====\n")

            # ✅ 10. RETURN FINAL
            return {
                'success': True, 
                'message': mensaje_resultado,
                'ciclo_id': ciclo_id,
                'etapa_id': etapa_id,
                'cantidad_producida': cantidad_producida,
                'mermas_procesadas': mermas_procesadas,
                'validacion': {
                    'planificado': cantidad_planificada_original,
                    'disponible_real': cantidad_disponible_real,
                    'ya_procesado': total_ya_procesado,
                    'nuevo_total': cantidad_total_propuesta,
                    'disponible': cantidad_disponible
                },
                'debug_info': {
                    'es_preparacion': es_preparacion,
                    'mermas_recibidas': len(mermas_insumos) if mermas_insumos else 0,
                    'mermas_con_cantidad': mermas_procesadas,
                    'filas_etapa_actualizadas': filas_etapa,
                    'filas_ciclo_actualizadas': filas_ciclo
                }
            }
        
        except Exception as e:
            con.rollback()
            print(f"\n❌ ERROR CRÍTICO en registrar_avance_etapa: {str(e)}")
            print(f"   - Tipo de error: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            print(f"===== FIN DEBUG CON ERROR =====\n")
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    
    # ================================
    #   REGISTRAR PARADA
    # ================================
    def registrar_parada_etapa(self, ciclo_id, tipo_parada, causa_id,
                            descripcion, hora_inicio, hora_fin,
                            observaciones, usuario_id):
        """
        Registra una parada en la producción con causa y tiempos
        ✅ CORREGIDO: Acepta ciclo_id y construye timestamps completos
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # ✅ 1. Obtener etapa_id desde ciclo
            cur.execute("""
                SELECT etapa_id FROM prod_lotes_ciclos_fisicos WHERE id = %s
            """, (ciclo_id,))
            
            resultado = cur.fetchone()
            if not resultado:
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}
            
            etapa_id = resultado[0]
            print(f"🔍 Ciclo {ciclo_id} → Etapa {etapa_id} (Registrando parada)")

            # ✅ 2. Construir timestamps completos
            from datetime import datetime
            fecha_actual = datetime.now().date()
            
            # Formato: "YYYY-MM-DD HH:MM:SS"
            timestamp_inicio = f"{fecha_actual} {hora_inicio}:00"
            timestamp_fin = f"{fecha_actual} {hora_fin}:00" if hora_fin else None
            
            print(f"🕐 Timestamps construidos:")
            print(f"   - Inicio: {timestamp_inicio}")
            print(f"   - Fin: {timestamp_fin or 'No especificado'}")

            # ✅ 3. Insertar parada
            cur.execute("""
                INSERT INTO prod_paradas (
                    etapa_id, 
                    tipo_parada, 
                    causa_id, 
                    descripcion,
                    hora_inicio, 
                    hora_fin, 
                    duracion_min, 
                    observaciones
                ) VALUES (
                    %s, %s, %s, %s,
                    %s::TIMESTAMP,
                    %s::TIMESTAMP,
                    CASE 
                        WHEN %s IS NOT NULL AND %s IS NOT NULL 
                        THEN EXTRACT(epoch FROM (%s::TIMESTAMP - %s::TIMESTAMP)) / 60
                        ELSE NULL
                    END,
                    %s
                )
            """, (
                etapa_id, 
                tipo_parada, 
                causa_id, 
                descripcion,
                timestamp_inicio,
                timestamp_fin,
                timestamp_inicio, timestamp_fin, timestamp_fin, timestamp_inicio,  # Para cálculo duración
                observaciones
            ))

            con.commit()
            
            # Obtener duración calculada
            duracion = None
            if timestamp_fin:
                from datetime import datetime
                dt_inicio = datetime.strptime(timestamp_inicio, "%Y-%m-%d %H:%M:%S")
                dt_fin = datetime.strptime(timestamp_fin, "%Y-%m-%d %H:%M:%S")
                duracion = round((dt_fin - dt_inicio).total_seconds() / 60, 2)
            
            print(f"✅ Parada registrada exitosamente")
            print(f"   - Ciclo: {ciclo_id}, Etapa: {etapa_id}")
            print(f"   - Tipo: {tipo_parada}")
            print(f"   - Duración: {duracion} minutos" if duracion else "   - Duración: En curso")
            
            return {
                'success': True, 
                'message': 'Parada registrada correctamente',
                'ciclo_id': ciclo_id,
                'etapa_id': etapa_id,
                'duracion_min': duracion
            }

        except Exception as e:
            con.rollback()
            print(f"❌ Error registrar_parada_etapa: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ================================
    #   FINALIZAR ETAPA
    # ================================
    def finalizar_etapa_produccion(self, ciclo_id, usuario_id, observaciones_fin=""):
        """
        Finaliza una etapa de producción y verifica si debe completar la orden
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        ProgramaProd = ProgramaProduccionDao()
        programa_completado = False
        try:
            print(f"🏁 DEBUG: Finalizando ciclo_id={ciclo_id} por usuario={usuario_id}")
            
            # ✅ 1. Obtener información del ciclo Y la orden
            cur.execute("""
                SELECT 
                    c.etapa_id,
                    c.cantidad_planificada,
                    c.cantidad_real_producida,
                    c.orden_produccion_id,
                    eb.nombre as etapa_nombre
                FROM prod_lotes_ciclos_fisicos c
                INNER JOIN prod_orden_produccion_etapas e ON c.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                WHERE c.id = %s
            """, (ciclo_id,))
            
            resultado = cur.fetchone()
            if not resultado:
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}
            
            etapa_id = resultado[0]
            cantidad_planificada = float(resultado[1]) if resultado[1] else 0
            cantidad_actual = float(resultado[2]) if resultado[2] else 0
            orden_produccion_id = resultado[3]
            etapa_nombre = resultado[4]
            
            print(f"🔍 Ciclo {ciclo_id} → Etapa {etapa_id} → Orden {orden_produccion_id}")
            
            # ✅ 2. Detectar si es etapa de preparación
            es_preparacion = any(palabra in etapa_nombre.lower() for palabra in 
                                ["preparación", "preparacion", "materia prima", "mezclado", "agitación", "agitacion"])

            # ✅ 3. Obtener fecha y hora actual
            ahora = datetime.now()
            fecha_fin_timestamp = ahora
            fecha_fin_solo = ahora.date()
            hora_fin = ahora.strftime("%H:%M:%S")

            # ✅ 4. Actualizar la etapa (sin recalcular estado aún)
            cur.execute('''
                UPDATE prod_orden_produccion_etapas
                SET 
                    fecha_fin = %s,
                    fecha_fin_solo = %s,
                    hora_fin = %s,
                    observaciones = CONCAT(COALESCE(observaciones, ''), '\nFin: ', %s),
                    usuario_modificador_id = %s
                WHERE id = %s
            ''', (fecha_fin_timestamp, fecha_fin_solo, hora_fin, observaciones_fin, usuario_id, etapa_id))

            # ✅ 4.5 ACTUALIZAR HORAS TRABAJADAS DE OPERARIOS
            print(f"⏱️ Actualizando horas trabajadas para operarios de etapa {etapa_id}...")

            cur.execute("""
                UPDATE prod_etapa_operarios
                SET horas_trabajadas = ROUND(
                    EXTRACT(EPOCH FROM (
                        (SELECT fecha_fin FROM prod_orden_produccion_etapas WHERE id = %s) -
                        (SELECT fecha_inicio FROM prod_orden_produccion_etapas WHERE id = %s)
                    )) / 3600.0, 
                    2
                )
                WHERE etapa_id = %s
                AND activo = TRUE
            """, (etapa_id, etapa_id, etapa_id))

            filas_operarios = cur.rowcount
            print(f"✅ Horas trabajadas actualizadas: {filas_operarios} operario(s)")

            # 🔥 5. PRIMERO: Actualizar el ciclo físico (ANTES de recalcular estado)
            print(f"🔄 Actualizando estado del ciclo físico {ciclo_id}...")
            
            if es_preparacion and cantidad_actual == 0:
                print(f"🧪 Es etapa de preparación - actualizando cantidad_real_producida")
                cur.execute("""
                    UPDATE prod_lotes_ciclos_fisicos
                    SET 
                        estado = 'completado',
                        estado_id = 17,
                        fecha_fin = %s,
                        cantidad_real_producida = cantidad_planificada
                    WHERE id = %s
                """, (ahora, ciclo_id))
            else:
                print(f"🏭 Es etapa de producción normal")
                cur.execute("""
                    UPDATE prod_lotes_ciclos_fisicos
                    SET 
                        estado = 'completado',
                        estado_id = 17,
                        fecha_fin = %s
                    WHERE id = %s
                """, (ahora, ciclo_id))

            filas_ciclo = cur.rowcount
            print(f"✅ Ciclo físico actualizado: {filas_ciclo} fila(s)")
            
            if filas_ciclo == 0:
                print(f"❌ CRÍTICO: No se pudo actualizar el ciclo {ciclo_id}")
                return {'success': False, 'message': f'El ciclo {ciclo_id} no se pudo actualizar'}

            # 🔥 6. SEGUNDO: Recalcular estado de la etapa (DESPUÉS del UPDATE del ciclo)
            print(f"🔄 Recalculando estado de la etapa {etapa_id}...")
            resultado_estado = self._actualizar_estado_etapa(etapa_id, cur, con)
            if resultado_estado['success']:
                print(f"✅ Estado etapa recalculado: {resultado_estado['nuevo_estado_desc']}")

            # ✅ 7. VERIFICAR SI TODOS LOS CICLOS ESTÁN COMPLETADOS
            cur.execute("""
                    SELECT 
                        COUNT(*) as total_ciclos,
                        COUNT(CASE WHEN estado_id = 17 THEN 1 END) as ciclos_completados
                    FROM prod_lotes_ciclos_fisicos
                    WHERE orden_produccion_id = %s
                """, (orden_produccion_id,))
            
            conteo = cur.fetchone()
            total_ciclos = conteo[0]
            ciclos_completados = conteo[1]
            
            print(f"📊 Progreso de Orden {orden_produccion_id}: {ciclos_completados}/{total_ciclos} ciclos completados")

            # ✅ 8. SI TODOS LOS CICLOS ESTÁN COMPLETADOS → COMPLETAR ORDEN
            orden_completada = False
            if total_ciclos > 0 and ciclos_completados == total_ciclos:
                print(f"🎉 TODOS LOS CICLOS COMPLETADOS - Finalizando Orden {orden_produccion_id}")
                
                cur.execute("""
                    UPDATE orden_produccion_cabecera
                    SET 
                        estado_id = 17,
                        fecha_fin = %s,
                        fecha_fin_solo = %s,
                        hora_fin = %s,
                        usuario_modificador_id = %s,
                        observaciones = CONCAT(
                            COALESCE(observaciones, ''), 
                            '\n✅ Orden completada automáticamente el ', 
                            TO_CHAR(%s, 'DD/MM/YYYY HH24:MI:SS'),
                            ' - Todos los ciclos finalizados'
                        )
                    WHERE id = %s
                """, (fecha_fin_timestamp, fecha_fin_solo, hora_fin, usuario_id, ahora, orden_produccion_id))
                
                filas_orden = cur.rowcount
                print(f"✅ Orden de producción actualizada - filas afectadas: {filas_orden}")
                
                if filas_orden > 0:
                    orden_completada = True
      
                    # 1. Actualizar el detalle del programa a FINALIZADO
                    cur.execute("""
                        UPDATE programa_produccion_detalle
                        SET estado_op = 'FINALIZADO', fecha_modificacion = NOW()
                        WHERE id_programa = (
                            SELECT programa_produccion_id FROM orden_produccion_cabecera WHERE id = %s
                        )
                        AND codigo_item = (
                            SELECT producto_id FROM orden_produccion_cabecera WHERE id = %s
                        )
                    """, (orden_produccion_id, orden_produccion_id))

                    filas_programa_detalle = cur.rowcount
                    print(f"🔄 Detalle actualizado a FINALIZADO: {filas_programa_detalle} fila(s)")
                 
                    # 2. Obtener el ID del programa
                    cur.execute("SELECT programa_produccion_id FROM orden_produccion_cabecera WHERE id = %s", (orden_produccion_id,))
                    resultado_prog = cur.fetchone()

                    if resultado_prog and resultado_prog[0]:
                        programa_id = resultado_prog[0]

                        # 3. Verificar si todos los detalles del programa están FINALIZADOS
                        cur.execute("""
                            SELECT COUNT(*) FROM programa_produccion_detalle
                            WHERE id_programa = %s AND estado_op != 'FINALIZADO'
                        """, (programa_id,))
                        pendientes = cur.fetchone()[0]
                    
                        if pendientes == 0:
                            # 4. Actualizar cabecera del programa a COMPLETADO (id_estado = 17)
                            cur.execute("""
                                UPDATE programa_produccion
                                SET id_estado = 17, fecha_modificacion = NOW()
                                WHERE id_programa = %s AND id_estado != 17
                            """, (programa_id,))
                            programa_completado = True
                            print(f"✅ Programa {programa_id} marcado como COMPLETADO (id_estado=17)")
                        else:
                            print(f"ℹ️ Programa {programa_id} tiene {pendientes} detalle(s) no finalizados.")
                    else:
                        print("⚠️ La orden no tiene asociado un programa de producción.")

            # ✅ 9. COMMIT

            con.commit()
            print(f"💾 COMMIT ejecutado exitosamente")
            print(f"✅ Ciclo {ciclo_id} finalizado correctamente")

            # Construir mensaje de retorno
            mensaje = ''
            if orden_completada:
                mensaje = 'Orden de producción completada'
                if programa_completado:
                    mensaje += ' y el programa de producción se marcó como COMPLETADO'
            else:
                mensaje = 'Etapa finalizada correctamente'

            return {
                'success': True,
                'message': mensaje,
                'ciclo_id': ciclo_id,
                'etapa_id': etapa_id,
                'orden_produccion_id': orden_produccion_id,
                'orden_completada': orden_completada,
                'programa_completado': programa_completado,   # ← Nuevo campo
                'progreso_orden': f'{ciclos_completados}/{total_ciclos}'
            }
        except Exception as e:
            con.rollback()
            print(f"❌ Error finalizar_etapa_produccion: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()
    # ================================
    #   OBTENER PARADAS
    # ================================
    def obtener_paradas_etapa(self, etapa_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:

            cur.execute("""
                SELECT *
                FROM prod_paradas
                WHERE etapa_id = %s
                ORDER BY id DESC
            """, (etapa_id,))

            columnas = [col[0] for col in cur.description]
            return [dict(zip(columnas, fila)) for fila in cur.fetchall()]

        except Exception as e:
            print(f"❌ Error obtener_paradas_etapa: {str(e)}")
            return []
        finally:
            cur.close()
            con.close()

    # ================================
    #   RESUMEN DE ORDEN
    # ================================
    def obtener_resumen_orden(self, orden_id):
        """
        Obtiene el resumen de una orden de producción
        ✅ CORREGIDO: Mostrar solo unidades finales de última etapa
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # ✅ 1. OBTENER CANTIDAD PLANIFICADA DE LA ORDEN
            cur.execute("""
                SELECT cantidad_planificada
                FROM orden_produccion_cabecera
                WHERE id = %s
            """, (orden_id,))
            
            resultado_orden = cur.fetchone()
            cantidad_planificada = float(resultado_orden[0]) if resultado_orden else 0
            
            print(f"📊 Resumen Orden {orden_id}:")
            print(f"   - Cantidad planificada: {cantidad_planificada}")
            
            # ✅ 2. OBTENER UNIDADES BUENAS DE LA ÚLTIMA ETAPA COMPLETADA
            cur.execute("""
                SELECT 
                    e.total_producido,
                    eb.orden as etapa_orden,
                    eb.nombre as etapa_nombre
                FROM prod_orden_produccion_etapas e
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                WHERE e.orden_produccion_id = %s
                AND e.activo = TRUE
                AND e.estado_id = 17  -- Solo etapas completadas
                ORDER BY eb.orden DESC
                LIMIT 1
            """, (orden_id,))
            
            resultado_ultima = cur.fetchone()
            
            if resultado_ultima:
                unidades_finales = float(resultado_ultima[0]) if resultado_ultima[0] else 0
                etapa_orden = resultado_ultima[1]
                etapa_nombre = resultado_ultima[2]
                print(f"   - Última etapa completada: {etapa_nombre} (Etapa {etapa_orden})")
                print(f"   - Unidades finales: {unidades_finales}")
            else:
                # Si no hay etapas completadas, usar la primera etapa en proceso
                print(f"   - No hay etapas completadas, buscando etapa en proceso...")
                cur.execute("""
                    SELECT 
                        e.total_producido,
                        eb.orden as etapa_orden,
                        eb.nombre as etapa_nombre
                    FROM prod_orden_produccion_etapas e
                    INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                    WHERE e.orden_produccion_id = %s
                    AND e.activo = TRUE
                    AND e.estado_id = 18  -- Etapas en proceso
                    ORDER BY eb.orden DESC
                    LIMIT 1
                """, (orden_id,))
                
                resultado_proceso = cur.fetchone()
                if resultado_proceso:
                    unidades_finales = float(resultado_proceso[0]) if resultado_proceso[0] else 0
                    etapa_orden = resultado_proceso[1]
                    etapa_nombre = resultado_proceso[2]
                    print(f"   - Última etapa en proceso: {etapa_nombre} (Etapa {etapa_orden})")
                    print(f"   - Unidades producidas: {unidades_finales}")
                else:
                    unidades_finales = 0
                    print(f"   - No hay producción aún")
            
            # ✅ 3. SUMAR DESPERDICIOS DE TODAS LAS ETAPAS
            cur.execute("""
                SELECT 
                    SUM(COALESCE(total_merma, 0)) as merma_total,
                    SUM(COALESCE(total_rechazado, 0)) as rechazado_total,
                    SUM(COALESCE(total_perdida, 0)) as perdida_total
                FROM prod_orden_produccion_etapas
                WHERE orden_produccion_id = %s
                AND activo = TRUE
            """, (orden_id,))
            
            resultado_desperdicios = cur.fetchone()
            merma_total = float(resultado_desperdicios[0]) if resultado_desperdicios[0] else 0
            rechazado_total = float(resultado_desperdicios[1]) if resultado_desperdicios[1] else 0
            perdida_total = float(resultado_desperdicios[2]) if resultado_desperdicios[2] else 0
            
            print(f"   - Merma total: {merma_total}")
            print(f"   - Rechazado total: {rechazado_total}")
            print(f"   - Pérdida total: {perdida_total}")
            
            # ✅ 4. CALCULAR TOTAL PROCESADO Y EFICIENCIA
            total_desperdicios = merma_total + rechazado_total + perdida_total
            total_procesado = unidades_finales + total_desperdicios
            
            # ✅ EFICIENCIA: (Unidades finales / Planificado) * 100
            eficiencia = (unidades_finales / cantidad_planificada * 100) if cantidad_planificada > 0 else 0
            
            print(f"   - Total desperdicios: {total_desperdicios}")
            print(f"   - Total procesado: {total_procesado}")
            print(f"   - Eficiencia: {eficiencia:.1f}%")
            
            return {
                'planificado': cantidad_planificada,
                'producido': unidades_finales,  # ✅ Solo unidades finales
                'merma': merma_total,
                'rechazado': rechazado_total,
                'perdida': perdida_total,
                'total_procesado': total_procesado,
                'eficiencia': eficiencia
            }

        except Exception as e:
            print(f"❌ Error obtener_resumen_orden: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'planificado': 0,
                'producido': 0,
                'merma': 0,
                'rechazado': 0,
                'perdida': 0,
                'total_procesado': 0,
                'eficiencia': 0
            }
        finally:
            cur.close()
            con.close()

    # ================================
    #   OBTENER ETAPAS (CORRECTO)
    # ================================
   
    def obtener_etapas_orden(self, orden_id):
        """
        Obtiene los ciclos físicos de una orden con cálculos correctos
        ✅ CORREGIDO: Sin desperdicios por ciclo para evitar confusión
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    lc.id as ciclo_id,
                    lc.etapa_id,
                    eb.orden as orden,
                    eb.nombre as nombre,
                    lc.ciclo_numero,
                    lc.cantidad_planificada,
                    
                    -- 🔥 CORREGIDO: MAPEO CICLO A CICLO (1→1, 2→2, etc.)
                    CASE 
                        WHEN eb.orden = 1 THEN lc.cantidad_planificada
                        ELSE COALESCE((
                            SELECT lc_anterior.cantidad_real_producida
                            FROM prod_lotes_ciclos_fisicos lc_anterior
                            INNER JOIN prod_orden_produccion_etapas e_anterior ON lc_anterior.etapa_id = e_anterior.id
                            INNER JOIN prod_etapas_base eb_anterior ON eb_anterior.id = e_anterior.etapa_base_id
                            WHERE e_anterior.orden_produccion_id = e.orden_produccion_id
                            AND eb_anterior.orden = eb.orden - 1
                            AND lc_anterior.ciclo_numero = lc.ciclo_numero  -- ✅ MAPEO 1:1
                            AND e_anterior.activo = TRUE
                            LIMIT 1
                        ), lc.cantidad_planificada)
                    END as cantidad_disponible_real,
                    
                    COALESCE(lc.cantidad_real_producida, 0) as cantidad_real_producida,
                    lc.capacidad_fisica,
                    lc.tiempo_estimado_min,
                    lc.estado_id,
                    CASE 
                        WHEN lc.estado_id = 5 THEN 'pendiente'
                        WHEN lc.estado_id = 18 THEN 'en_proceso'
                        WHEN lc.estado_id = 17 THEN 'completado'
                        ELSE 'pausado'
                    END as ciclo_estado,
                    CONCAT(eb.nombre, ' - Ciclo ', lc.ciclo_numero) as titulo_ciclo,
                    m.nombre as maquina_nombre,
                    
                    -- 🔥 CORREGIDO: NO MOSTRAR DESPERDICIOS POR CICLO (evita confusión)
                    -- Solo mostrar cuando sean específicos del ciclo o a nivel de etapa completa
                    0 as total_merma,      -- ✅ Siempre 0 para evitar confusión
                    0 as total_rechazado,  -- ✅ Siempre 0 para evitar confusión  
                    0 as total_perdida     -- ✅ Siempre 0 para evitar confusión
                    
                FROM prod_lotes_ciclos_fisicos lc
                INNER JOIN prod_orden_produccion_etapas e ON lc.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE e.orden_produccion_id = %s
                AND e.activo = TRUE
                ORDER BY eb.orden, lc.ciclo_numero
            """, (orden_id,))

            columnas = [col[0] for col in cur.description]
            filas = cur.fetchall()
            
            return [dict(zip(columnas, fila)) for fila in filas]

        except Exception as e:
            print(f"❌ Error obtener_etapas_orden: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            cur.close()
            con.close()
            
    def obtener_ciclos_orden(self, orden_id):
        """
        Obtiene los ciclos físicos de una orden con información completa
        ✅ CORREGIDO: Usar estado real de etapa, no estado del ciclo
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # ✅ CONSULTA ACTUALIZADA: Obtener ciclos físicos con información de etapas
            cur.execute("""
                SELECT 
                    c.id as ciclo_id,
                    c.lote_id,
                    c.etapa_id,
                    c.orden_produccion_id,
                    c.ciclo_numero,
                    c.capacidad_fisica,
                    c.cantidad_planificada,
                    c.cantidad_real_producida,
                    c.estado as ciclo_estado,
                    c.fecha_inicio,
                    c.fecha_fin,
                    c.tiempo_estimado_min,
                    c.observaciones as ciclo_observaciones,
                    e.estado_id as etapa_estado_id,
                    e.total_producido as etapa_total_producido,
                    e.total_merma as etapa_total_merma,
                    e.total_perdida as etapa_total_perdida,
                    e.total_rechazado as etapa_total_rechazado,
                    e.observaciones as etapa_observaciones,
                    e.fecha_inicio as etapa_fecha_inicio,  
                    e.hora_inicio as etapa_hora_inicio,    
                    eb.nombre as etapa_nombre,
                    eb.descripcion as etapa_descripcion,
                    eb.codigo as etapa_codigo,
                    eb.orden as etapa_orden,
                    m.nombre as maquina_nombre,
                    m.codigo as maquina_codigo,
                    m.tipo as maquina_tipo
                FROM prod_lotes_ciclos_fisicos c
                INNER JOIN prod_orden_produccion_etapas e ON c.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE c.orden_produccion_id = %s
                ORDER BY eb.orden ASC, c.ciclo_numero ASC
            """, (orden_id,))
            
            rows = cur.fetchall()
            
            if not rows:
                print(f"⚠️ No se encontraron ciclos físicos para la orden {orden_id}")
                return []
            
            # ✅ MAPEAR RESULTADOS A DICCIONARIO
            ciclos = []
            for row in rows:
                # ✅ DETERMINAR ESTADO REAL BASADO EN FECHA/HORA DE INICIO
                etapa_fecha_inicio = row[19]  # e.fecha_inicio
                etapa_hora_inicio = row[20]   # e.hora_inicio
                estado_id_real = row[13]      # e.estado_id de la base de datos
                
                # ✅ SI NO HAY FECHA DE INICIO, FORZAR A PENDIENTE (1)
                if not etapa_fecha_inicio and not etapa_hora_inicio:
                    estado_final = 5  # Pendiente
                    print(f"🔍 Ciclo {row[0]}: Sin fecha inicio → PENDIENTE")
                else:
                    estado_final = estado_id_real
                    print(f"🔍 Ciclo {row[0]}: Con fecha inicio → ESTADO {estado_id_real}")
                
                ciclo = {
                    # Datos del ciclo físico
                    'ciclo_id': row[0],
                    'lote_id': row[1], 
                    'etapa_id': row[2],
                    'orden_produccion_id': row[3],
                    'ciclo_numero': row[4],
                    'capacidad_fisica': float(row[5]) if row[5] else 0,
                    'cantidad_planificada': float(row[6]) if row[6] else 0,
                    'cantidad_real_producida': float(row[7]) if row[7] else 0,
                    'ciclo_estado': row[8] or 'pendiente',
                    'fecha_inicio': row[9],
                    'fecha_fin': row[10],
                    'tiempo_estimado_min': int(row[11]) if row[11] else 0,
                    'ciclo_observaciones': row[12] or '',
                    
                    # ✅ USAR ESTADO REAL BASADO EN INICIO DE ETAPA
                    'estado_id': estado_final,  # ← CORREGIDO: Usar lógica real
                    'total_producido': float(row[14]) if row[14] else 0,
                    'total_merma': float(row[15]) if row[15] else 0,
                    'total_perdida': float(row[16]) if row[16] else 0,
                    'total_rechazado': float(row[17]) if row[17] else 0,
                    'observaciones': row[18] or '',
                    
                    # ✅ CAMPOS DE DEBUG - CONVERTIDOS A STRING
                    'etapa_fecha_inicio': str(etapa_fecha_inicio) if etapa_fecha_inicio else None,
                    'etapa_hora_inicio': str(etapa_hora_inicio) if etapa_hora_inicio else None,
                    'estado_bd_original': estado_id_real,
                    
                    # Datos de etapa base
                    'nombre': row[21] or 'Etapa sin nombre',  # ← AJUSTAR ÍNDICES
                    'descripcion': row[22] or '',
                    'codigo': row[23] or '',
                    'orden': int(row[24]) if row[24] else 0,
                    
                    # Datos de máquina
                    'maquina_nombre': row[25] or 'PROCESO MANUAL',  # ← AJUSTAR ÍNDICES
                    'maquina_codigo': row[26] or '',
                    'maquina_tipo': row[27] or 'Manual',
                    
                    # ✅ CAMPOS ADICIONALES PARA LA INTERFAZ
                    'es_manual': row[25] is None,  # Si no hay máquina, es manual
                    'progreso_porcentaje': self._calcular_progreso_ciclo(row[6], row[7]),
                    'titulo_ciclo': f"{row[21]} - Ciclo {row[4]}",
                    'subtitulo_ciclo': f"{row[6]:.0f} de {row[5]:,.0f} unidades"
                }
                
                ciclos.append(ciclo)
                        
            return ciclos
            
        except Exception as e:
            print(f"❌ Error al obtener ciclos de orden: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conexion:
                con.close()

    def _mapear_estado_ciclo_a_etapa(self, estado_ciclo):
            """
            Mapea estados de ciclos físicos a estados de etapa para compatibilidad con frontend
            """
            mapeo = {
                'pendiente': 1,     # Pendiente
                'en_proceso': 2,    # En Proceso  
                'completado': 3,    # Completado
                'pausado': 4        # Pausado
            }
            estado_mapeado = mapeo.get(estado_ciclo, 1)
            print(f"🔍 DEBUG mapeo: estado_bd='{estado_ciclo}' → frontend={estado_mapeado}")
            return mapeo.get(estado_ciclo, 1)

    def _calcular_progreso_ciclo(self, cantidad_planificada, cantidad_real):
            """
            Calcula el porcentaje de progreso de un ciclo específico
            """
            if not cantidad_planificada or cantidad_planificada <= 0:
                return 0
            
            cantidad_real = cantidad_real or 0
            progreso = min((cantidad_real / cantidad_planificada) * 100, 100)
            return round(progreso, 1)
    
# ================================
#   MÉTODOS DE PREPARACIÓN MP PARA AGREGAR A ProdOperacionesDAO
# ================================


    def obtener_lista_preparacion_mp(self, orden_id):
        """
        Obtiene insumos desde prod_consumos_detalle_mp
        y los adapta al formato esperado por el frontend.
        """
        try:
            con = Conexion().getConexion()
            cur = con.cursor()

            sql = """
                SELECT 
                    a.id,
                    a.items_codigo,
                    a.cantidad_planificada,
                    a.cantidad_consumida,
                    a.unidad_medida,
                    a.movimiento_realizado,
                    i.descripcion as item_descripcion
                FROM prod_consumos_detalle_mp a
                join items i on i.codigo_item = a.items_codigo 
                WHERE orden_produccion_id = %s
                ORDER BY items_codigo;
            """

            cur.execute(sql, (orden_id,))
            filas = cur.fetchall()

            cols = [col[0] for col in cur.description]
            lista = []

            for f in filas:
                item = dict(zip(cols, f))

                # 🔥 Conversión DECIMAL → float
                item["cantidad_planificada"] = float(item["cantidad_planificada"])
                item["cantidad_consumida"]   = float(item["cantidad_consumida"])

                # 🔥 CAMPOS QUE ESPERA EL FRONTEND
                item["insumo_nombre"] = f"({item['items_codigo']}) {item['item_descripcion']}"  # puedes cambiar por descripción real
                item["cantidad"] = item["cantidad_planificada"]
                item["preparado"] = (item["movimiento_realizado"] == True)

                lista.append(item)

            return lista

        except Exception as e:
            print("❌ ERROR obtener_lista_preparacion_mp:", e)
            return []



    def marcar_item_preparado(self, consumo_id, usuario_id, observaciones_adicionales=""):
        """
        Marca un item específico como preparado
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Crear observaciones con formato estándar
            from datetime import datetime
            fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M")
            observaciones_new = f"PREPARADO el {fecha_actual} por usuario {usuario_id}. {observaciones_adicionales}".strip()
            
            cur.execute("""
                UPDATE prod_consumos_detalle_mp
                SET observaciones = %s
                WHERE id = %s
            """, (observaciones_new, consumo_id))
            
            filas_afectadas = cur.rowcount
            con.commit()
            
            return {
                'success': True,
                'message': f'Item marcado como preparado',
                'filas_afectadas': filas_afectadas
            }
            
        except Exception as e:
            con.rollback()
            print(f"❌ Error en marcar_item_preparado: {str(e)}")
            return {
                'success': False,
                'message': f'Error al marcar item preparado: {str(e)}'
            }
        finally:
            cur.close()
            con.close()

    def desmarcar_item_preparado(self, consumo_id, usuario_id):
        """
        Desmarca un item como no preparado
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Restaurar observaciones originales
            cur.execute("""
                UPDATE prod_consumos_detalle_mp
                SET observaciones = 'Consumo automático al crear orden'
                WHERE id = %s
            """, (consumo_id,))
            
            con.commit()
            return {
                'success': True,
                'message': f'Item marcado como pendiente'
            }
            
        except Exception as e:
            con.rollback()
            print(f"❌ Error en desmarcar_item_preparado: {str(e)}")
            return {
                'success': False,
                'message': f'Error al desmarcar item: {str(e)}'
            }
        finally:
            cur.close()
            con.close()

    def obtener_estado_preparacion_orden(self, orden_id):
        """
        Obtiene el estado general de preparación de una orden
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    COUNT(*) as total_items,
                    COUNT(CASE WHEN observaciones LIKE '%PREPARADO%' THEN 1 END) as items_preparados
                FROM prod_consumos_detalle_mp
                WHERE orden_produccion_id = %s
                AND activo = true
            """, (orden_id,))
            
            row = cur.fetchone()
            total_items = row[0]
            items_preparados = row[1] or 0
            
            progreso_porcentaje = round((items_preparados / total_items) * 100, 1) if total_items > 0 else 0
            esta_completo = items_preparados == total_items and total_items > 0
            
            return {
                'success': True,
                'total_items': total_items,
                'items_preparados': items_preparados,
                'items_pendientes': total_items - items_preparados,
                'progreso_porcentaje': progreso_porcentaje,
                'esta_completo': esta_completo
            }
            
        except Exception as e:
            print(f"❌ Error en obtener_estado_preparacion_orden: {str(e)}")
            return {
                'success': False,
                'message': f'Error al obtener estado: {str(e)}'
            }
        finally:
            cur.close()
            con.close()

    def obtener_ordenes_para_preparacion(self):
        """
        Obtiene órdenes que necesitan preparación de MP
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT DISTINCT
                    opc.id,
                    opc.nro_orden,
                    opc.producto_id,
                    i.descripcion as producto_descripcion,
                    opc.cantidad_planificada,
                    COUNT(c.id) as total_items,
                    COUNT(CASE WHEN c.observaciones LIKE '%PREPARADO%' THEN 1 END) as items_preparados
                FROM orden_produccion_cabecera opc
                LEFT JOIN items i ON opc.producto_id = i.codigo_item
                LEFT JOIN prod_consumos_detalle_mp c ON c.orden_produccion_id = opc.id AND c.activo = true
                WHERE opc.estado_id = 5  -- Solo órdenes pendientes
                AND opc.activo = true
                GROUP BY opc.id, opc.nro_orden, opc.producto_id, i.descripcion, opc.cantidad_planificada
                HAVING COUNT(c.id) > 0  -- Solo órdenes que tienen consumos
                ORDER BY opc.fecha_creacion DESC
            """)
            
            rows = cur.fetchall()
            ordenes = []
            
            for row in rows:
                total_items = row[5]
                items_preparados = row[6] or 0
                progreso_porcentaje = round((items_preparados / total_items) * 100, 1) if total_items > 0 else 0
                
                ordenes.append({
                    'id': row[0],
                    'nro_orden': row[1],
                    'producto_id': row[2],
                    'producto_descripcion': row[3],
                    'cantidad_planificada': row[4],
                    'total_items': total_items,
                    'items_preparados': items_preparados,
                    'progreso_porcentaje': progreso_porcentaje,
                    'estado_preparacion': 'Completo' if progreso_porcentaje == 100 else 'Pendiente'
                })
            
            return {
                'success': True,
                'ordenes': ordenes
            }
            
        except Exception as e:
            print(f"❌ Error en obtener_ordenes_para_preparacion: {str(e)}")
            return {
                'success': False,
                'message': f'Error al obtener órdenes: {str(e)}'
            }
        finally:
            cur.close()
            con.close()

    def verificar_tipo_etapa(self, ciclo_id):
        """
        Verifica si una etapa es de preparación (sin producción)
        ✅ CORREGIDO: Acepta ciclo_id y obtiene la etapa desde ciclos físicos
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # ✅ CONSULTA CORREGIDA: Partir desde ciclos físicos
            cur.execute("""
                SELECT eb.nombre
                FROM prod_lotes_ciclos_fisicos c
                INNER JOIN prod_orden_produccion_etapas e ON c.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                WHERE c.id = %s
            """, (ciclo_id,))
            
            resultado = cur.fetchone()
            if resultado:
                nombre_etapa = resultado[0].lower()
                es_preparacion = (
                    "preparación" in nombre_etapa or
                    "preparacion" in nombre_etapa or
                    "materia prima" in nombre_etapa or
                    "mezclado" in nombre_etapa or
                    "agitación" in nombre_etapa or
                    "agitacion" in nombre_etapa
                )
                print(f"🔍 DEBUG verificar_tipo_etapa: ciclo_id={ciclo_id}, nombre='{resultado[0]}', es_preparacion={es_preparacion}")
                return es_preparacion
            
            print(f"⚠️ WARNING: No se encontró etapa para ciclo_id={ciclo_id}")
            return False
            
        except Exception as e:
            print(f"❌ Error verificar_tipo_etapa: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            cur.close()
            con.close()

    def _actualizar_estado_etapa(self, etapa_id, cur, con):
        """
        Recalcula el estado de una etapa basado en TODOS sus ciclos
        ✅ CORREGIDO: Considera tanto ciclos completados como en proceso
        """
        try:
            cur.execute("""
                SELECT 
                    COUNT(*) as total_ciclos,
                    COUNT(CASE WHEN estado_id = 17 THEN 1 END) as ciclos_completados,
                    COUNT(CASE WHEN estado_id = 18 THEN 1 END) as ciclos_en_proceso
                FROM prod_lotes_ciclos_fisicos 
                WHERE etapa_id = %s
            """, (etapa_id,))

            conteo = cur.fetchone()
            total_ciclos = conteo[0]
            ciclos_completados = conteo[1]
            ciclos_en_proceso = conteo[2]

            # ✅ LÓGICA CORREGIDA: Considerar tanto completados como en proceso
            if total_ciclos == ciclos_completados and total_ciclos > 0:
                # TODOS los ciclos están completados
                nuevo_estado_id = 17  # Completado
                nuevo_estado_desc = "Completado"
            elif ciclos_completados > 0 or ciclos_en_proceso > 0:
                # ALGUNOS ciclos están completados O en proceso
                nuevo_estado_id = 18  # En Proceso
                nuevo_estado_desc = "En Proceso"
            else:
                # TODOS los ciclos están pendientes
                nuevo_estado_id = 5   # Pendiente
                nuevo_estado_desc = "Pendiente"

            print(f"🔄 Recalculando estado etapa {etapa_id}:")
            print(f"   - Total ciclos: {total_ciclos}")
            print(f"   - Completados: {ciclos_completados}")
            print(f"   - En proceso: {ciclos_en_proceso}")  # ← NUEVO
            print(f"   - Nuevo estado: {nuevo_estado_desc} (ID: {nuevo_estado_id})")

            cur.execute("""
                UPDATE prod_orden_produccion_etapas 
                SET estado_id = %s 
                WHERE id = %s
            """, (nuevo_estado_id, etapa_id))

            # ✅ NO HACER COMMIT AQUÍ - se hace en el método principal
            
            return {
                'success': True, 
                'estado_id': nuevo_estado_id,
                'nuevo_estado_desc': nuevo_estado_desc
            }

        except Exception as e:
            print(f"❌ Error _actualizar_estado_etapa: {str(e)}")
            return {'success': False, 'message': str(e)}
        
    def get_operaciones_por_periodo(self, fecha_desde, fecha_hasta):
        """
        Obtiene las operaciones por máquina en un período
        """
        try:
            query = """
                SELECT 
                    cf.id_maquina,
                    m.descripcion as descripcion_maquina,
                    cf.fecha_inicio,
                    cf.fecha_fin,
                    cf.tiempo_estimado_min / 60 as tiempo_planificado,
                    TIMESTAMPDIFF(MINUTE, cf.fecha_inicio, cf.fecha_fin) / 60 as tiempo_real
                FROM prod_ciclos_fisicos cf
                LEFT JOIN maquina m ON m.id_maquina = cf.id_maquina
                WHERE cf.estado = 'completado'
            """
            
            params = []
            
            if fecha_desde:
                query += " AND DATE(cf.fecha_inicio) >= %s"
                params.append(fecha_desde)
            
            if fecha_hasta:
                query += " AND DATE(cf.fecha_fin) <= %s"
                params.append(fecha_hasta)
            
            query += " ORDER BY cf.fecha_inicio DESC"
            
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            
            operaciones = []
            for row in rows:
                operaciones.append({
                    'id_maquina': row[0],
                    'descripcion_maquina': row[1] if row[1] else 'PROCESO MANUAL',
                    'fecha_inicio': str(row[2]) if row[2] else '',
                    'fecha_fin': str(row[3]) if row[3] else '',
                    'tiempo_planificado': float(row[4]) if row[4] else 0,
                    'tiempo_real': float(row[5]) if row[5] else 0
                })
            
            return operaciones
            
        except Exception as e:
            print(f"Error en get_operaciones_por_periodo: {str(e)}")
            import traceback
            traceback.print_exc()
            return []