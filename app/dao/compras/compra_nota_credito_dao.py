
from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta

class NotaCreditoDao:
    
  

    def guardar_nota_credito(self, datos_nota_credito):
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            print("DEBUG: Iniciando creación de nota de crédito", datos_nota_credito.get('nro_nota_credito'))
            print(datos_nota_credito)

            # =========================
            # Obtener proveedor de la factura original
            # =========================
            query_proveedor = '''
                SELECT proveedor_id
                FROM compra_fac
                WHERE id = %s
            '''
            cur.execute(query_proveedor, (datos_nota_credito['id_factura_compra_original'],))
            proveedor_result = cur.fetchone()

            if not proveedor_result:
                raise Exception("No se encontró la factura de compra original")

            proveedor_id = proveedor_result[0]

            # =========================
            # Parsear número de nota crédito
            # =========================
            partes_nro_nc = datos_nota_credito['nro_nota_credito'].split('-')

            if len(partes_nro_nc) != 3:
                raise Exception("Formato de número de nota de crédito inválido")

            establecimiento = partes_nro_nc[0]
            punto_expedicion = partes_nro_nc[1]
            numero_documento = partes_nro_nc[2]

            print(f"DEBUG: Proveedor ID: {proveedor_id}, Establecimiento: {establecimiento}, Punto expedición: {punto_expedicion}")

            # =========================
            # Validar duplicado
            # =========================
            cur.execute("""
                SELECT 1
                FROM compra_nota_credito
                WHERE nro_nota_credito = %s
                LIMIT 1
            """, (datos_nota_credito['nro_nota_credito'],))

            if cur.fetchone():
                raise Exception("Ya existe una nota de crédito con ese número")

            # =========================
            # VALIDACIÓN DETALLE
            # =========================
            for detalle in datos_nota_credito['detalle']:
                item_id = detalle.get('item_id') or detalle.get('itemId')

                if not item_id:
                    raise Exception("Falta item_id en el detalle")

                cantidad_nueva = float(detalle['cantidad_acreditada'])

                cur.execute("""
                    SELECT cantidad
                    FROM compra_detalle_fac
                    WHERE compra_fac_id = %s
                    AND item_id = %s
                """, (datos_nota_credito['id_factura_compra_original'], item_id))

                row_fac = cur.fetchone()

                if not row_fac:
                    raise Exception(f"No existe el item {item_id} en la factura original")

                cantidad_facturada = float(row_fac[0])

                cur.execute("""
                    SELECT COALESCE(SUM(dnc.cantidad_acreditada), 0)
                    FROM compra_detalle_nc dnc
                    INNER JOIN compra_nota_credito nc
                        ON nc.id_nota_credito = dnc.id_nota_credito
                    WHERE nc.id_factura_compra_original = %s
                    AND dnc.item_id = %s
                    AND nc.estado_id != 14
                """, (datos_nota_credito['id_factura_compra_original'], item_id))

                ya_acreditado = float(cur.fetchone()[0])
                disponible = cantidad_facturada - ya_acreditado

                if cantidad_nueva > disponible:
                    raise Exception(
                        f"Cantidad excede disponible. Facturado={cantidad_facturada}, "
                        f"Acreditado={ya_acreditado}, Disponible={disponible}"
                    )

            # =========================
            # INSERT CABECERA
            # =========================
            subtotal_nc = sum(float(d['subtotal']) for d in datos_nota_credito['detalle'])
            total_iva_nc = sum(float(d['iva']) for d in datos_nota_credito['detalle'])
            monto_total_nc = float(datos_nota_credito['monto_total_credito'])

            query_nc = '''
                INSERT INTO compra_nota_credito (
                    id_factura_compra_original,
                    nro_nota_credito,
                    fecha_emision,
                    motivo,
                    subtotal,
                    total_iva,
                    monto_total,
                    estado_id,
                    usuario_creacion_id,
                    es_factura_electronica,
                    nro_timbrado,
                    fecha_vigencia_timbrado,
                    fecha_vencimiento_timbrado
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_nota_credito
            '''

            cur.execute(query_nc, (
                datos_nota_credito['id_factura_compra_original'],
                datos_nota_credito['nro_nota_credito'],
                datos_nota_credito['fecha_emision_nc'],
                datos_nota_credito['motivo_nc'],
                subtotal_nc,
                total_iva_nc,
                monto_total_nc,
                13,
                datos_nota_credito['id_usuario'],
                datos_nota_credito.get('es_factura_electronica', False),
                datos_nota_credito.get('nro_timbrado_nc'),
                datos_nota_credito.get('fecha_vigencia_timbrado_nc'),
                datos_nota_credito.get('fecha_vencimiento_timbrado_nc')
            ))

            id_nota_credito = cur.fetchone()[0]
            print(f"DEBUG: Nota de crédito creada ID={id_nota_credito}")

            # =========================
            # INSERT DETALLE
            # =========================
            for detalle in datos_nota_credito['detalle']:
                item_id = detalle.get('item_id') or detalle.get('itemId')

                cur.execute("""
                    INSERT INTO compra_detalle_nc (
                        id_nota_credito,
                        item_id,
                        cantidad_acreditada,
                        precio_unitario,
                        subtotal_linea,
                        iva_linea,
                        total_linea,
                        porcentaje_iva
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    id_nota_credito,
                    item_id,
                    float(detalle['cantidad_acreditada']),
                    float(detalle['precio_unitario']),
                    float(detalle['subtotal']),
                    float(detalle['iva']),
                    float(detalle['monto_total_linea']),
                    float(detalle['porcentaje_iva'])
                ))

                print(f"DEBUG: Detalle insertado item={item_id}")

                for afectacion in detalle.get('afectaciones_stock', []):
                    cur.execute("""
                        UPDATE stock_lote_deposito
                        SET cantidad = cantidad - %s
                        WHERE id = %s
                    """, (
                        float(afectacion['cantidad_a_descontar']),
                        afectacion['id_registro_stock']
                    ))

            # =========================
            # LIBRO COMPRAS (NEGATIVO)
            # =========================
            gravadas_10 = 0
            gravadas_5 = 0
            exentas = 0
            iva_10 = 0
            iva_5 = 0

            for detalle in datos_nota_credito['detalle']:
                porcentaje_iva = float(detalle.get('porcentaje_iva', 0))
                subtotal_linea = float(detalle.get('subtotal', 0))
                iva_linea = float(detalle.get('iva', 0))
                total_linea = float(detalle.get('monto_total_linea', 0))

                if porcentaje_iva == 10:
                    gravadas_10 += subtotal_linea
                    iva_10 += iva_linea
                elif porcentaje_iva == 5:
                    gravadas_5 += subtotal_linea
                    iva_5 += iva_linea
                else:
                    exentas += total_linea

            periodo = datos_nota_credito['fecha_emision_nc'][:7]

            cur.execute("""
                INSERT INTO public.libro_compras (
                    periodo,
                    proveedor_id,
                    establecimiento,
                    punto_expedicion,
                    numero_documento,
                    fecha_emision,
                    gravadas_10,
                    gravadas_5,
                    exentas,
                    iva_10,
                    iva_5,
                    total_operacion,
                    condicion_pago_id,
                    usuario_creacion_id,
                    compra_nc_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                periodo,
                proveedor_id,
                establecimiento,
                punto_expedicion,
                numero_documento,
                datos_nota_credito['fecha_emision_nc'],
                -gravadas_10,
                -gravadas_5,
                -exentas,
                -iva_10,
                -iva_5,
                -monto_total_nc,
                None,
                datos_nota_credito['id_usuario'],
                id_nota_credito
            ))

            print("DEBUG: Libro compras NC insertado")

            # =========================
            # ACTUALIZAR CUENTAS A PAGAR
            # =========================
           # ACTUALIZAR CUENTAS A PAGAR
            monto_restante_nc = monto_total_nc

            cur.execute("""
                SELECT id, saldo_pendiente, numero_cuota
                FROM cuentas_a_pagar_detalle
                WHERE factura_id = %s
                AND saldo_pendiente > 0
                ORDER BY numero_cuota ASC
                FOR UPDATE
            """, (datos_nota_credito['id_factura_compra_original'],))

            cuotas_pendientes = cur.fetchall()

            for id_detalle_cp, saldo_pendiente, numero_cuota in cuotas_pendientes:
                if monto_restante_nc <= 0:
                    break

                saldo_pendiente = float(saldo_pendiente)
                monto_aplicar = min(saldo_pendiente, monto_restante_nc)
                nuevo_saldo = saldo_pendiente - monto_aplicar
                nuevo_estado = 'PAGADO' if nuevo_saldo <= 0 else 'PENDIENTE'

                cur.execute("""
                    UPDATE cuentas_a_pagar_detalle
                    SET saldo_pendiente = %s,
                        monto_pagado    = monto_pagado + %s,
                        nota_credito_id = %s,
                        estado = %s,
                        observacion_saldo = COALESCE(observacion_saldo, '') ||
                            CASE
                                WHEN observacion_saldo IS NULL OR observacion_saldo = '' THEN ''
                                ELSE ' | '
                            END || %s
                    WHERE id = %s
                """, (
                    nuevo_saldo,
                    monto_aplicar,
                    id_nota_credito,   # ← agregar
                    nuevo_estado,
                    f'Aplicado por nota de crédito N° {datos_nota_credito["nro_nota_credito"]}',
                    id_detalle_cp
                ))

                monto_restante_nc -= monto_aplicar
    

            if monto_restante_nc > 0:
                raise Exception(
                    f"La nota de crédito excede el saldo pendiente de la factura. Excedente: {monto_restante_nc}"
                )

            con.commit()
            print("DEBUG: Transacción OK")

            return {
                "success": True,
                "id_nota_credito": id_nota_credito
            }

        except Exception as e:
            if con:
                con.rollback()
            print("DEBUG: Error, rollback")
            print(e)
            raise e

        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    # ══════════════════════════════════════════════════════════════════════════
    # CONSULTA Y ANULACIÓN
    # ══════════════════════════════════════════════════════════════════════════

    def get_notas_credito(self, proveedor_id=None, estado_id=None,
                          fecha_desde=None, fecha_hasta=None):
        """Listado de Notas de Crédito con filtros opcionales."""
        filtros = []
        params  = []

        if proveedor_id:
            filtros.append("p.id_proveedor = %s")
            params.append(proveedor_id)
        if estado_id:
            filtros.append("nc.estado_id = %s")
            params.append(estado_id)
        if fecha_desde:
            filtros.append("nc.fecha_emision >= %s")
            params.append(fecha_desde)
        if fecha_hasta:
            filtros.append("nc.fecha_emision <= %s")
            params.append(fecha_hasta)

        where = ("WHERE " + " AND ".join(filtros)) if filtros else ""

        query = f'''
           SELECT
                nc.id_nota_credito,
                nc.nro_nota_credito,
                p.ruc || ' - ' || p.razon_social        AS proveedor,
                p.id_proveedor,
                TO_CHAR(nc.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                nc.motivo,
                nc.subtotal,
                nc.total_iva,
                nc.monto_total,
                e.descripcion                           AS estado,
                nc.estado_id,
                cf.nro_factura                        AS nro_factura_original,
                nc.id_factura_compra_original,
                TO_CHAR(nc.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                u.username                              AS usuario_creacion
            FROM  compra_nota_credito nc
            INNER JOIN compra_fac cf ON cf.id           = nc.id_factura_compra_original
            INNER JOIN proveedores p  ON p.id_proveedor  = cf.proveedor_id
            INNER JOIN estados    e  ON e.id            = nc.estado_id
            LEFT  JOIN usuarios   u  ON u.id_usuario    = nc.usuario_creacion_id
            {where}
            ORDER BY nc.fecha_creacion DESC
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
                    'id_nota_credito'      : row[0],
                    'nro_nota_credito'     : row[1],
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
            print(f"Error en get_notas_credito: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_detalle_nc(self, id_nc):
        """Retorna cabecera + ítems de una NC para el modal de detalle."""
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # Cabecera
            cur.execute('''
                 SELECT
                    nc.id_nota_credito,
                    nc.nro_nota_credito,
                    p.ruc || ' - ' || p.razon_social        AS proveedor,
                    TO_CHAR(nc.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                    nc.motivo,
                    nc.subtotal,
                    nc.total_iva,
                    nc.monto_total,
                    e.descripcion                           AS estado,
                    nc.estado_id,
                    cf.nro_factura                        AS nro_factura_original,
                    TO_CHAR(nc.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                    u.username                              AS usuario_creacion
                FROM  compra_nota_credito nc
                INNER JOIN compra_fac cf ON cf.id           = nc.id_factura_compra_original
                INNER JOIN proveedores  p  ON p.id_proveedor  = cf.proveedor_id
                INNER JOIN estados    e  ON e.id            = nc.estado_id
                LEFT  JOIN usuarios   u  ON u.id_usuario    = nc.usuario_creacion_id
                WHERE nc.id_nota_credito = %s
            ''', (id_nc,))
            row = cur.fetchone()
            if not row:
                return None

            cabecera = {
                'id_nota_credito'      : row[0],
                'nro_nota_credito'     : row[1],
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

            # Ítems
            cur.execute('''
                SELECT
                    dnc.item_id,
                    i.descripcion,
                    dnc.cantidad_acreditada,
                    dnc.precio_unitario,
                    dnc.porcentaje_iva,
                    dnc.iva_linea,
                    dnc.total_linea
                FROM  compra_detalle_nc dnc
                INNER JOIN items i ON i.codigo_item = dnc.item_id
                WHERE dnc.id_nota_credito = %s
                ORDER BY dnc.id_nota_credito
            ''', (id_nc,))
            items = []
            for r in cur.fetchall():
                items.append({
                    'item_id'            : r[0],
                    'descripcion'        : r[1],
                    'cantidad_acreditada': float(r[2]) if r[2] else 0,
                    'precio_unitario'    : float(r[3]) if r[3] else 0,
                    'porcentaje_iva'     : float(r[4]) if r[4] else 0,
                    'iva_linea'          : float(r[5]) if r[5] else 0,
                    'total_linea'        : float(r[6]) if r[6] else 0,
                })

            return {'cabecera': cabecera, 'items': items}

        except Exception as e:
            print(f"Error en get_detalle_nc: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_proveedores_nc(self):
        """Proveedores que tienen al menos una NC registrada (para el filtro)."""
        query = '''
            SELECT DISTINCT
                p.id_proveedor,
                p.ruc || ' - ' || p.razon_social AS proveedor
            FROM  compra_nota_credito nc
            INNER JOIN compra_fac cf ON cf.id          = nc.id_factura_compra_original
            INNER JOIN proveedores  p  ON p.id_proveedor = cf.proveedor_id
            ORDER BY proveedor
        '''
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            return [{'id_proveedor': r[0], 'proveedor': r[1]} for r in rows]
        except Exception as e:
            print(f"Error en get_proveedores_nc: {e}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    
    def anular_nota_credito(self, id_nc, motivo_anulacion, id_usuario):

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            ESTADO_ANULADO = 14

            # ─────────────────────────────────────────────
            # 1) Obtener cabecera
            # ─────────────────────────────────────────────
            cur.execute("""
                SELECT
                    id_nota_credito,
                    id_factura_compra_original,
                    nro_nota_credito,
                    monto_total,
                    estado_id
                FROM compra_nota_credito
                WHERE id_nota_credito = %s
                FOR UPDATE
            """, (id_nc,))

            nc = cur.fetchone()

            if not nc:
                raise Exception("La nota de crédito no existe")

            id_fac_orig = nc[1]
            nro_nc = nc[2]
            monto_total_nc = float(nc[3] or 0)
            estado_actual = nc[4]

            if estado_actual == ESTADO_ANULADO:
                raise Exception("La nota de crédito ya está anulada")

            # ─────────────────────────────────────────────
            # 2) Obtener detalle
            # ─────────────────────────────────────────────
            cur.execute("""
                SELECT
                    dnc.item_id,
                    dnc.cantidad_acreditada,
                    i.requiere_lote,
                    i.descripcion
                FROM compra_detalle_nc dnc
                INNER JOIN items i
                    ON i.codigo_item = dnc.item_id
                WHERE dnc.id_nota_credito = %s
            """, (id_nc,))

            detalles = cur.fetchall()

            if not detalles:
                raise Exception("La nota de crédito no tiene detalles")

            # ─────────────────────────────────────────────
            # 3) Revertir stock
            # ─────────────────────────────────────────────
            for det in detalles:

                item_id = det[0]
                cant_devolver = float(det[1] or 0)
                requiere_lote = det[2]
                desc_item = det[3]

                if cant_devolver <= 0:
                    continue

                cur.execute("""
                    SELECT id, cantidad
                    FROM stock_lote_deposito
                    WHERE items_codigo = %s
                    AND compra_fac_id = %s
                    ORDER BY id
                    LIMIT 1
                    FOR UPDATE
                """, (item_id, id_fac_orig))

                stock = cur.fetchone()

                if not stock:
                    raise Exception(
                        f"No se encontró stock para el ítem {desc_item} (ID {item_id})"
                    )

                id_stock = stock[0]

                cur.execute("""
                    UPDATE stock_lote_deposito
                    SET cantidad = cantidad + %s
                    WHERE id = %s
                """, (round(cant_devolver, 2), id_stock))

                if cur.rowcount == 0:
                    raise Exception(f"No se pudo revertir stock para {desc_item}")

            # ─────────────────────────────────────────────
            # 4) Revertir cuentas a pagar
            # ─────────────────────────────────────────────
          # ─────────────────────────────────────────────
            # 4) Revertir cuentas a pagar
            # ─────────────────────────────────────────────
            monto_restante = monto_total_nc

            cur.execute("""
                SELECT id, monto_pagado, saldo_pendiente, numero_cuota
                FROM cuentas_a_pagar_detalle
                WHERE nota_credito_id = %s
                ORDER BY numero_cuota DESC
                FOR UPDATE
            """, (id_nc,))

            cuotas = cur.fetchall()

            if not cuotas:
                raise Exception(f"No se encontraron cuotas afectadas por la NC {nro_nc}")

            for id_det, monto_pagado, saldo_pendiente, numero_cuota in cuotas:
                if monto_restante <= 0:
                    break

                monto_pagado    = float(monto_pagado)
                saldo_pendiente = float(saldo_pendiente)
                monto_revertir  = min(monto_pagado, monto_restante)

                cur.execute("""
                    UPDATE cuentas_a_pagar_detalle
                    SET monto_pagado    = monto_pagado    - %s,
                        saldo_pendiente = saldo_pendiente + %s,
                        nota_credito_id = NULL,
                        estado          = 'PENDIENTE',
                        observacion_saldo = COALESCE(observacion_saldo, '') ||
                            CASE
                                WHEN observacion_saldo IS NULL OR observacion_saldo = '' THEN ''
                                ELSE ' | '
                            END || %s
                    WHERE id = %s
                """, (
                    monto_revertir,
                    monto_revertir,
                    f'Revertido por anulación NC N° {nro_nc}',
                    id_det
                ))

                monto_restante -= monto_revertir

            # ─────────────────────────────────────────────
            # 5) Anular libro compras
            # ─────────────────────────────────────────────
            cur.execute("""
                UPDATE libro_compras
                SET estado = 'ANULADO'
                WHERE compra_nc_id = %s
            """, (id_nc,))

            # ─────────────────────────────────────────────
            # 6) Marcar NC como anulada
            # ─────────────────────────────────────────────
            cur.execute("""
                UPDATE compra_nota_credito
                SET estado_id = %s
                WHERE id_nota_credito = %s
            """, (ESTADO_ANULADO, id_nc))

            con.commit()

            return {
                "success": True,
                "mensaje": f"Nota de crédito {nro_nc} anulada correctamente"
            }

        except Exception as e:
            if con:
                con.rollback()
            raise e

        finally:
            if cur:
                cur.close()
            if con:
                con.close()



    def get_opciones_cuotas_intervalos(self):
        """Obtener valores permitidos de los ENUMs cantidad_cuotas e intervalo_dias"""
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # Obtener valores del ENUM cantidad_cuotas y convertir a int
            cur.execute("""
                SELECT enumlabel
                FROM pg_enum
                WHERE enumtypid = 'enum_cantidad_cuotas'::regtype
                ORDER BY enumsortorder;
            """)
            cuotas = [int(row[0]) for row in cur.fetchall()]

            # Obtener valores del ENUM intervalo_dias y convertir a int
            cur.execute("""
                SELECT enumlabel
                FROM pg_enum
                WHERE enumtypid = 'enum_intervalo_dias'::regtype
                ORDER BY enumsortorder;
            """)
            intervalos = [int(row[0]) for row in cur.fetchall()]

            return {
                'success': True,
                'cuotas': cuotas,
                'intervalos': intervalos
            }

        except Exception as e:
            print(f"[ERROR] get_opciones_cuotas_intervalos: {e}")
            import traceback
            traceback.print_exc()

            return {
                'success': False,
                'message': str(e),
                'cuotas': [2, 3, 4, 5, 6],
                'intervalos': [15, 30, 45, 60]
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()