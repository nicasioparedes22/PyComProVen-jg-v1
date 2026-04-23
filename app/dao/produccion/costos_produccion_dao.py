from app.conexion.Conexion import Conexion
from app.dao.produccion.orden_produccion_dao import OrdenProduccionDao
from app.rutas.referencial.sistema.complementos.complementos import redondear_guaranies
from decimal import Decimal


def _to_float(val):
    if val is None:
        return 0.0
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


class CostosProduccionDao:
    """
    DAO para Gestión de Costos de Producción.

    Estructura:
        prod_costos_op          → Cabecera: 1 fila por OP (estado global + auditoría)
        prod_costos_op_detalle  → Detalle: N revisiones, activo=TRUE es la vigente

    Estados (prod_costos_op.estado_id):
        5  = Pendiente  → editable
        3  = Aprobado   → confirmado, lista de precios generada
        14 = Anulado    → invalidado

    Flujo:
        Pendiente(5) ──► Aprobado(3) ──► Anulado(14)
              ▲                │               │
              │          reprocesar        nuevo_calculo
              │         det.activo=False   det.activo=False
              └──── nuevo det. rev.N ──── nuevo det. rev.N+1
    """

    ESTADO_PENDIENTE = 5
    ESTADO_APROBADO  = 3
    ESTADO_ANULADO   = 14

    # ---------------------------------------------------------------
    # 1. LISTAR OPs completadas (estado_id=17) con su estado de costos
    # ---------------------------------------------------------------
    def listar_ops_para_costos(self):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            cur.execute("""
                SELECT
                    opc.id                                              AS orden_id,
                    opc.nro_orden,
                    CONCAT('(', i.codigo_item, ') ', i.descripcion)    AS producto_descripcion,
                    i.codigo_item                                       AS producto_id,
                    opc.cantidad_planificada,
                    opc.fecha_fin_solo,
                    COALESCE(cc.cantidad_aprobada, 0)                  AS cantidad_aprobada,
                    -- Cabecera costos
                    pco.id                                              AS costo_id,
                    pco.estado_id                                       AS costo_estado_id,
                    ec.descripcion                                      AS costo_estado,
                    pco.usuario_confirmacion_id,
                    uc.username                                         AS usuario_confirmo,
                    -- Detalle vigente
                    det.nro_revision,
                    det.costo_total,
                    det.costo_unitario,
                    det.fecha_revision                                  AS fecha_confirmacion
                FROM orden_produccion_cabecera opc
                LEFT JOIN items i
                       ON i.codigo_item          = opc.producto_id
                LEFT JOIN prod_cc_cabecera cc
                       ON cc.orden_produccion_id = opc.id AND cc.activo = TRUE
                LEFT JOIN prod_costos_op pco
                       ON pco.orden_produccion_id = opc.id
                LEFT JOIN estados ec
                       ON ec.id = pco.estado_id
                LEFT JOIN usuarios uc
                       ON uc.id_usuario = pco.usuario_confirmacion_id
                LEFT JOIN prod_costos_op_detalle det
                       ON det.prod_costos_op_id = pco.id AND det.activo = TRUE
                WHERE opc.estado_id = 17
                  AND opc.activo    = TRUE
                ORDER BY opc.fecha_creacion DESC
            """)
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        except Exception as e:
            print(f"❌ listar_ops_para_costos: {e}")
            return []
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 2. OBTENER DATOS COMPLETOS DE UNA OP
    #    Calcula MP+MOD, trae cabecera + detalle vigente + historial
    # ---------------------------------------------------------------
    def obtener_datos_costos(self, orden_id):
        try:
            op_dao    = OrdenProduccionDao()
            datos_pdf = op_dao.obtener_orden_completa_para_pdf(orden_id)

            if not datos_pdf.get('success'):
                return {'success': False, 'message': datos_pdf.get('message', 'Error al obtener datos')}

            stats            = datos_pdf['estadisticas']
            costo_mp_calc    = _to_float(stats['total_costo_mp'])
            costo_mo_calc    = _to_float(stats['total_costo_mo'])
            costo_total_calc = _to_float(stats['costo_total_produccion'])

            conexion = Conexion()
            con      = conexion.getConexion()
            cur      = con.cursor()

            # Cantidad aprobada desde CC
            cur.execute("""
                SELECT COALESCE(cantidad_aprobada, 0)
                FROM prod_cc_cabecera
                WHERE orden_produccion_id = %s AND activo = TRUE
                LIMIT 1
            """, (orden_id,))
            row_cc            = cur.fetchone()
            cantidad_aprobada = _to_float(row_cc[0]) if row_cc else 0.0

            # Cabecera de costos
            cur.execute("""
                SELECT
                    pco.*,
                    e.descripcion   AS estado_nombre,
                    uc.username     AS usuario_creador_nombre,
                    uf.username     AS usuario_confirmo_nombre,
                    ua.username     AS usuario_anulo_nombre
                FROM prod_costos_op pco
                LEFT JOIN estados  e  ON e.id          = pco.estado_id
                LEFT JOIN usuarios uc ON uc.id_usuario = pco.usuario_creador_id
                LEFT JOIN usuarios uf ON uf.id_usuario = pco.usuario_confirmacion_id
                LEFT JOIN usuarios ua ON ua.id_usuario = pco.usuario_anulacion_id
                WHERE pco.orden_produccion_id = %s
                LIMIT 1
            """, (orden_id,))
            cols_cab       = [c[0] for c in cur.description]
            row_cab        = cur.fetchone()
            cabecera_costo = dict(zip(cols_cab, row_cab)) if row_cab else None

            # Detalle vigente
            detalle_vigente = None
            historial       = []
            if cabecera_costo:
                cur.execute("""
                    SELECT det.*, ur.username AS usuario_reproceso_nombre
                    FROM prod_costos_op_detalle det
                    LEFT JOIN usuarios ur ON ur.id_usuario = det.usuario_reproceso_id
                    WHERE det.prod_costos_op_id = %s AND det.activo = TRUE
                    LIMIT 1
                """, (cabecera_costo['id'],))
                cols_det        = [c[0] for c in cur.description]
                row_det         = cur.fetchone()
                detalle_vigente = dict(zip(cols_det, row_det)) if row_det else None

                # Historial completo de revisiones
                cur.execute("""
                    SELECT nro_revision, costo_total, costo_unitario,
                           fecha_revision, motivo_reproceso, activo
                    FROM prod_costos_op_detalle
                    WHERE prod_costos_op_id = %s
                    ORDER BY nro_revision DESC
                """, (cabecera_costo['id'],))
                cols_h    = [c[0] for c in cur.description]
                historial = [dict(zip(cols_h, r)) for r in cur.fetchall()]

            # Categorías con precios actuales
            cur.execute("""
                SELECT
                    cc.id, cc.nombre,
                    COALESCE(ilp.margen_pct, 0)   AS margen_pct,
                    COALESCE(ilp.precio_venta, 0) AS precio_venta_actual,
                    ilp.id                         AS lista_precio_id
                FROM cat_cliente cc
                LEFT JOIN items_lista_precios ilp
                       ON ilp.cat_cliente_id = cc.id
                      AND ilp.items_codigo   = (
                              SELECT producto_id FROM orden_produccion_cabecera WHERE id = %s
                          )
                      AND ilp.activo = TRUE
                WHERE cc.activo = TRUE
                ORDER BY cc.id 
            """, (orden_id,))
            categorias = [{
                'cat_cliente_id'     : r[0],
                'nombre'             : r[1],
                'margen_pct'         : _to_float(r[2]),
                'precio_venta_actual': _to_float(r[3]),
                'lista_precio_id'    : r[4],
            } for r in cur.fetchall()]

            cur.close()
            con.close()

            # Componer registro_existente (cabecera + detalle) → compatible con el template
            registro_existente = None
            if cabecera_costo:
                d = detalle_vigente or {}
                registro_existente = {
                    # — Cabecera —
                    'id'                     : cabecera_costo['id'],
                    'estado_id'              : cabecera_costo['estado_id'],
                    'estado_nombre'          : cabecera_costo.get('estado_nombre'),
                    'usuario_confirmacion_id': cabecera_costo.get('usuario_confirmacion_id'),
                    'usuario_confirmo_nombre': cabecera_costo.get('usuario_confirmo_nombre'),
                    'fecha_confirmacion'     : str(cabecera_costo['fecha_confirmacion']) if cabecera_costo.get('fecha_confirmacion') else None,
                    'motivo_anulacion'       : cabecera_costo.get('motivo_anulacion'),
                    'usuario_anulo_nombre'   : cabecera_costo.get('usuario_anulo_nombre'),
                    'fecha_anulacion'        : str(cabecera_costo['fecha_anulacion']) if cabecera_costo.get('fecha_anulacion') else None,
                    # — Detalle vigente —
                    'nro_revision'           : d.get('nro_revision', 1),
                    'costo_mp_calculado'     : _to_float(d.get('costo_mp_calculado',    0)),
                    'costo_mo_calculado'     : _to_float(d.get('costo_mo_calculado',    0)),
                    'costo_mp_ajustado'      : _to_float(d.get('costo_mp_ajustado',     0)),
                    'costo_mo_ajustado'      : _to_float(d.get('costo_mo_ajustado',     0)),
                    'costo_adicional'        : _to_float(d.get('costo_adicional',        0)),
                    'descripcion_adicional'  : d.get('descripcion_adicional', ''),
                    'costo_total'            : _to_float(d.get('costo_total',            0)),
                    'cantidad_aprobada'      : _to_float(d.get('cantidad_aprobada',      0)),
                    'costo_unitario'         : _to_float(d.get('costo_unitario',          0)),
                    'observaciones'          : d.get('observaciones', ''),
                    'motivo_reproceso'       : d.get('motivo_reproceso'),
                    'usuario_reproceso_nombre': d.get('usuario_reproceso_nombre'),
                    'fecha_reproceso'        : str(d['fecha_reproceso']) if d.get('fecha_reproceso') else None,
                }

            return {
                'success'              : True,
                'cabecera'             : datos_pdf['cabecera'],
                'costo_mp_calculado'   : costo_mp_calc,
                'costo_mo_calculado'   : costo_mo_calc,
                'costo_total_calculado': costo_total_calc,
                'cantidad_aprobada'    : cantidad_aprobada,
                'operarios'            : datos_pdf['operarios'],
                'consumos_mp'          : datos_pdf['consumos_mp'],
                'resumen_horas_etapa'  : datos_pdf['resumen_horas_etapa'],
                'registro_existente'   : registro_existente,
                'historial'            : historial,
                'categorias'           : categorias,
            }

        except Exception as e:
            print(f"❌ obtener_datos_costos: {e}")
            import traceback; traceback.print_exc()
            return {'success': False, 'message': str(e)}

    # ---------------------------------------------------------------
    # 3. GUARDAR BORRADOR → crea/actualiza cabecera + detalle vigente
    # ---------------------------------------------------------------
    def guardar_borrador(self, orden_id, datos, usuario_id):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            mp_calc = _to_float(datos.get('costo_mp_calculado', 0))
            mo_calc = _to_float(datos.get('costo_mo_calculado', 0))
            mp_aj   = _to_float(datos.get('costo_mp_ajustado',  0))
            mo_aj   = _to_float(datos.get('costo_mo_ajustado',  0))
            adi     = _to_float(datos.get('costo_adicional',    0))
            cant    = _to_float(datos.get('cantidad_aprobada',  1))

            total_calc = redondear_guaranies(mp_calc + mo_calc)
            total      = redondear_guaranies(mp_aj + mo_aj + adi)
            unitario   = round(total / cant, 6) if cant > 0 else 0

            # ── Obtener o crear cabecera ──────────────────────────────
            cur.execute("""
                SELECT id, estado_id FROM prod_costos_op
                WHERE orden_produccion_id = %s
            """, (orden_id,))
            row_cab = cur.fetchone()

            if row_cab:
                cab_id, estado_actual = row_cab
                if estado_actual != self.ESTADO_PENDIENTE:
                    return {'success': False, 'message': 'No se puede editar: el registro no está en estado Pendiente'}
            else:
                cur.execute("""
                    INSERT INTO prod_costos_op (
                        orden_produccion_id, estado_id,
                        usuario_creador_id, fecha_creacion
                    ) VALUES (%s, %s, %s, NOW())
                    RETURNING id
                """, (orden_id, self.ESTADO_PENDIENTE, usuario_id))
                cab_id = cur.fetchone()[0]

            # ── Actualizar o insertar detalle vigente ─────────────────
            cur.execute("""
                SELECT nro_revision FROM prod_costos_op_detalle
                WHERE prod_costos_op_id = %s AND activo = TRUE
            """, (cab_id,))
            row_det = cur.fetchone()

            campos = (
                mp_calc, mo_calc, total_calc,
                mp_aj, mo_aj, adi,
                datos.get('descripcion_adicional', ''),
                total, cant, unitario,
                datos.get('observaciones', ''),
                usuario_id,
            )

            if row_det:
                cur.execute("""
                    UPDATE prod_costos_op_detalle SET
                        costo_mp_calculado    = %s, costo_mo_calculado    = %s,
                        costo_total_calculado = %s, costo_mp_ajustado     = %s,
                        costo_mo_ajustado     = %s, costo_adicional       = %s,
                        descripcion_adicional = %s, costo_total           = %s,
                        cantidad_aprobada     = %s, costo_unitario        = %s,
                        observaciones         = %s, usuario_revision_id   = %s,
                        fecha_revision        = NOW()
                    WHERE nro_revision = %s and prod_costos_op_id = %s
                """, (*campos, row_det[0],cab_id,))
            else:
                cur.execute("""
                    INSERT INTO prod_costos_op_detalle (
                        prod_costos_op_id, nro_revision,
                        costo_mp_calculado, costo_mo_calculado, costo_total_calculado,
                        costo_mp_ajustado,  costo_mo_ajustado,  costo_adicional,
                        descripcion_adicional, costo_total, cantidad_aprobada,
                        costo_unitario, observaciones,
                        usuario_revision_id, fecha_revision, activo
                    ) VALUES (%s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """, (cab_id, *campos))

            con.commit()
            return {
                'success'       : True,
                'id'            : cab_id,
                'costo_total'   : total,
                'costo_unitario': unitario,
                'message'       : 'Borrador guardado correctamente',
            }
        except Exception as e:
            con.rollback()
            print(f"❌ guardar_borrador: {e}")
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 4. CONFIRMAR → cabecera=Aprobado, UPSERT items_lista_precios
    # ---------------------------------------------------------------
    def confirmar_costos(self, orden_id, margenes_categorias, usuario_id):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            # Validar cabecera en Pendiente
            cur.execute("""
                SELECT id, estado_id FROM prod_costos_op
                WHERE orden_produccion_id = %s
            """, (orden_id,))
            row_cab = cur.fetchone()
            if not row_cab:
                return {'success': False, 'message': 'Primero guardá un borrador'}
            cab_id, estado_actual = row_cab
            if estado_actual != self.ESTADO_PENDIENTE:
                return {'success': False, 'message': 'Solo se puede confirmar desde estado Pendiente'}

            # Detalle vigente
            cur.execute("""
                SELECT nro_revision, costo_unitario
                FROM prod_costos_op_detalle
                WHERE prod_costos_op_id = %s AND activo = TRUE
            """, (cab_id,))
            row_det = cur.fetchone()
            if not row_det:
                return {'success': False, 'message': 'No hay detalle guardado'}
            costo_unitario = _to_float(row_det[1])

            # Producto de la OP
            cur.execute("""
                SELECT producto_id FROM orden_produccion_cabecera WHERE id = %s
            """, (orden_id,))
            prod_row = cur.fetchone()
            if not prod_row:
                return {'success': False, 'message': 'No se encontró el producto'}
            producto_id = prod_row[0]

            # UPSERT lista de precios por categoría
            precio_minorista = 0
            for cat in margenes_categorias:
                cat_id     = int(cat['cat_cliente_id'])
                margen_pct = _to_float(cat['margen_pct'])
                precio     = round(costo_unitario * (1 + margen_pct / 100), 2)

                cur.execute("""
                    INSERT INTO items_lista_precios (
                        items_codigo, cat_cliente_id, costo_unitario_base,
                        margen_pct, precio_venta, prod_costos_op_id,
                        usuario_id, fecha_actualizacion, activo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                    ON CONFLICT (items_codigo, cat_cliente_id)
                    DO UPDATE SET
                        costo_unitario_base = EXCLUDED.costo_unitario_base,
                        margen_pct          = EXCLUDED.margen_pct,
                        precio_venta        = EXCLUDED.precio_venta,
                        prod_costos_op_id   = EXCLUDED.prod_costos_op_id,
                        usuario_id          = EXCLUDED.usuario_id,
                        fecha_actualizacion = NOW()
                """, (producto_id, cat_id, costo_unitario, margen_pct, precio, cab_id, usuario_id))

                if cat_id == 2:
                    precio_minorista = precio

            if precio_minorista == 0 and margenes_categorias:
                precio_minorista = round(
                    costo_unitario * (1 + _to_float(margenes_categorias[0]['margen_pct']) / 100), 2
                )

            # Actualizar items.costo con precio Minorista
            cur.execute("UPDATE items SET costo = %s WHERE codigo_item = %s",
                        (precio_minorista, producto_id))

            # Confirmar cabecera
            cur.execute("""
                UPDATE prod_costos_op SET
                    estado_id               = %s,
                    usuario_confirmacion_id = %s,
                    fecha_confirmacion      = NOW()
                WHERE id = %s
            """, (self.ESTADO_APROBADO, usuario_id, cab_id))

            con.commit()
            return {
                'success'         : True,
                'message'         : f'Costos confirmados. Precio Minorista: ₲ {precio_minorista:,.0f}',
                'precio_minorista': precio_minorista,
                'producto_id'     : producto_id,
            }
        except Exception as e:
            con.rollback()
            print(f"❌ confirmar_costos: {e}")
            import traceback; traceback.print_exc()
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 5. ANULAR → cabecera=Anulado, detalle vigente activo=FALSE
    #    Solo el usuario que confirmó puede anular.
    # ---------------------------------------------------------------
    def anular_costos(self, orden_id, motivo, usuario_id):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            cur.execute("""
                SELECT id, estado_id, usuario_confirmacion_id
                FROM prod_costos_op WHERE orden_produccion_id = %s
            """, (orden_id,))
            row = cur.fetchone()
            if not row:
                return {'success': False, 'message': 'No existe registro de costos para esta OP'}

            cab_id, estado_actual, usuario_confirmo = row
            if estado_actual != self.ESTADO_APROBADO:
                return {'success': False, 'message': 'Solo se puede anular un costo Aprobado'}
            if str(usuario_confirmo) != str(usuario_id):
                return {'success': False, 'message': 'Solo el usuario que confirmó puede anular'}
            if not motivo or not motivo.strip():
                return {'success': False, 'message': 'El motivo de anulación es obligatorio'}

            # Desactivar detalle vigente (queda como historial)
            cur.execute("""
                UPDATE prod_costos_op_detalle SET activo = FALSE
                WHERE prod_costos_op_id = %s AND activo = TRUE
            """, (cab_id,))

            cur.execute("""
                UPDATE prod_costos_op SET
                    estado_id            = %s,
                    motivo_anulacion     = %s,
                    usuario_anulacion_id = %s,
                    fecha_anulacion      = NOW()
                WHERE id = %s
            """, (self.ESTADO_ANULADO, motivo.strip(), usuario_id, cab_id))

            con.commit()
            return {'success': True, 'message': 'Costo anulado. Los precios vigentes no fueron revertidos.'}
        except Exception as e:
            con.rollback()
            print(f"❌ anular_costos: {e}")
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 6. REPROCESAR → det.viejo activo=FALSE, nuevo det. rev.N+1
    #    Cabecera vuelve a Pendiente. Solo quien confirmó puede reprocesar.
    # ---------------------------------------------------------------
    def reprocesar_costos(self, orden_id, motivo, usuario_id):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            cur.execute("""
                SELECT id, estado_id, usuario_confirmacion_id
                FROM prod_costos_op WHERE orden_produccion_id = %s
            """, (orden_id,))
            row = cur.fetchone()
            if not row:
                return {'success': False, 'message': 'No existe registro de costos para esta OP'}

            cab_id, estado_actual, usuario_confirmo = row
            if estado_actual != self.ESTADO_APROBADO:
                return {'success': False, 'message': 'Solo se puede reprocesar un costo Aprobado'}
            if str(usuario_confirmo) != str(usuario_id):
                return {'success': False, 'message': 'Solo el usuario que confirmó puede reprocesar'}
            if not motivo or not motivo.strip():
                return {'success': False, 'message': 'El motivo del reproceso es obligatorio'}

            # Obtener detalle vigente para copiarlo
            cur.execute("""
                SELECT nro_revision,
                       costo_mp_calculado, costo_mo_calculado, costo_total_calculado,
                       costo_mp_ajustado,  costo_mo_ajustado,  costo_adicional,
                       descripcion_adicional, costo_total, cantidad_aprobada,
                       costo_unitario, observaciones
                FROM prod_costos_op_detalle
                WHERE prod_costos_op_id = %s AND activo = TRUE
            """, (cab_id,))
            row_det = cur.fetchone()
            if not row_det:
                return {'success': False, 'message': 'No se encontró el detalle vigente'}

            nro_nueva = row_det[0] + 1

            # Desactivar detalle actual
            cur.execute("""
                UPDATE prod_costos_op_detalle SET activo = FALSE
                WHERE prod_costos_op_id = %s AND activo = TRUE
            """, (cab_id,))

            # Insertar nueva revisión copiando datos
            cur.execute("""
                INSERT INTO prod_costos_op_detalle (
                    prod_costos_op_id, nro_revision,
                    costo_mp_calculado, costo_mo_calculado, costo_total_calculado,
                    costo_mp_ajustado,  costo_mo_ajustado,  costo_adicional,
                    descripcion_adicional, costo_total, cantidad_aprobada,
                    costo_unitario, observaciones,
                    motivo_reproceso, usuario_reproceso_id, fecha_reproceso,
                    usuario_revision_id, fecha_revision, activo
                ) VALUES (
                    %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, NOW(), %s, NOW(), TRUE
                )
            """, (
                cab_id, nro_nueva,
                row_det[1], row_det[2], row_det[3],
                row_det[4], row_det[5], row_det[6],
                row_det[7], row_det[8], row_det[9], row_det[10], row_det[11],
                motivo.strip(), usuario_id, usuario_id,
            ))

            # Cabecera vuelve a Pendiente
            cur.execute("""
                UPDATE prod_costos_op SET
                    estado_id               = %s,
                    usuario_confirmacion_id = NULL,
                    fecha_confirmacion      = NULL
                WHERE id = %s
            """, (self.ESTADO_PENDIENTE, cab_id))

            con.commit()
            return {
                'success'     : True,
                'message'     : f'Enviado a reproceso (revisión #{nro_nueva}). Podés corregir y volver a confirmar.',
                'nro_revision': nro_nueva,
            }
        except Exception as e:
            con.rollback()
            print(f"❌ reprocesar_costos: {e}")
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 7. NUEVO CÁLCULO DESDE ANULADO
    #    Reutiliza la cabecera (resetea a Pendiente).
    #    El detalle anterior queda inactivo como historial.
    #    Inserta nuevo detalle vacío con nro_revision siguiente.
    # ---------------------------------------------------------------
    def nuevo_calculo_desde_anulado(self, orden_id, usuario_id):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            cur.execute("""
                SELECT id, estado_id FROM prod_costos_op
                WHERE orden_produccion_id = %s
            """, (orden_id,))
            row = cur.fetchone()
            if not row:
                return {'success': False, 'message': 'No existe registro de costos para esta OP'}

            cab_id, estado_actual = row
            if estado_actual != self.ESTADO_ANULADO:
                return {'success': False, 'message': 'Solo se puede crear nuevo cálculo desde un costo Anulado'}

            # Siguiente número de revisión
            cur.execute("""
                SELECT COALESCE(MAX(nro_revision), 0) + 1
                FROM prod_costos_op_detalle WHERE prod_costos_op_id = %s
            """, (cab_id,))
            nro_nueva = cur.fetchone()[0]

            # Resetear cabecera a Pendiente
            cur.execute("""
                UPDATE prod_costos_op SET
                    estado_id               = %s,
                    motivo_anulacion        = NULL,
                    usuario_anulacion_id    = NULL,
                    fecha_anulacion         = NULL,
                    usuario_confirmacion_id = NULL,
                    fecha_confirmacion      = NULL,
                    usuario_creador_id      = %s,
                    fecha_creacion          = NOW()
                WHERE id = %s
            """, (self.ESTADO_PENDIENTE, usuario_id, cab_id))

            # Nuevo detalle vacío (el anterior ya está activo=FALSE desde la anulación)
            cur.execute("""
                INSERT INTO prod_costos_op_detalle (
                    prod_costos_op_id, nro_revision,
                    usuario_revision_id, fecha_revision, activo
                ) VALUES (%s, %s, %s, NOW(), TRUE)
            """, (cab_id, nro_nueva, usuario_id))

            con.commit()
            return {
                'success': True,
                'message': f'Nuevo cálculo iniciado (revisión #{nro_nueva}). El registro anterior quedó como historial.',
            }
        except Exception as e:
            con.rollback()
            print(f"❌ nuevo_calculo_desde_anulado: {e}")
            return {'success': False, 'message': str(e)}
        finally:
            cur.close()
            con.close()

    # ---------------------------------------------------------------
    # 8. ESTADÍSTICAS DASHBOARD
    # ---------------------------------------------------------------
    def obtener_estadisticas(self):
        conexion = Conexion()
        con      = conexion.getConexion()
        cur      = con.cursor()
        try:
            cur.execute("""
                SELECT
                    COUNT(*)                                            AS total_ops,
                    COUNT(pco.id)                                       AS con_costo,
                    COUNT(CASE WHEN pco.estado_id = 5  THEN 1 END)     AS borradores,
                    COUNT(CASE WHEN pco.estado_id = 3  THEN 1 END)     AS confirmados,
                    COUNT(CASE WHEN pco.estado_id = 14 THEN 1 END)     AS anulados,
                    COUNT(CASE WHEN pco.id IS NULL      THEN 1 END)    AS sin_costo
                FROM orden_produccion_cabecera opc
                LEFT JOIN prod_costos_op pco ON pco.orden_produccion_id = opc.id
                WHERE opc.estado_id = 17 AND opc.activo = TRUE
            """)
            row = cur.fetchone()
            return {
                'total_ops'  : row[0] or 0,
                'con_costo'  : row[1] or 0,
                'borradores' : row[2] or 0,
                'confirmados': row[3] or 0,
                'anulados'   : row[4] or 0,
                'sin_costo'  : row[5] or 0,
            }
        except Exception as e:
            print(f"❌ estadísticas: {e}")
            return {'total_ops': 0, 'con_costo': 0, 'borradores': 0,
                    'confirmados': 0, 'anulados': 0, 'sin_costo': 0}
        finally:
            cur.close()
            con.close()

    def get_costos_por_periodo(self, fecha_desde, fecha_hasta):
        """
        Obtiene los costos de producción por orden en un período
        """
        try:
            query = """
                SELECT 
                    op.nro_orden_produccion,
                    op.fecha_inicio_solo as fecha_orden,
                    p.descripcion as descripcion_producto,
                    op.cantidad_producida,
                    COALESCE(SUM(ch.cantidad * ch.precio_compra), 0) as costo_materia_prima,
                    COALESCE(cpo.total_costo_mo, 0) as costo_mano_obra,
                    0 as costo_indirecto
                FROM prod_orden_produccion op
                LEFT JOIN producto p ON p.id_producto = op.id_producto
                LEFT JOIN comp_consumo_historico ch ON ch.id_orden_produccion = op.id_orden_produccion
                LEFT JOIN (
                    SELECT 
                        id_orden_produccion,
                        SUM(costo_mo) as total_costo_mo
                    FROM prod_costos_op_detalle
                    GROUP BY id_orden_produccion
                ) cpo ON cpo.id_orden_produccion = op.id_orden_produccion
                WHERE 1=1
            """
            
            params = []
            
            if fecha_desde:
                query += " AND DATE(op.fecha_inicio_solo) >= %s"
                params.append(fecha_desde)
            
            if fecha_hasta:
                query += " AND DATE(op.fecha_inicio_solo) <= %s"
                params.append(fecha_hasta)
            
            query += """ 
                GROUP BY op.id_orden_produccion, op.nro_orden_produccion, 
                         op.fecha_inicio_solo, p.descripcion, op.cantidad_producida,
                         cpo.total_costo_mo
                ORDER BY op.fecha_inicio_solo DESC
            """
            
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            
            costos = []
            for row in rows:
                costos.append({
                    'nro_orden_produccion': row[0],
                    'fecha_orden': str(row[1]) if row[1] else '',
                    'descripcion_producto': row[2],
                    'cantidad_producida': float(row[3]) if row[3] else 0,
                    'costo_materia_prima': float(row[4]) if row[4] else 0,
                    'costo_mano_obra': float(row[5]) if row[5] else 0,
                    'costo_indirecto': float(row[6]) if row[6] else 0
                })
            
            return costos
            
        except Exception as e:
            print(f"Error en get_costos_por_periodo: {str(e)}")
            import traceback
            traceback.print_exc()
            return []