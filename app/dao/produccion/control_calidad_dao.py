from app.conexion.Conexion import Conexion
from datetime import datetime


class ControlCalidadDao:

    # ============================================================
    # CONSTANTES
    # ============================================================
    DEP_CUARENTENA       = 6
    DEP_PT               = 8
    DEP_DESCARTE         = 7
    ESTADO_COMPLETADO_OP = 17
    ESTADO_CC_PENDIENTE  = 5
    ESTADO_CC_REVISION   = 20
    ESTADO_CC_APROBADO   = 3
    ETAPA_FINAL_ORDEN    = 6

    # ============================================================
    # 1. OBTENER OPs FINALIZADAS SIN CC
    # ============================================================
    def obtener_ops_finalizadas(self):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT
                    op.id,
                    op.nro_orden,
                    op.producto_id,
                    i.descripcion           AS producto_nombre,
                    op.cantidad_planificada,
                    op.fecha_inicio_solo,
                    op.fecha_fin_solo,
                    e.descripcion           AS estado,
                    COALESCE((
                        SELECT SUM(plcf.cantidad_real_producida)
                        FROM prod_orden_produccion_etapas ope2
                        JOIN prod_etapas_base eb2   ON ope2.etapa_base_id = eb2.id
                        JOIN prod_lotes pl           ON pl.etapa_id = ope2.id
                        JOIN prod_lotes_ciclos_fisicos plcf ON plcf.lote_id = pl.id
                        WHERE ope2.orden_produccion_id = op.id
                          AND eb2.orden = 6
                    ), 0) AS cantidad_producida
                FROM orden_produccion_cabecera op
                JOIN estados e ON e.id = op.estado_id
                JOIN items   i ON i.codigo_item = op.producto_id
                WHERE op.estado_id = %s
                  AND op.activo = true
                  AND NOT EXISTS (
                      SELECT 1 FROM prod_cc_cabecera cc
                      WHERE cc.orden_produccion_id = op.id
                        AND cc.activo = true
                  )
                ORDER BY op.fecha_creacion DESC
            """, (self.ESTADO_COMPLETADO_OP,))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        except Exception as e:
            raise Exception(f"Error al obtener OPs finalizadas: {str(e)}")
        finally:
            con.close()

    # ============================================================
    # 2. OBTENER CCs PENDIENTES / EN REVISIÓN
    # ============================================================
    def obtener_ccs_pendientes(self):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT
                    cc.id,
                    cc.orden_produccion_id,
                    op.nro_orden,
                    i.descripcion   AS producto_nombre,
                    op.producto_id,
                    e.descripcion   AS estado,
                    cc.estado_id,
                    cc.cantidad_total,
                    cc.cantidad_aprobada,
                    cc.cantidad_rechazada,
                    cc.fecha_creacion
                FROM prod_cc_cabecera cc
                JOIN orden_produccion_cabecera op ON op.id = cc.orden_produccion_id
                JOIN items   i ON i.codigo_item = op.producto_id
                JOIN estados e ON e.id = cc.estado_id
                WHERE cc.estado_id IN (%s, %s)
                  AND cc.activo = true
                ORDER BY cc.fecha_creacion DESC
            """, (self.ESTADO_CC_PENDIENTE, self.ESTADO_CC_REVISION))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        except Exception as e:
            raise Exception(f"Error al obtener CCs pendientes: {str(e)}")
        finally:
            con.close()

    # ============================================================
    # 3. INICIAR CONTROL DE CALIDAD
    # ============================================================
    def iniciar_control_calidad(self, orden_produccion_id, usuario_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, nro_orden, producto_id, estado_id
                FROM orden_produccion_cabecera
                WHERE id = %s AND activo = true
            """, (orden_produccion_id,))
            op = cur.fetchone()
            if not op:
                return {'success': False, 'message': 'Orden de producción no encontrada'}
            if op[3] != self.ESTADO_COMPLETADO_OP:
                return {'success': False, 'message': 'La OP no está en estado Completado'}

            cur.execute("""
                SELECT id FROM prod_cc_cabecera
                WHERE orden_produccion_id = %s AND activo = true
            """, (orden_produccion_id,))
            if cur.fetchone():
                return {'success': False, 'message': 'Esta OP ya tiene un Control de Calidad iniciado'}

            producto_id = op[2]

            cur.execute("""
                SELECT
                    pl.id                                            AS lote_id,
                    pl.nro_lote,
                    COALESCE(SUM(plcf.cantidad_real_producida), 0)  AS cantidad_producida
                FROM prod_orden_produccion_etapas ope
                JOIN prod_etapas_base eb             ON eb.id = ope.etapa_base_id
                JOIN prod_lotes pl                   ON pl.etapa_id = ope.id
                JOIN prod_lotes_ciclos_fisicos plcf   ON plcf.lote_id = pl.id
                WHERE ope.orden_produccion_id = %s
                  AND eb.orden = %s
                GROUP BY pl.id, pl.nro_lote
                HAVING SUM(plcf.cantidad_real_producida) > 0
                ORDER BY pl.id
            """, (orden_produccion_id, self.ETAPA_FINAL_ORDEN))

            lotes = cur.fetchall()
            if not lotes:
                return {'success': False, 'message': 'No se encontraron lotes en la etapa de Empaquetado'}

            cantidad_total = sum(float(l[2]) for l in lotes)

            # prod_cc_cabecera → cantidad_aprobada (con 'a')
            cur.execute("""
                INSERT INTO prod_cc_cabecera (
                    orden_produccion_id, estado_id,
                    deposito_cuarentena_id, deposito_pt_id, deposito_descarte_id,
                    cantidad_total, cantidad_aprobada, cantidad_rechazada,
                    usuario_creador_id
                ) VALUES (%s, %s, %s, %s, %s, %s, 0, 0, %s)
                RETURNING id
            """, (
                orden_produccion_id, self.ESTADO_CC_PENDIENTE,
                self.DEP_CUARENTENA, self.DEP_PT, self.DEP_DESCARTE,
                cantidad_total, usuario_id
            ))
            cc_id = cur.fetchone()[0]

            for lote in lotes:
                lote_id        = lote[0]
                nro_lote       = lote[1]
                cant_producida = float(lote[2])

                cur.execute("""
                    INSERT INTO stock_lote_deposito (
                        items_codigo, lote, deposito_id, cantidad, fecha_compra
                    ) VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                """, (producto_id, nro_lote, self.DEP_CUARENTENA,
                      cant_producida, datetime.now().date()))
                stock_cuarentena_id = cur.fetchone()[0]

                # prod_cc_detalle → cantidad_aprobado (con 'o')
                cur.execute("""
                    INSERT INTO prod_cc_detalle (
                        cc_cabecera_id, lote_id, nro_lote,
                        cantidad_producida, cantidad_aprobado, cantidad_rechazada,
                        stock_cuarentena_id
                    ) VALUES (%s, %s, %s, %s, 0, 0, %s)
                """, (cc_id, lote_id, nro_lote, cant_producida, stock_cuarentena_id))

            con.commit()
            return {
                'success': True,
                'message': 'Control de Calidad iniciado correctamente',
                'cc_id': cc_id,
                'cantidad_total': cantidad_total,
                'lotes': len(lotes)
            }
        except Exception as e:
            con.rollback()
            raise Exception(f"Error al iniciar CC: {str(e)}")
        finally:
            con.close()

    # ============================================================
    # 4. OBTENER DETALLE CC
    # ============================================================
    def obtener_cc_detalle(self, orden_produccion_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # prod_cc_cabecera → cantidad_aprobada (con 'a')
            cur.execute("""
                SELECT
                    cc.id, cc.orden_produccion_id,
                    op.nro_orden,
                    i.descripcion   AS producto_nombre,
                    op.producto_id,
                    op.cantidad_planificada,
                    cc.estado_id,
                    e.descripcion   AS estado,
                    cc.cantidad_total,
                    cc.cantidad_aprobada,
                    cc.cantidad_rechazada,
                    cc.usuario_creador_id,
                    cc.usuario_revisor_id,
                    cc.fecha_creacion,
                    cc.fecha_revision,
                    cc.observaciones
                FROM prod_cc_cabecera cc
                JOIN orden_produccion_cabecera op ON op.id = cc.orden_produccion_id
                JOIN items   i ON i.codigo_item = op.producto_id
                JOIN estados e ON e.id = cc.estado_id
                WHERE cc.orden_produccion_id = %s AND cc.activo = true
            """, (orden_produccion_id,))

            row = cur.fetchone()
            if not row:
                return None

            cols     = [d[0] for d in cur.description]
            cabecera = dict(zip(cols, row))

            # prod_cc_detalle → cantidad_aprobado (con 'o'), motivo_rechazado
            cur.execute("""
                SELECT
                    d.cc_cabecera_id, d.lote_id, d.nro_lote,
                    d.cantidad_producida,
                    d.cantidad_aprobado,
                    d.cantidad_rechazada,
                    d.aprobado,
                    d.motivo_rechazado,
                    d.observaciones,
                    d.fecha_vencimiento,
                    d.stock_cuarentena_id,
                    d.stock_pt_id,
                    d.stock_descarte_id
                FROM prod_cc_detalle d
                WHERE d.cc_cabecera_id = %s
                ORDER BY d.cc_cabecera_id
            """, (cabecera['id'],))

            cols_det = [d[0] for d in cur.description]
            cabecera['detalle'] = [dict(zip(cols_det, r)) for r in cur.fetchall()]

            # Convertir Decimal a float
            for key in ['cantidad_total', 'cantidad_aprobada', 'cantidad_rechazada']:
                if cabecera.get(key) is not None:
                    cabecera[key] = float(cabecera[key])
            for det in cabecera['detalle']:
                for key in ['cantidad_producida', 'cantidad_aprobado', 'cantidad_rechazada']:
                    if det.get(key) is not None:
                        det[key] = float(det[key])

            return cabecera
        except Exception as e:
            raise Exception(f"Error al obtener detalle CC: {str(e)}")
        finally:
            con.close()

    # ============================================================
    # 5. INICIAR REVISIÓN
    # ============================================================
    def iniciar_revision(self, cc_id, usuario_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_cc_cabecera SET
                    estado_id          = %s,
                    usuario_revisor_id = %s
                WHERE id = %s AND estado_id = %s AND activo = true
                RETURNING id
            """, (self.ESTADO_CC_REVISION, usuario_id, cc_id, self.ESTADO_CC_PENDIENTE))

            if not cur.fetchone():
                return {'success': False, 'message': 'No se pudo actualizar el estado'}

            con.commit()
            return {'success': True, 'message': 'CC marcado como En Revisión'}
        except Exception as e:
            con.rollback()
            raise Exception(f"Error al iniciar revisión: {str(e)}")
        finally:
            con.close()

    # ============================================================
    # 6. COMPLETAR CONTROL DE CALIDAD
    # ============================================================
    def completar_control_calidad(self, cc_id, detalle_lotes, usuario_id, observaciones=None):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT cc.id, cc.orden_produccion_id, cc.estado_id, op.producto_id
                FROM prod_cc_cabecera cc
                JOIN orden_produccion_cabecera op ON op.id = cc.orden_produccion_id
                WHERE cc.id = %s AND cc.activo = true
            """, (cc_id,))
            cc = cur.fetchone()
            if not cc:
                return {'success': False, 'message': 'Control de Calidad no encontrado'}
            if cc[2] == self.ESTADO_CC_APROBADO:
                return {'success': False, 'message': 'Este Control de Calidad ya fue completado'}

            producto_id     = cc[3]
            total_aprobado  = 0
            total_rechazado = 0

            for item in detalle_lotes:
                cc_lote_id       = item['cc_lote_id']
                cant_aprobada     = float(item.get('cantidad_aprobado', 0))
                cant_rechazada    = float(item.get('cantidad_rechazada', 0))
                motivo_rechazado  = item.get('motivo_rechazado', '')
                obs_lote          = item.get('observaciones', '')
                fecha_vencimiento = item.get('fecha_vencimiento') or None

                if cant_rechazada > 0 and not motivo_rechazado:
                    return {'success': False, 'message': f'Debe ingresar motivo de rechazo (lote_id: {cc_lote_id})'}

                cur.execute("""
                    SELECT nro_lote, cantidad_producida, stock_cuarentena_id
                    FROM prod_cc_detalle
                    WHERE lote_id = %s AND cc_cabecera_id = %s
                """, (cc_lote_id, cc_id))
                det = cur.fetchone()
                if not det:
                    continue

                nro_lote            = det[0]
                cant_producida      = float(det[1])
                stock_cuarentena_id = det[2]

                if (cant_aprobada + cant_rechazada) > cant_producida:
                    return {'success': False, 'message': f'Suma aprobado+rechazado supera lo producido en lote {nro_lote}'}

                stock_pt_id = stock_descarte_id = None

                if cant_aprobada > 0:
                    cur.execute("""
                        INSERT INTO stock_lote_deposito (
                            items_codigo, lote, deposito_id, cantidad, fecha_compra, fecha_vencimiento
                        ) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                    """, (producto_id, nro_lote, self.DEP_PT,
                          cant_aprobada, datetime.now().date(), fecha_vencimiento))
                    stock_pt_id = cur.fetchone()[0]

                if cant_rechazada > 0:
                    cur.execute("""
                        INSERT INTO stock_lote_deposito (
                            items_codigo, lote, deposito_id, cantidad, fecha_compra, fecha_vencimiento
                        ) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                    """, (producto_id, nro_lote, self.DEP_DESCARTE,
                          cant_rechazada, datetime.now().date(), fecha_vencimiento))
                    stock_descarte_id = cur.fetchone()[0]

                cur.execute("""
                    UPDATE stock_lote_deposito SET cantidad = 0 WHERE id = %s
                """, (stock_cuarentena_id,))

                if cant_rechazada == 0:
                    aprobado_flag = True
                elif cant_aprobada == 0:
                    aprobado_flag = False
                else:
                    aprobado_flag = True  # parcialmente aprobado

                # prod_cc_detalle → cantidad_aprobado (con 'o'), motivo_rechazado
                cur.execute("""
                    UPDATE prod_cc_detalle SET
                        cantidad_aprobado  = %s,
                        cantidad_rechazada = %s,
                        aprobado           = %s,
                        motivo_rechazado   = %s,
                        observaciones      = %s,
                        fecha_vencimiento  = %s,
                        stock_pt_id        = %s,
                        stock_descarte_id  = %s
                    WHERE lote_id = %s and cc_cabecera_id = %s
                """, (cant_aprobada, cant_rechazada, aprobado_flag,
                      motivo_rechazado, obs_lote, fecha_vencimiento,
                      stock_pt_id, stock_descarte_id, cc_lote_id,cc_id,))

                total_aprobado  += cant_aprobada
                total_rechazado += cant_rechazada

            # prod_cc_cabecera → cantidad_aprobada (con 'a')
            cur.execute("""
                UPDATE prod_cc_cabecera SET
                    estado_id          = %s,
                    cantidad_aprobada  = %s,
                    cantidad_rechazada = %s,
                    usuario_revisor_id = %s,
                    fecha_revision     = %s,
                    observaciones      = %s
                WHERE id = %s
            """, (self.ESTADO_CC_APROBADO, total_aprobado, total_rechazado,
                  usuario_id, datetime.now(), observaciones, cc_id))

            con.commit()
            return {
                'success': True,
                'message': 'Control de Calidad completado correctamente',
                'total_aprobado': total_aprobado,
                'total_rechazado': total_rechazado
            }
        except Exception as e:
            con.rollback()
            raise Exception(f"Error al completar CC: {str(e)}")
        finally:
            con.close()

    def get_inspecciones_por_periodo(self, fecha_desde, fecha_hasta):
        """
        Obtiene las inspecciones de control de calidad en un período
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            query = """
                SELECT 
                    op.nro_orden,
                    cc.fecha_revision,
                    i.descripcion as descripcion_producto,
                    d.nro_lote,
                    d.cantidad_producida as cantidad_inspeccionada,
                    d.cantidad_aprobado as cantidad_aprobada,
                    d.cantidad_rechazada,
                    CASE 
                        WHEN d.aprobado = true THEN 'APROBADO'
                        ELSE 'RECHAZADO'
                    END as resultado,
                    COALESCE(d.observaciones, cc.observaciones, '') as observaciones,
                    cc.estado_id,
                    cc.id 
                FROM prod_cc_cabecera cc
                INNER JOIN orden_produccion_cabecera op ON op.id = cc.orden_produccion_id
                INNER JOIN prod_cc_detalle d ON d.cc_cabecera_id = cc.id
                LEFT JOIN items i ON i.codigo_item = op.producto_id
                WHERE cc.activo = true
            """
            
            params = []
            
            if fecha_desde:
                query += " AND DATE(cc.fecha_creacion) >= %s"
                params.append(fecha_desde)
            
            if fecha_hasta:
                query += " AND DATE(cc.fecha_creacion) <= %s"
                params.append(fecha_hasta)
            
            query += " ORDER BY cc.fecha_creacion DESC"
            
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            
            inspecciones = []
            for row in rows:
                inspecciones.append({
                    'nro_orden_produccion': row[0],
                    'fecha_inspeccion': str(row[1]).split()[0] if row[1] else '',
                    'descripcion_producto': row[2],
                    'nro_lote': row[3],
                    'cantidad_inspeccionada': float(row[4]) if row[4] else 0,
                    'cantidad_aprobada': float(row[5]) if row[5] else 0,
                    'cantidad_rechazada': float(row[6]) if row[6] else 0,
                    'resultado': row[7],
                    'observaciones': row[8] if row[8] else '',
                    'id_estado': row[9]
                })
            
            return inspecciones
            
        except Exception as e:
            print(f"Error en get_inspecciones_por_periodo: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            con.close()