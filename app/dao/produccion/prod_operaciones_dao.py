from app.conexion.Conexion import Conexion
from datetime import datetime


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
                    fecha_inicio = NOW()
                WHERE id = %s
            """, (ciclo_id,))
            
            filas_ciclo = cur.rowcount
            print(f"🔍 DEBUG: Ciclo físico - filas afectadas: {filas_ciclo}")

            # ✅ 2. CORRECCIÓN: Actualizar etapa con TIMESTAMP completo
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET 
                    estado_id = 18,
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
            print(f"🕐 DEBUG: fecha_inicio guardada: {fecha_timestamp}")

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
            print(f"   - mermas_insumos: {mermas_insumos}")
            print(f"   - tipo de mermas_insumos: {type(mermas_insumos)}")
            if mermas_insumos:
                print(f"   - cantidad de mermas: {len(mermas_insumos)}")
            
            # ✅ 1. Obtener etapa_id desde ciclo
            cur.execute("""
                SELECT etapa_id FROM prod_lotes_ciclos_fisicos WHERE id = %s
            """, (ciclo_id,))
            
            resultado = cur.fetchone()
            if not resultado:
                print(f"❌ ERROR: No se encontró ciclo con ID {ciclo_id}")
                return {'success': False, 'message': f'No se encontró ciclo con ID {ciclo_id}'}
            
            etapa_id = resultado[0]
            print(f"🔗 Ciclo {ciclo_id} → Etapa {etapa_id}")

            # ✅ VERIFICAR SI ES ETAPA DE PREPARACIÓN
            es_preparacion = self.verificar_tipo_etapa(ciclo_id)
            print(f"🧪 ¿Es etapa de preparación? {es_preparacion}")
            
            # ✅ 2. PROCESAR MERMAS POR INSUMO (solo en etapas 1-2)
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
                    cantidad_planificada = float(merma.get('cantidad_planificada', 1))
                    insumo_code = merma.get('insumo_code')
                    
                    print(f"      - valores convertidos:")
                    print(f"        * consumo_id: {consumo_id} (tipo: {type(consumo_id)})")
                    print(f"        * cantidad_merma_item: {cantidad_merma_item} (tipo: {type(cantidad_merma_item)})")
                    print(f"        * cantidad_planificada: {cantidad_planificada} (tipo: {type(cantidad_planificada)})")
                    
                    if cantidad_merma_item > 0:
                        # Calcular porcentaje
                        porcentaje_merma = (cantidad_merma_item / cantidad_planificada) * 100 if cantidad_planificada > 0 else 0
                        print(f"      - porcentaje_merma calculado: {porcentaje_merma:.2f}%")
                        
                        try:
                            print(f"      - Ejecutando UPDATE en prod_consumos_detalle_mp...")
                            print(f"        Actualizando consumo_id {consumo_id} con merma {cantidad_merma_item}")
                            
                            # ✅ SQL CORREGIDO - SIMPLE Y SEGURO (3 parámetros = 3 placeholders)
                            cur.execute("""
                                UPDATE prod_consumos_detalle_mp
                                SET 
                                    cantidad_merma = %s,
                                    porcentaje_merma = %s,
                                    fecha_merma_registro = NOW()
                                WHERE id = %s
                            """, (
                                cantidad_merma_item,
                                round(porcentaje_merma, 2),
                                consumo_id
                            ))
                            
                            filas_afectadas = cur.rowcount
                            print(f"      - ✅ UPDATE exitoso. Filas afectadas: {filas_afectadas}")
                            
                            if filas_afectadas == 0:
                                print(f"      - ⚠️ ADVERTENCIA: No se afectaron filas. ¿consumo_id {consumo_id} existe?")
                            else:
                                print(f"      - ✅ Merma {insumo_code}: {cantidad_merma_item} ({porcentaje_merma:.1f}%)")
                                
                                # ✅ OPCIONAL: Actualizar observaciones en consulta separada
                                mensaje_merma = f"Merma: {cantidad_merma_item} ({porcentaje_merma:.1f}%)"
                                try:
                                    cur.execute("""
                                        UPDATE prod_consumos_detalle_mp
                                        SET observaciones = CONCAT(COALESCE(observaciones, ''), ' | ', %s)
                                        WHERE id = %s
                                    """, (mensaje_merma, consumo_id))
                                    print(f"      - ✅ Observaciones actualizadas: {mensaje_merma}")
                                except Exception as e_obs:
                                    print(f"      - ⚠️ Error en observaciones (no crítico): {str(e_obs)}")
                            
                        except Exception as e_merma:
                            print(f"      - ❌ ERROR al actualizar merma: {str(e_merma)}")
                            import traceback
                            traceback.print_exc()
                            raise e_merma
                            
                    else:
                        print(f"      - ⏭️ Saltando insumo {insumo_code} (merma = 0)")
                        
                print(f"\n✅ Procesamiento de mermas completado")
                
            elif es_preparacion and not mermas_insumos:
                print(f"🧪 Es etapa de preparación pero NO hay mermas_insumos para procesar")
                
            else:
                print(f"🏭 No es etapa de preparación - saltando procesamiento de mermas por insumo")

            # ✅ 3. RESTO DEL CÓDIGO ORIGINAL (INSERT en prod_registros_etapa, etc.)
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
            
            # ✅ 4. Actualizar totales en etapa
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
            
            # ✅ 5. Actualizar ciclo físico
            print(f"\n🔄 Actualizando prod_lotes_ciclos_fisicos...")
            cur.execute("""
                UPDATE prod_lotes_ciclos_fisicos
                SET cantidad_real_producida = COALESCE(cantidad_real_producida, 0) + %s
                WHERE id = %s
            """, (cantidad_producida, ciclo_id))
            
            filas_ciclo = cur.rowcount
            print(f"✅ UPDATE prod_lotes_ciclos_fisicos: {filas_ciclo} fila(s)")

            # ✅ 6. COMMIT - Todo exitoso
            con.commit()
            print(f"\n💾 COMMIT EXITOSO")
            
            # ✅ 7. Mensaje final con conteo de mermas procesadas
            mensaje_resultado = 'Avance registrado correctamente'
            mermas_procesadas = 0
            
            if es_preparacion and mermas_insumos:
                mermas_con_cantidad = [m for m in mermas_insumos if float(m.get('cantidad_merma', 0)) > 0]
                mermas_procesadas = len(mermas_con_cantidad)
                if mermas_procesadas > 0:
                    mensaje_resultado += f' con {mermas_procesadas} mermas de insumos registradas'
            
            print(f"🎉 RESULTADO FINAL: {mensaje_resultado}")
            print(f"===== FIN DEBUG REGISTRAR AVANCE =====\n")
            
            return {
                'success': True, 
                'message': mensaje_resultado,
                'ciclo_id': ciclo_id,
                'etapa_id': etapa_id,
                'cantidad_producida': cantidad_producida,
                'mermas_procesadas': mermas_procesadas,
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

            # ✅ 4. Actualizar la etapa
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET 
                    estado_id = 17,
                    fecha_fin = %s,
                    fecha_fin_solo = %s,
                    hora_fin = %s,
                    observaciones = CONCAT(COALESCE(observaciones, ''), '\nFin: ', %s),
                    usuario_modificador_id = %s
                WHERE id = %s
            """, (fecha_fin_timestamp, fecha_fin_solo, hora_fin, observaciones_fin, usuario_id, etapa_id))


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


            # ✅ 5. Actualizar el ciclo físico
            if es_preparacion and cantidad_actual == 0:
                cur.execute("""
                    UPDATE prod_lotes_ciclos_fisicos
                    SET 
                        estado = 'completado',
                        fecha_fin = %s,
                        cantidad_real_producida = cantidad_planificada
                    WHERE id = %s
                """, (ahora, ciclo_id))
            else:
                cur.execute("""
                    UPDATE prod_lotes_ciclos_fisicos
                    SET 
                        estado = 'completado',
                        fecha_fin = %s
                    WHERE id = %s
                """, (ahora, ciclo_id))

            # ✅ 6. VERIFICAR SI TODOS LOS CICLOS ESTÁN COMPLETADOS
            cur.execute("""
                SELECT 
                    COUNT(*) as total_ciclos,
                    COUNT(CASE WHEN estado = 'completado' THEN 1 END) as ciclos_completados
                FROM prod_lotes_ciclos_fisicos
                WHERE orden_produccion_id = %s
            """, (orden_produccion_id,))
            
            conteo = cur.fetchone()
            total_ciclos = conteo[0]
            ciclos_completados = conteo[1]
            
            print(f"📊 Progreso de Orden {orden_produccion_id}: {ciclos_completados}/{total_ciclos} ciclos completados")

            # ✅ 7. SI TODOS LOS CICLOS ESTÁN COMPLETADOS → COMPLETAR ORDEN
            orden_completada = False
            if total_ciclos > 0 and ciclos_completados == total_ciclos:
                print(f"🎉 TODOS LOS CICLOS COMPLETADOS - Finalizando Orden {orden_produccion_id}")
                
                cur.execute("""
                    UPDATE orden_produccion_cabecera
                    SET 
                        estado_id = 17,  -- Completado
                        fecha_fin = %s,
                        usuario_modificador_id = %s,
                        observaciones = CONCAT(
                            COALESCE(observaciones, ''), 
                            '\n✅ Orden completada automáticamente el ', 
                            TO_CHAR(%s, 'DD/MM/YYYY HH24:MI:SS'),
                            ' - Todos los ciclos finalizados'
                        )
                    WHERE id = %s
                """, (ahora, usuario_id, ahora, orden_produccion_id))
                
                filas_orden = cur.rowcount
                print(f"✅ Orden de producción actualizada - filas afectadas: {filas_orden}")
                
                if filas_orden > 0:
                    orden_completada = True
                
                # ✅ OPCIONAL: También actualizar todas las etapas a completado hay probar
                #cur.execute("""
                #    UPDATE prod_orden_produccion_etapas
                #    SET estado_id = 3
                #    WHERE orden_produccion_id = %s
                #    AND estado_id != 3
                #""", (orden_produccion_id,))
                
                print(f"✅ Todas las etapas marcadas como completadas")

            con.commit()
            print(f"✅ DEBUG: Ciclo {ciclo_id} finalizado exitosamente")
            
            mensaje = 'Orden de producción completada' if orden_completada else 'Etapa finalizada correctamente'
            
            return {
                'success': True, 
                'message': mensaje,
                'ciclo_id': ciclo_id,
                'etapa_id': etapa_id,
                'orden_produccion_id': orden_produccion_id,
                'orden_completada': orden_completada,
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
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:

            cur.execute("""
                SELECT 
                    SUM(total_producido) AS producido,
                    SUM(total_merma) AS merma,
                    SUM(total_rechazado) AS rechazado,
                    SUM(total_perdida) AS perdida
                FROM prod_orden_produccion_etapas
                WHERE orden_produccion_id = %s
            """, (orden_id,))

            columnas = [col[0] for col in cur.description]
            fila = cur.fetchone()

            return dict(zip(columnas, fila))

        except Exception as e:
            print(f"❌ Error obtener_resumen_orden: {str(e)}")
            return None
        finally:
            cur.close()
            con.close()

    # ================================
    #   OBTENER ETAPAS (CORRECTO)
    # ================================
    def obtener_etapas_orden(self, orden_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:

            cur.execute("""
                SELECT 
                    e.id,
                    e.estado_id,
                    e.total_producido,
                    e.total_merma,
                    e.total_rechazado,
                    e.total_perdida,
                    b.nombre AS nombre,
                    b.descripcion,
                    b.orden AS numero_etapa,
                    m.nombre AS maquina_nombre
                FROM prod_orden_produccion_etapas e
                INNER JOIN prod_etapas_base b ON b.id = e.etapa_base_id
                LEFT JOIN prod_maquinas m ON m.id = e.maquina_id
                WHERE e.orden_produccion_id = %s
                AND e.activo = TRUE
                ORDER BY b.orden ASC
            """, (orden_id,))

            columnas = [col[0] for col in cur.description]
            filas = cur.fetchall()
            return [dict(zip(columnas, fila)) for fila in filas]

        except Exception as e:
            print(f"❌ Error obtener_etapas_orden: {str(e)}")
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
                    
                    -- Información de la etapa
                    e.estado_id as etapa_estado_id,
                    e.total_producido as etapa_total_producido,
                    e.total_merma as etapa_total_merma,
                    e.total_perdida as etapa_total_perdida,
                    e.total_rechazado as etapa_total_rechazado,
                    e.observaciones as etapa_observaciones,
                    e.fecha_inicio as etapa_fecha_inicio,  -- ✅ AGREGAR FECHA DE INICIO REAL
                    e.hora_inicio as etapa_hora_inicio,    -- ✅ AGREGAR HORA DE INICIO REAL
                    
                    -- Información de etapa base
                    eb.nombre as etapa_nombre,
                    eb.descripcion as etapa_descripcion,
                    eb.codigo as etapa_codigo,
                    eb.orden as etapa_orden,
                    
                    -- Información de máquina (puede ser NULL para procesos manuales)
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
            
            print(f"✅ Se encontraron {len(ciclos)} ciclos físicos para la orden {orden_id}")
            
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