from app.conexion.Conexion import Conexion
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date


class NotaDebitoDao:

    
    
    def guardar_nota_debito(self, datos_nota_debito):
        """
        Guarda la Nota de Débito con su detalle, registra en cuentas_a_pagar (positivo)
        y libro_compras (positivo). NO afecta stock.
        """
        conexion = None
        con = None
        cur = None

        try:
            conexion = Conexion()
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            id_factura_original = datos_nota_debito['id_factura_compra_original']
            nro_nota_debito = datos_nota_debito['nro_nota_debito']
            fecha_emision = datos_nota_debito['fecha_emision_nd']
            motivo = datos_nota_debito['motivo_nd']
            id_usuario = datos_nota_debito['id_usuario']
            detalle = datos_nota_debito['detalle']

            es_factura_electronica = datos_nota_debito.get('es_factura_electronica', False)
            nro_timbrado = datos_nota_debito.get('nro_timbrado_nd', '').strip()
            fecha_vigencia_timbrado = datos_nota_debito.get('fecha_vigencia_timbrado_nd')
            fecha_vencimiento_timbrado = datos_nota_debito.get('fecha_vencimiento_timbrado_nd')

            # 1. Obtener proveedor_id de la factura original
            cur.execute(
                "SELECT proveedor_id FROM compra_fac WHERE id = %s",
                (id_factura_original,)
            )
            row = cur.fetchone()
            if not row:
                raise Exception(f"Factura original {id_factura_original} no encontrada")
            proveedor_id = row[0]

            # 2. Calcular totales fiscales
            subtotal_total = 0
            iva_total = 0
            total_total = 0

            for item in detalle:
                subtotal_total += float(item.get('subtotal', 0))
                iva_total += float(item.get('iva', 0))
                total_total += float(item.get('monto_debitado', 0))

            # 3. Insertar cabecera nota de débito
            cur.execute("""
                INSERT INTO compra_nota_debito (
                    id_factura_compra_original,
                    nro_nota_debito,
                    fecha_emision,
                    motivo,
                    subtotal,
                    total_iva,
                    monto_total,
                    estado_id,
                    usuario_creacion_id,
                    es_nota_debito_electronica,
                    nro_timbrado,
                    fecha_vigencia_timbrado,
                    fecha_vencimiento_timbrado
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_nota_debito
            """, (
                id_factura_original,
                nro_nota_debito,
                fecha_emision,
                motivo,
                round(subtotal_total, 2),
                round(iva_total, 2),
                round(total_total, 2),
                3,  # estado_id = 3 (Aprobado)
                id_usuario,
                es_factura_electronica,
                nro_timbrado,
                fecha_vigencia_timbrado,
                fecha_vencimiento_timbrado
            ))
            id_nota_debito = cur.fetchone()[0]

            # 4. Insertar detalle de la nota de débito
            for item in detalle:
                id_detalle_fc_original = item['id_detalle_fc_original']

                cur.execute(
                    "SELECT item_id FROM compra_detalle_fac WHERE id = %s",
                    (id_detalle_fc_original,)
                )
                row_det = cur.fetchone()
                if not row_det:
                    raise Exception(f"Detalle FC original {id_detalle_fc_original} no encontrado")
                item_id = row_det[0]

                monto_debitado = float(item.get('monto_debitado', 0))
                subtotal_linea = float(item.get('subtotal', 0))
                iva_linea = float(item.get('iva', 0))
                total_linea = monto_debitado
                porcentaje_iva = float(item.get('porcentaje_iva', 0))
                concepto = item.get('concepto', '')
                condicion_pago_id = 1
                metodo_pago_id = 6

                cur.execute("""
                    INSERT INTO compra_detalle_nd (
                        id_nota_debito, id_detalle_fc_original, item_id,
                        monto_debitado, subtotal_linea, iva_linea,
                        total_linea, porcentaje_iva, concepto, condicion_pago_id, matodo_pago_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    id_nota_debito, id_detalle_fc_original, item_id,
                    round(monto_debitado, 2), round(subtotal_linea, 2), round(iva_linea, 2),
                    round(total_linea, 2), round(porcentaje_iva, 2), concepto, condicion_pago_id, metodo_pago_id
                ))

            # 5. Insertar en cuentas_a_pagar
            cur.execute("""
                INSERT INTO cuentas_a_pagar (
                    nota_debito_id, proveedor_id, numero_documento,
                    fecha_emision, monto_total, saldo_pendiente, estado,
                    usuario_creacion_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                id_nota_debito, proveedor_id,
                f"ND-{nro_nota_debito}",
                fecha_emision,
                round(total_total, 2),
                round(total_total, 2),
                'PENDIENTE',
                id_usuario
            ))

            # 6. Insertar en libro_compras
            periodo = fecha_emision[:7]

            partes_nro = nro_nota_debito.split('-')
            establecimiento = partes_nro[0] if len(partes_nro) > 0 else ''
            punto_expedicion = partes_nro[1] if len(partes_nro) > 1 else ''
            nro_doc = partes_nro[2] if len(partes_nro) > 2 else nro_nota_debito

            gravadas_10 = 0
            gravadas_5 = 0
            iva_10 = 0
            iva_5 = 0

            for item in detalle:
                porcentaje = float(item.get('porcentaje_iva', 0))
                sub = float(item.get('subtotal', 0))
                iva = float(item.get('iva', 0))

                if porcentaje == 10:
                    gravadas_10 += sub
                    iva_10 += iva
                elif porcentaje == 5:
                    gravadas_5 += sub
                    iva_5 += iva

            cur.execute("""
                INSERT INTO libro_compras (
                    periodo, compra_fac_id, proveedor_id,
                    establecimiento, punto_expedicion, numero_documento,
                    fecha_emision, gravadas_10, gravadas_5, exentas,
                    iva_10, iva_5, total_operacion,
                    estado, usuario_creacion_id, compra_nd_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                periodo, id_factura_original, proveedor_id,
                establecimiento, punto_expedicion, nro_doc,
                fecha_emision,
                round(gravadas_10, 2),
                round(gravadas_5, 2),
                0,
                round(iva_10, 2),
                round(iva_5, 2),
                round(total_total, 2),
                'ACTIVO',
                id_usuario,
                id_nota_debito
            ))

            con.commit()
            return {
                'success': True,
                'message': f'Nota de débito {nro_nota_debito} creada correctamente',
                'id_nota_debito': id_nota_debito
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error al guardar nota de débito: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': str(e)
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()



# ══════════════════════════════════════════════════════════════════════════
# LISTADO CON FILTROS
# ══════════════════════════════════════════════════════════════════════════

    def get_notas_debito(self, proveedor_id=None, estado_id=None,
                        fecha_desde=None, fecha_hasta=None):
        """Listado de Notas de Débito con filtros opcionales."""
        filtros = []
        params  = []

        if proveedor_id:
            filtros.append("p.id_proveedor = %s")
            params.append(proveedor_id)
        if estado_id:
            filtros.append("nd.estado_id = %s")
            params.append(estado_id)
        if fecha_desde:
            filtros.append("nd.fecha_emision >= %s")
            params.append(fecha_desde)
        if fecha_hasta:
            filtros.append("nd.fecha_emision <= %s")
            params.append(fecha_hasta)

        where = ("WHERE " + " AND ".join(filtros)) if filtros else ""

        query = f'''
            SELECT
                nd.id_nota_debito,
                nd.nro_nota_debito,
                p.ruc || ' - ' || p.razon_social          AS proveedor,
                p.id_proveedor,
                TO_CHAR(nd.fecha_emision, 'DD/MM/YYYY')   AS fecha_emision,
                nd.motivo,
                nd.subtotal,
                nd.total_iva,
                nd.monto_total,
                e.descripcion                             AS estado,
                nd.estado_id,
                cf.nro_factura                            AS nro_factura_original,
                nd.id_factura_compra_original,
                TO_CHAR(nd.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                u.username                                AS usuario_creacion
            FROM  compra_nota_debito nd
            INNER JOIN compra_fac  cf ON cf.id           = nd.id_factura_compra_original
            INNER JOIN proveedores p  ON p.id_proveedor  = cf.proveedor_id
            INNER JOIN estados     e  ON e.id            = nd.estado_id
            LEFT  JOIN usuarios    u  ON u.id_usuario    = nd.usuario_creacion_id
            {where}
            ORDER BY nd.fecha_creacion DESC
        '''

        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()

            resultado = []
            for row in rows:
                resultado.append({
                    'id_nota_debito'       : row[0],
                    'nro_nota_debito'      : row[1],
                    'proveedor'            : row[2],
                    'id_proveedor'         : row[3],
                    'fecha_emision'        : row[4],
                    'motivo'               : row[5],
                    'subtotal'             : float(row[6]) if row[6] else 0,
                    'total_iva'            : float(row[7]) if row[7] else 0,
                    'monto_total'          : float(row[8]) if row[8] else 0,
                    'estado'               : row[9],
                    'estado_id'            : row[10],
                    'nro_factura_original' : row[11],
                    'id_factura_original'  : row[12],
                    'fecha_creacion'       : row[13],
                    'usuario_creacion'     : row[14],
                })
            return resultado

        except Exception as e:
            print(f"Error en get_notas_debito: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur: cur.close()
            if con: con.close()


    # ══════════════════════════════════════════════════════════════════════════
    # DETALLE DE UNA ND
    # ══════════════════════════════════════════════════════════════════════════

    def get_detalle_nd(self, id_nd):
        """Retorna cabecera + ítems de una ND para el modal de detalle."""
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # ── Cabecera ──────────────────────────────────────────────────────
            cur.execute('''
                SELECT
                    nd.id_nota_debito,
                    nd.nro_nota_debito,
                    p.ruc || ' - ' || p.razon_social          AS proveedor,
                    TO_CHAR(nd.fecha_emision, 'DD/MM/YYYY')   AS fecha_emision,
                    nd.motivo,
                    nd.subtotal,
                    nd.total_iva,
                    nd.monto_total,
                    e.descripcion                             AS estado,
                    nd.estado_id,
                    cf.nro_factura                            AS nro_factura_original,
                    TO_CHAR(nd.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                    u.username                                AS usuario_creacion
                FROM  compra_nota_debito nd
                INNER JOIN compra_fac  cf ON cf.id           = nd.id_factura_compra_original
                INNER JOIN proveedores p  ON p.id_proveedor  = cf.proveedor_id
                INNER JOIN estados     e  ON e.id            = nd.estado_id
                LEFT  JOIN usuarios    u  ON u.id_usuario    = nd.usuario_creacion_id
                WHERE nd.id_nota_debito = %s
            ''', (id_nd,))

            row = cur.fetchone()
            if not row:
                return None

            cabecera = {
                'id_nota_debito'       : row[0],
                'nro_nota_debito'      : row[1],
                'proveedor'            : row[2],
                'fecha_emision'        : row[3],
                'motivo'               : row[4],
                'subtotal'             : float(row[5]) if row[5] else 0,
                'total_iva'            : float(row[6]) if row[6] else 0,
                'monto_total'          : float(row[7]) if row[7] else 0,
                'estado'               : row[8],
                'estado_id'            : row[9],
                'nro_factura_original' : row[10],
                'fecha_creacion'       : row[11],
                'usuario_creacion'     : row[12],
            }

            # ── Ítems ─────────────────────────────────────────────────────────
            cur.execute('''
                SELECT
                    dnd.item_id,
                    i.descripcion,
                    dnd.monto_debitado,
                    dnd.subtotal_linea,
                    dnd.iva_linea,
                    dnd.total_linea,
                    dnd.porcentaje_iva,
                    dnd.concepto
                FROM  compra_detalle_nd dnd
                INNER JOIN items i ON i.codigo_item = dnd.item_id
                WHERE dnd.id_nota_debito = %s
                ORDER BY dnd.id_detalle_nd
            ''', (id_nd,))

            items = []
            for r in cur.fetchall():
                items.append({
                    'item_id'        : r[0],
                    'descripcion'    : r[1],
                    'monto_debitado' : float(r[2]) if r[2] else 0,
                    'subtotal_linea' : float(r[3]) if r[3] else 0,
                    'iva_linea'      : float(r[4]) if r[4] else 0,
                    'total_linea'    : float(r[5]) if r[5] else 0,
                    'porcentaje_iva' : float(r[6]) if r[6] else 0,
                    'concepto'       : r[7] or '',
                })

            return {'cabecera': cabecera, 'items': items}

        except Exception as e:
            print(f"Error en get_detalle_nd: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur: cur.close()
            if con: con.close()


    # ══════════════════════════════════════════════════════════════════════════
    # ANULAR NOTA DE DÉBITO
    # ══════════════════════════════════════════════════════════════════════════

    def anular_nota_debito(self, id_nd, motivo_anulacion, id_usuario):
        """
        Anula una ND y revierte sus efectos contables:
        1. Valida que exista y no esté ya anulada (estado_id != 14)
        2. Anula cuentas_a_pagar  → estado = 'ANULADO'
        3. Anula libro_compras    → estado = 'ANULADO'
        4. Cambia estado_id = 14 en compra_nota_debito
            + agrega motivo de anulación
        ⚠️  NO afecta stock (la ND nunca lo modificó)
        """
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            con.autocommit = False

            # ── 1. VERIFICAR ND ───────────────────────────────────────────────
            cur.execute('''
                SELECT
                    nd.id_nota_debito,
                    nd.estado_id,
                    nd.nro_nota_debito,
                    nd.id_factura_compra_original,
                    e.descripcion AS estado_desc
                FROM  compra_nota_debito nd
                INNER JOIN estados e ON e.id = nd.estado_id
                WHERE nd.id_nota_debito = %s
            ''', (id_nd,))

            nd_info = cur.fetchone()

            if not nd_info:
                return {
                    'success': False,
                    'message': 'Nota de débito no encontrada'
                }

            estado_id = nd_info[1]
            nro_nd    = nd_info[2]

            # Verificar que no esté ya anulada
            if estado_id == 14:
                return {
                    'success': False,
                    'message': f'La nota de débito {nro_nd} ya se encuentra anulada'
                }

            # ── 2. ANULAR CUENTAS A PAGAR ─────────────────────────────────────
            cur.execute('''
                UPDATE cuentas_a_pagar
                SET    estado = 'ANULADO'
                WHERE  nota_debito_id = %s
            ''', (id_nd,))

            filas_cap = cur.rowcount
            print(f"DEBUG: cuentas_a_pagar anuladas: {filas_cap} fila(s)")

            # ── 3. ANULAR LIBRO DE COMPRAS ────────────────────────────────────
            cur.execute('''
                UPDATE libro_compras
                SET    estado = 'ANULADO'
                WHERE  compra_nd_id = %s
            ''', (id_nd,))

            filas_lc = cur.rowcount
            print(f"DEBUG: libro_compras anuladas: {filas_lc} fila(s)")

            # ── 4. CAMBIAR ESTADO ND → 14 (Anulado) ──────────────────────────
            cur.execute('''
                UPDATE compra_nota_debito
                SET    estado_id = 14,
                    motivo    = motivo || ' | ANULADO: ' || %s
                WHERE  id_nota_debito = %s
            ''', (motivo_anulacion, id_nd))

            con.commit()
            print(f"DEBUG: ND {nro_nd} anulada correctamente")

            return {
                'success'         : True,
                'message'         : f'Nota de débito {nro_nd} anulada correctamente',
                'nro_nota_debito' : nro_nd
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en anular_nota_debito: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al anular: {str(e)}'
            }
        finally:
            if cur: cur.close()
            if con: con.close()