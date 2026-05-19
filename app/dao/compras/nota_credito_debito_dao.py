"""
DAO Unificado para Notas de Crédito y Débito
Maneja NC y ND con métodos compartidos y específicos
"""

from app.conexion.Conexion import Conexion
from typing import Optional, List, Dict, Any


class NotaCreditoDebitoDao:
    """
    DAO unificado para Notas de Crédito y Notas de Débito.
    Centraliza la lógica común y separa lo específico de cada tipo.
    """

    def __init__(self):
        self.TIPO_DOC_NC = 7   # Tipo documento Nota de Crédito
        self.TIPO_DOC_ND = 9   # Tipo documento Nota de Débito
        self.ESTADO_INICIAL = 1   # Estado: Generado/Vigente
        self.ESTADO_ANULADO = 14  # Estado: Anulado

    # ══════════════════════════════════════════════════════════════════════
    # MÉTODOS COMPARTIDOS - LISTADO
    # ══════════════════════════════════════════════════════════════════════

    def get_notas_ajuste(self, tipo: str = 'TODOS', proveedor_id: Optional[int] = None,
                         estado_id: Optional[int] = None, fecha_desde: Optional[str] = None,
                         fecha_hasta: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Obtiene lista unificada de NC y ND con filtros.
        
        Args:
            tipo: 'NC', 'ND' o 'TODOS'
            proveedor_id: ID del proveedor (opcional)
            estado_id: ID del estado (opcional)
            fecha_desde: Fecha inicio 'YYYY-MM-DD' (opcional)
            fecha_hasta: Fecha fin 'YYYY-MM-DD' (opcional)
        
        Returns:
            Lista de diccionarios con notas de ajuste
        """
        resultado = []

        if tipo in ['NC', 'TODOS']:
            nc_list = self.get_notas_credito(proveedor_id, estado_id, fecha_desde, fecha_hasta)
            for nc in nc_list:
                nc['tipo'] = 'NC'
                nc['id'] = nc['id_nota_credito']
                nc['nro_nota'] = nc['nro_nota_credito']
            resultado.extend(nc_list)

        if tipo in ['ND', 'TODOS']:
            nd_list = self.get_notas_debito(proveedor_id, estado_id, fecha_desde, fecha_hasta)
            for nd in nd_list:
                nd['tipo'] = 'ND'
                nd['id'] = nd['id_nota_debito']
                nd['nro_nota'] = nd['nro_nota_debito']
            resultado.extend(nd_list)

        # Ordenar por fecha descendente
        resultado.sort(key=lambda x: x.get('fecha_emision_iso', ''), reverse=True)
        return resultado

    # ══════════════════════════════════════════════════════════════════════
    # NOTAS DE CRÉDITO - LISTADO Y DETALLE
    # ══════════════════════════════════════════════════════════════════════

    def get_notas_credito(self, proveedor_id: Optional[int] = None,
                          estado_id: Optional[int] = None,
                          fecha_desde: Optional[str] = None,
                          fecha_hasta: Optional[str] = None) -> List[Dict[str, Any]]:
        """Listado de Notas de Crédito con filtros opcionales."""
        
        filtros = []
        params = []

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
                p.ruc || ' - ' || p.razon_social AS proveedor,
                p.id_proveedor,
                TO_CHAR(nc.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                nc.fecha_emision AS fecha_emision_iso,
                nc.motivo,
                nc.subtotal,
                nc.total_iva,
                nc.monto_total,
                e.descripcion AS estado,
                nc.estado_id,
                cf.nro_factura AS nro_factura_original,
                nc.id_factura_compra_original,
                TO_CHAR(nc.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                u.username AS usuario_creacion
            FROM compra_nota_credito nc
            INNER JOIN compra_fac cf ON cf.id = nc.id_factura_compra_original
            INNER JOIN proveedores p ON p.id_proveedor = cf.proveedor_id
            INNER JOIN estados e ON e.id = nc.estado_id
            LEFT JOIN usuarios u ON u.id_usuario = nc.usuario_creacion_id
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
                    'id_nota_credito': row[0],
                    'nro_nota_credito': row[1],
                    'proveedor': row[2],
                    'id_proveedor': row[3],
                    'fecha_emision': row[4],
                    'fecha_emision_iso': str(row[5]) if row[5] else row[4],
                    'motivo': row[6],
                    'subtotal': float(row[7]) if row[7] else 0,
                    'total_iva': float(row[8]) if row[8] else 0,
                    'monto_total': float(row[9]) if row[9] else 0,
                    'estado': row[10],
                    'estado_id': row[11],
                    'nro_factura_original': row[12],
                    'id_factura_original': row[13],
                    'fecha_creacion': row[14],
                    'usuario_creacion': row[15],
                })
            
            return resultado
            
        except Exception as e:
            print(f"[ERROR] get_notas_credito: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_detalle_nc(self, id_nc: int) -> Optional[Dict[str, Any]]:
        """Retorna cabecera + ítems de una NC para el modal de detalle."""
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # ── Cabecera ──────────────────────────────────────────────────
            cur.execute('''
                SELECT
                    nc.id_nota_credito,
                    nc.nro_nota_credito,
                    p.ruc || ' - ' || p.razon_social AS proveedor,
                    TO_CHAR(nc.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                    nc.motivo,
                    nc.subtotal,
                    nc.total_iva,
                    nc.monto_total,
                    e.descripcion AS estado,
                    nc.estado_id,
                    cf.nro_factura AS nro_factura_original,
                    TO_CHAR(nc.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                    u.username AS usuario_creacion
                FROM compra_nota_credito nc
                INNER JOIN compra_fac cf ON cf.id = nc.id_factura_compra_original
                INNER JOIN proveedores p ON p.id_proveedor = cf.proveedor_id
                INNER JOIN estados e ON e.id = nc.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = nc.usuario_creacion_id
                WHERE nc.id_nota_credito = %s
            ''', (id_nc,))
            
            row = cur.fetchone()
            if not row:
                return None

            cabecera = {
                'id_nota_credito': row[0],
                'nro_nota_credito': row[1],
                'proveedor': row[2],
                'fecha_emision': row[3],
                'motivo': row[4],
                'subtotal': float(row[5]) if row[5] else 0,
                'total_iva': float(row[6]) if row[6] else 0,
                'monto_total': float(row[7]) if row[7] else 0,
                'estado': row[8],
                'estado_id': row[9],
                'nro_factura_original': row[10],
                'fecha_creacion': row[11],
                'usuario_creacion': row[12],
            }

            # ── Ítems ─────────────────────────────────────────────────────
            cur.execute('''
                SELECT
                    dnc.item_id,
                    i.descripcion,
                    dnc.cantidad_acreditada,
                    dnc.precio_unitario,
                    dnc.porcentaje_iva,
                    dnc.iva_linea,
                    dnc.total_linea
                FROM compra_detalle_nc dnc
                INNER JOIN items i ON i.codigo_item = dnc.item_id
                WHERE dnc.id_nota_credito = %s
                ORDER BY dnc.id_nota_credito
            ''', (id_nc,))
            
            items = []
            for r in cur.fetchall():
                items.append({
                    'item_id': r[0],
                    'descripcion': r[1],
                    'cantidad': float(r[2]) if r[2] else 0,  # Alias para frontend
                    'cantidad_acreditada': float(r[2]) if r[2] else 0,
                    'precio_unitario': float(r[3]) if r[3] else 0,
                    'porcentaje_iva': float(r[4]) if r[4] else 0,
                    'iva_linea': float(r[5]) if r[5] else 0,
                    'total_linea': float(r[6]) if r[6] else 0,
                })

            return {'cabecera': cabecera, 'items': items}

        except Exception as e:
            print(f"[ERROR] get_detalle_nc: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # ══════════════════════════════════════════════════════════════════════
    # NOTAS DE DÉBITO - LISTADO Y DETALLE
    # ══════════════════════════════════════════════════════════════════════

    def get_notas_debito(self, proveedor_id: Optional[int] = None,
                         estado_id: Optional[int] = None,
                         fecha_desde: Optional[str] = None,
                         fecha_hasta: Optional[str] = None) -> List[Dict[str, Any]]:
        """Listado de Notas de Débito con filtros opcionales."""
        
        filtros = []
        params = []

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
                p.ruc || ' - ' || p.razon_social AS proveedor,
                p.id_proveedor,
                TO_CHAR(nd.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                nd.fecha_emision AS fecha_emision_iso,
                nd.motivo,
                nd.subtotal,
                nd.total_iva,
                nd.monto_total,
                e.descripcion AS estado,
                nd.estado_id,
                cf.nro_factura AS nro_factura_original,
                nd.id_factura_compra_original,
                TO_CHAR(nd.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                u.username AS usuario_creacion
            FROM compra_nota_debito nd
            INNER JOIN compra_fac cf ON cf.id = nd.id_factura_compra_original
            INNER JOIN proveedores p ON p.id_proveedor = cf.proveedor_id
            INNER JOIN estados e ON e.id = nd.estado_id
            LEFT JOIN usuarios u ON u.id_usuario = nd.usuario_creacion_id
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
                    'id_nota_debito': row[0],
                    'nro_nota_debito': row[1],
                    'proveedor': row[2],
                    'id_proveedor': row[3],
                    'fecha_emision': row[4],
                    'fecha_emision_iso': str(row[5]) if row[5] else row[4],
                    'motivo': row[6],
                    'subtotal': float(row[7]) if row[7] else 0,
                    'total_iva': float(row[8]) if row[8] else 0,
                    'monto_total': float(row[9]) if row[9] else 0,
                    'estado': row[10],
                    'estado_id': row[11],
                    'nro_factura_original': row[12],
                    'id_factura_original': row[13],
                    'fecha_creacion': row[14],
                    'usuario_creacion': row[15],
                })
            
            return resultado
            
        except Exception as e:
            print(f"[ERROR] get_notas_debito: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_detalle_nd(self, id_nd: int) -> Optional[Dict[str, Any]]:
        """Retorna cabecera + ítems de una ND para el modal de detalle."""
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # ── Cabecera ──────────────────────────────────────────────────
            cur.execute('''
                SELECT
                    nd.id_nota_debito,
                    nd.nro_nota_debito,
                    p.ruc || ' - ' || p.razon_social AS proveedor,
                    TO_CHAR(nd.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                    nd.motivo,
                    nd.subtotal,
                    nd.total_iva,
                    nd.monto_total,
                    e.descripcion AS estado,
                    nd.estado_id,
                    cf.nro_factura AS nro_factura_original,
                    TO_CHAR(nd.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                    u.username AS usuario_creacion
                FROM compra_nota_debito nd
                INNER JOIN compra_fac cf ON cf.id = nd.id_factura_compra_original
                INNER JOIN proveedores p ON p.id_proveedor = cf.proveedor_id
                INNER JOIN estados e ON e.id = nd.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = nd.usuario_creacion_id
                WHERE nd.id_nota_debito = %s
            ''', (id_nd,))
            
            row = cur.fetchone()
            if not row:
                return None

            cabecera = {
                'id_nota_debito': row[0],
                'nro_nota_debito': row[1],
                'proveedor': row[2],
                'fecha_emision': row[3],
                'motivo': row[4],
                'subtotal': float(row[5]) if row[5] else 0,
                'total_iva': float(row[6]) if row[6] else 0,
                'monto_total': float(row[7]) if row[7] else 0,
                'estado': row[8],
                'estado_id': row[9],
                'nro_factura_original': row[10],
                'fecha_creacion': row[11],
                'usuario_creacion': row[12],
            }

            # ── Ítems ─────────────────────────────────────────────────────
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
                FROM compra_detalle_nd dnd
                INNER JOIN items i ON i.codigo_item = dnd.item_id
                WHERE dnd.id_nota_debito = %s
                ORDER BY dnd.id_nota_debito
            ''', (id_nd,))
            
            items = []
            for r in cur.fetchall():
                items.append({
                    'item_id': r[0],
                    'descripcion': r[1],
                    'cantidad': 1,  # Alias para frontend (ND no tiene cantidad física)
                    'monto_debitado': float(r[2]) if r[2] else 0,
                    'subtotal_linea': float(r[3]) if r[3] else 0,
                    'precio_unitario': float(r[3]) if r[3] else 0,  # Alias
                    'iva_linea': float(r[4]) if r[4] else 0,
                    'total_linea': float(r[5]) if r[5] else 0,
                    'porcentaje_iva': float(r[6]) if r[6] else 0,
                    'concepto': r[7] or '',
                })

            return {'cabecera': cabecera, 'items': items}

        except Exception as e:
            print(f"[ERROR] get_detalle_nd: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # ══════════════════════════════════════════════════════════════════════
    # ANULACIÓN
    # ══════════════════════════════════════════════════════════════════════

    def anular_nota_credito(self, id_nc: int, motivo_anulacion: str, 
                           id_usuario: int) -> Dict[str, Any]:
        """
        Anula una NC y revierte TODOS sus efectos (SET Paraguay):
          1. Valida que exista y no esté ya anulada
          2. Revierte stock (suma de vuelta las cantidades descontadas)
          3. Anula cuentas_a_pagar
          4. Anula libro_compras
          5. Cambia estado_id = 14 en compra_nota_credito
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            con.autocommit = False

            # ── 1. VERIFICAR NC ───────────────────────────────────────────
            cur.execute('''
                SELECT nc.id_nota_credito, nc.estado_id, nc.nro_nota_credito,
                       nc.id_factura_compra_original, e.descripcion
                FROM compra_nota_credito nc
                INNER JOIN estados e ON e.id = nc.estado_id
                WHERE nc.id_nota_credito = %s
            ''', (id_nc,))
            
            nc_info = cur.fetchone()

            if not nc_info:
                return {'success': False, 'message': 'Nota de crédito no encontrada'}

            estado_id = nc_info[1]
            nro_nc = nc_info[2]
            id_fac_orig = nc_info[3]

            if estado_id == self.ESTADO_ANULADO:
                return {
                    'success': False,
                    'message': f'La nota de crédito {nro_nc} ya se encuentra anulada'
                }

            # ── 2. OBTENER DETALLES ───────────────────────────────────────
            cur.execute('''
                SELECT dnc.item_id, dnc.cantidad_acreditada,
                       dnc.id_detalle_fc_original,
                       i.requiere_lote, i.descripcion
                FROM compra_detalle_nc dnc
                INNER JOIN items i ON i.codigo_item = dnc.item_id
                WHERE dnc.id_nota_credito = %s
            ''', (id_nc,))
            
            detalles = cur.fetchall()

            if not detalles:
                raise Exception(f"No se encontraron detalles para la NC {nro_nc}")

            # ── 3. REVERTIR STOCK ─────────────────────────────────────────
            for det in detalles:
                item_id = det[0]
                cant_devolver = float(det[1])
                id_detalle_fc = det[2]
                requiere_lote = det[3]
                desc_item = det[4]

                if requiere_lote:
                    cur.execute(
                        "SELECT lote FROM compra_detalle_fac WHERE id = %s",
                        (id_detalle_fc,)
                    )
                    lote_row = cur.fetchone()
                    lote = lote_row[0] if lote_row else None

                    if lote:
                        cur.execute('''
                            SELECT id FROM stock_lote_deposito
                            WHERE items_codigo = %s
                            AND lote = %s
                            AND compra_fac_id = %s
                            ORDER BY fecha_vencimiento ASC NULLS LAST,
                                     fecha_compra ASC
                            LIMIT 1
                        ''', (item_id, lote, id_fac_orig))
                    else:
                        cur.execute('''
                            SELECT id FROM stock_lote_deposito
                            WHERE items_codigo = %s
                            AND compra_fac_id = %s
                            ORDER BY fecha_compra ASC
                            LIMIT 1
                        ''', (item_id, id_fac_orig))
                else:
                    cur.execute('''
                        SELECT id FROM stock_lote_deposito
                        WHERE items_codigo = %s
                        AND compra_fac_id = %s
                        ORDER BY fecha_compra ASC
                        LIMIT 1
                    ''', (item_id, id_fac_orig))

                stock_rec = cur.fetchone()
                if not stock_rec:
                    raise Exception(
                        f"No se encontró registro de stock para el ítem "
                        f"'{desc_item}' (ID: {item_id}) en la factura {id_fac_orig}"
                    )

                cur.execute('''
                    UPDATE stock_lote_deposito
                    SET cantidad = cantidad + %s
                    WHERE id = %s
                ''', (round(cant_devolver, 2), stock_rec[0]))

                if cur.rowcount == 0:
                    raise Exception(
                        f"No se pudo revertir el stock para el ítem '{desc_item}'"
                    )

            # ── 4. ANULAR CUENTAS A PAGAR ─────────────────────────────────
            cur.execute('''
                UPDATE cuentas_a_pagar
                SET estado = 'ANULADO'
                WHERE nota_credito_id = %s
            ''', (id_nc,))

            # ── 5. ANULAR LIBRO DE COMPRAS ────────────────────────────────
            cur.execute('''
                UPDATE libro_compras
                SET estado = 'ANULADO'
                WHERE compra_nc_id = %s
            ''', (id_nc,))

            # ── 6. CAMBIAR ESTADO NC ──────────────────────────────────────
            cur.execute('''
                UPDATE compra_nota_credito
                SET estado_id = %s,
                    motivo = motivo || ' | ANULADO: ' || %s
                WHERE id_nota_credito = %s
            ''', (self.ESTADO_ANULADO, motivo_anulacion, id_nc))

            con.commit()
            
            return {
                'success': True,
                'message': f'Nota de crédito {nro_nc} anulada correctamente',
                'nro_nota_credito': nro_nc
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"[ERROR] anular_nota_credito: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error al anular: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def anular_nota_debito(self, id_nd: int, motivo_anulacion: str,
                          id_usuario: int) -> Dict[str, Any]:
        """
        Anula una ND y revierte sus efectos contables:
        1. Valida que exista y no esté ya anulada
        2. Anula cuentas_a_pagar → estado = 'ANULADO'
        3. Anula libro_compras → estado = 'ANULADO'
        4. Cambia estado_id = 14 en compra_nota_debito
        ⚠️ NO afecta stock (la ND nunca lo modificó)
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            con.autocommit = False

            # ── 1. VERIFICAR ND ───────────────────────────────────────────
            cur.execute('''
                SELECT nd.id_nota_debito, nd.estado_id, nd.nro_nota_debito,
                       nd.id_factura_compra_original, e.descripcion AS estado_desc
                FROM compra_nota_debito nd
                INNER JOIN estados e ON e.id = nd.estado_id
                WHERE nd.id_nota_debito = %s
            ''', (id_nd,))

            nd_info = cur.fetchone()

            if not nd_info:
                return {'success': False, 'message': 'Nota de débito no encontrada'}

            estado_id = nd_info[1]
            nro_nd = nd_info[2]

            if estado_id == self.ESTADO_ANULADO:
                return {
                    'success': False,
                    'message': f'La nota de débito {nro_nd} ya se encuentra anulada'
                }

            # ── 2. ANULAR CUENTAS A PAGAR ─────────────────────────────────
            cur.execute('''
                UPDATE cuentas_a_pagar
                SET estado = 'ANULADO'
                WHERE nota_debito_id = %s
            ''', (id_nd,))

            # ── 3. ANULAR LIBRO DE COMPRAS ────────────────────────────────
            cur.execute('''
                UPDATE libro_compras
                SET estado = 'ANULADO'
                WHERE compra_nd_id = %s
            ''', (id_nd,))

            # ── 4. CAMBIAR ESTADO ND → 14 (Anulado) ──────────────────────
            cur.execute('''
                UPDATE compra_nota_debito
                SET estado_id = %s,
                    motivo = motivo || ' | ANULADO: ' || %s
                WHERE id_nota_debito = %s
            ''', (self.ESTADO_ANULADO, motivo_anulacion, id_nd))

            con.commit()

            return {
                'success': True,
                'message': f'Nota de débito {nro_nd} anulada correctamente',
                'nro_nota_debito': nro_nd
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"[ERROR] anular_nota_debito: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error al anular: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # ══════════════════════════════════════════════════════════════════════
    # UTILIDADES
    # ══════════════════════════════════════════════════════════════════════

    def get_proveedores_con_notas(self) -> List[Dict[str, Any]]:
        """
        Retorna proveedores que tienen al menos una NC o ND registrada.
        Lista unificada sin duplicados.
        """
        query = '''
            SELECT DISTINCT
                p.id_proveedor AS id,
                p.ruc || ' - ' || p.razon_social AS nombre
            FROM proveedores p
            WHERE EXISTS (
                SELECT 1 FROM compra_nota_credito nc
                INNER JOIN compra_fac cf ON cf.id = nc.id_factura_compra_original
                WHERE cf.proveedor_id = p.id_proveedor
            )
            OR EXISTS (
                SELECT 1 FROM compra_nota_debito nd
                INNER JOIN compra_fac cf ON cf.id = nd.id_factura_compra_original
                WHERE cf.proveedor_id = p.id_proveedor
            )
            ORDER BY nombre
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            
            return [{'id': r[0], 'nombre': r[1]} for r in rows]
            
        except Exception as e:
            print(f"[ERROR] get_proveedores_con_notas: {e}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_estadisticas_notas(self, fecha_desde: Optional[str] = None,
                               fecha_hasta: Optional[str] = None) -> Dict[str, Any]:
        """
        Retorna estadísticas de NC y ND en un período.
        Útil para dashboards o reportes.
        """
        params = []
        filtro_fecha = ""
        
        if fecha_desde and fecha_hasta:
            filtro_fecha = "AND fecha_emision BETWEEN %s AND %s"
            params = [fecha_desde, fecha_hasta]

        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # Estadísticas NC
            cur.execute(f'''
                SELECT
                    COUNT(*) AS total,
                    COUNT(CASE WHEN estado_id = %s THEN 1 END) AS vigentes,
                    COUNT(CASE WHEN estado_id = %s THEN 1 END) AS anuladas,
                    COALESCE(SUM(CASE WHEN estado_id = %s THEN monto_total ELSE 0 END), 0) AS monto_vigente
                FROM compra_nota_credito
                WHERE 1=1 {filtro_fecha}
            ''', [self.ESTADO_INICIAL, self.ESTADO_ANULADO, self.ESTADO_INICIAL] + params)
            
            nc_stats = cur.fetchone()

            # Estadísticas ND
            cur.execute(f'''
                SELECT
                    COUNT(*) AS total,
                    COUNT(CASE WHEN estado_id = %s THEN 1 END) AS vigentes,
                    COUNT(CASE WHEN estado_id = %s THEN 1 END) AS anuladas,
                    COALESCE(SUM(CASE WHEN estado_id = %s THEN monto_total ELSE 0 END), 0) AS monto_vigente
                FROM compra_nota_debito
                WHERE 1=1 {filtro_fecha}
            ''', [self.ESTADO_INICIAL, self.ESTADO_ANULADO, self.ESTADO_INICIAL] + params)
            
            nd_stats = cur.fetchone()

            return {
                'notas_credito': {
                    'total': nc_stats[0],
                    'vigentes': nc_stats[1],
                    'anuladas': nc_stats[2],
                    'monto_vigente': float(nc_stats[3]) if nc_stats[3] else 0
                },
                'notas_debito': {
                    'total': nd_stats[0],
                    'vigentes': nd_stats[1],
                    'anuladas': nd_stats[2],
                    'monto_vigente': float(nd_stats[3]) if nd_stats[3] else 0
                }
            }

        except Exception as e:
            print(f"[ERROR] get_estadisticas_notas: {e}")
            return {
                'notas_credito': {'total': 0, 'vigentes': 0, 'anuladas': 0, 'monto_vigente': 0},
                'notas_debito': {'total': 0, 'vigentes': 0, 'anuladas': 0, 'monto_vigente': 0}
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()



    def get_notas_credito_reporte(self, proveedor_id: Optional[int] = None,
                        estado_id: Optional[int] = None,
                        fecha_desde: Optional[str] = None,
                        fecha_hasta: Optional[str] = None) -> List[Dict[str, Any]]:
        """Listado de Notas de Crédito con filtros opcionales."""

        filtros = []
        params = []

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
                p.ruc || ' - ' || p.razon_social AS proveedor,
                p.id_proveedor,
                TO_CHAR(nc.fecha_emision, 'DD/MM/YYYY') AS fecha_emision,
                nc.fecha_emision AS fecha_emision_iso,
                nc.motivo,
                nc.subtotal,
                nc.total_iva,
                nc.monto_total,
                e.descripcion AS estado,
                nc.estado_id,
                cf.nro_factura AS nro_factura_original,
                nc.id_factura_compra_original,
                TO_CHAR(nc.fecha_creacion, 'DD/MM/YYYY HH24:MI') AS fecha_creacion,
                u.username AS usuario_creacion
            FROM compra_nota_credito nc
            INNER JOIN compra_fac cf ON cf.id = nc.id_factura_compra_original
            INNER JOIN proveedores p ON p.id_proveedor = cf.proveedor_id
            INNER JOIN estados e ON e.id = nc.estado_id
            LEFT JOIN usuarios u ON u.id_usuario = nc.usuario_creacion_id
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
                    'id_nota_credito': row[0],
                    'nro_nota_credito': row[1],
                    'proveedor': row[2],
                    'id_proveedor': row[3],
                    'fecha_emision': row[4],
                    'fecha_emision_iso': str(row[5]) if row[5] else row[4],
                    'motivo': row[6],
                    'subtotal': float(row[7]) if row[7] else 0,
                    'total_iva': float(row[8]) if row[8] else 0,
                    'monto_total': float(row[9]) if row[9] else 0,
                    'estado': row[10],
                    'estado_id': row[11],
                    'nro_factura_original': row[12],
                    'id_factura_original': row[13],
                    'fecha_creacion': row[14],
                    'usuario_creacion': row[15],
                })

            return resultado

        except Exception as e:
            print(f"[ERROR] get_notas_credito: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    