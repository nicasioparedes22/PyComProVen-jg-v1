from app.conexion.Conexion import Conexion
import psycopg2
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date


class PedidoProveedorDAO:
    PREFIJO_PEDIDO = "PED-EXT"
    SEQ_PEDIDO_PROVEEDOR = "pedido_proveedor_nro_seq"

    def _obtener_siguiente_nro_pedido(self, cur):
        cur.execute(f"SELECT nextval('{self.SEQ_PEDIDO_PROVEEDOR}')")
        row = cur.fetchone()
        return int(row[0])

    def get_pedidos_proveedor_sin_presupuesto(self):
        diccionario_pedidos = []
        sql_pedido_cabecera = """
            SELECT
                a.id_pedido_compra,
                a.fecha_entrega_plazo_pedido,
                a.estado_id,
                h.descripcion AS estado_pedido,
                a.solicitud_pedidos_internos_id,
                spi.nro_solicitud,
                a.proveedor_id,
                a.nro_pedido,
                a.sucursal_id,
                d.nombre_sucursal,
                b.ruc,
                b.razon_social,
                a.creacion_fecha AS fecha_alta
            FROM pedido_compras_proveedores a
            JOIN proveedores b ON a.proveedor_id = b.id_proveedor
            JOIN sucursales d ON a.sucursal_id = d.id_sucursal
            JOIN usuarios e ON a.creador_usuario_id = e.id_usuario
            JOIN funcionarios f ON e.funcionario_id = f.id
            JOIN personas g ON g.id_persona = f.persona_id
            JOIN estados h ON a.estado_id = h.id
            LEFT JOIN solicitud_pedidos_internos spi
                ON a.solicitud_pedidos_internos_id = spi.id_solicitud
            WHERE a.estado_id != 8
            ORDER BY a.id_pedido_compra DESC
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_pedido_cabecera)
            pedidos = cur.fetchall()
            if not pedidos:
                return []

            for pedido in pedidos:
                nombre_sucursal = pedido[9] or ""
                nro_pedido_num = int(pedido[7]) if pedido[7] is not None else 0

                diccionario_pedido = {
                    'id_pedido_compra': pedido[0],
                    'fecha_entrega_plazo_pedido': to_iso_date(pedido[1]),
                    'estado_id': pedido[2],
                    'estado_pedido': pedido[3],
                    'solicitud_pedidos_internos_id': pedido[4],
                    'nro_solicitud': pedido[5],
                    'proveedor_id': pedido[6],
                    'nro_pedido': f"{nombre_sucursal.upper()} - {self.PREFIJO_PEDIDO}-{nro_pedido_num:06d}",
                    'sucursal_id': pedido[8],
                    'nombre_sucursal': nombre_sucursal,
                    'ruc': pedido[10],
                    'razon_social': pedido[11],
                    'fecha_alta': to_iso_date(pedido[12])
                }
                diccionario_pedidos.append(diccionario_pedido)

        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_pedidos = []
        finally:
            cur.close()
            con.close()

        return diccionario_pedidos

    def get_pedidos_proveedor(self):
        diccionario_pedidos = []

        sql_pedido_cabecera = """
            SELECT
                a.id_pedido_compra,
                a.fecha_entrega_plazo_pedido,
                a.estado_id,
                h.descripcion AS estado_pedido,
                a.solicitud_pedidos_internos_id,
                spi.nro_solicitud,
                a.proveedor_id,
                a.nro_pedido,
                a.sucursal_id,
                d.nombre_sucursal,
                b.ruc,
                b.razon_social,
                a.creacion_fecha AS fecha_alta
            FROM pedido_compras_proveedores a
            JOIN proveedores b ON a.proveedor_id = b.id_proveedor
            JOIN sucursales d ON a.sucursal_id = d.id_sucursal
            JOIN usuarios e ON a.creador_usuario_id = e.id_usuario
            JOIN funcionarios f ON e.funcionario_id = f.id
            JOIN personas g ON g.id_persona = f.persona_id
            JOIN estados h ON a.estado_id = h.id
            LEFT JOIN solicitud_pedidos_internos spi
                ON a.solicitud_pedidos_internos_id = spi.id_solicitud
            ORDER BY a.creacion_fecha ASC
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_pedido_cabecera)
            pedidos = cur.fetchall()
            if not pedidos:
                return []

            for pedido in pedidos:
                nombre_sucursal = pedido[9] or ""
                nro_pedido_num = int(pedido[7]) if pedido[7] is not None else 0

                diccionario_pedido = {
                    'id_pedido_compra': pedido[0],
                    'fecha_entrega_plazo_pedido': to_iso_date(pedido[1]),
                    'estado_id': pedido[2],
                    'estado_pedido': pedido[3],
                    'solicitud_pedidos_internos_id': pedido[4],
                    'nro_solicitud': pedido[5],
                    'proveedor_id': pedido[6],
                    'nro_pedido': f"{nombre_sucursal.upper()} - {self.PREFIJO_PEDIDO}-{nro_pedido_num:06d}",
                    'sucursal_id': pedido[8],
                    'nombre_sucursal': nombre_sucursal,
                    'ruc': pedido[10],
                    'razon_social': pedido[11],
                    'fecha_alta': to_iso_date(pedido[12])
                }
                diccionario_pedidos.append(diccionario_pedido)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_pedidos = []
        finally:
            cur.close()
            con.close()

        return diccionario_pedidos

    def insertar_pedido_proveedor(
        self,
        sucursal_id,
        id_solicitud,
        id_proveedor,
        id_usuario,
        id_estado,
        fecha_entrega,
        detalle,
        username_creado,
        sucursal
    ):
        sql_insert_cab = """
            INSERT INTO public.pedido_compras_proveedores (
                solicitud_pedidos_internos_id,
                fecha_entrega_plazo_pedido,
                creador_usuario_id,
                creacion_fecha,
                creacion_hora,
                proveedor_id,
                sucursal_id,
                nro_pedido,
                estado_id,
                creador_username
            )
            VALUES (
                %s, %s, %s, CURRENT_DATE, CURRENT_TIME, %s, %s, %s, %s, %s
            )
            RETURNING id_pedido_compra;
        """

        sql_insert_detalle = """
            INSERT INTO public.detalle_pedido_de_compras
                (pedido_compra_id, codigo_item, cantidad)
            VALUES (%s, %s, %s);
        """

        sql_update_pedido_interno = """
            UPDATE solicitud_pedidos_internos
            SET id_estado = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME,
                modificacion_usuario = %s
            WHERE id_solicitud = %s;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            nro_actual = self._obtener_siguiente_nro_pedido(cur)

            cur.execute(
                sql_insert_cab,
                (
                    id_solicitud,
                    fecha_entrega,
                    id_usuario,
                    id_proveedor,
                    sucursal_id,
                    nro_actual,
                    id_estado,
                    username_creado
                )
            )

            id_pedido = cur.fetchone()[0]

            for item in detalle:
                cur.execute(
                    sql_insert_detalle,
                    (id_pedido, item['id_insumo'], item['cantidad'])
                )

            if id_solicitud:
                cur.execute(sql_update_pedido_interno, (8, id_usuario, id_solicitud))

            con.commit()
            return {
                "status": "ok",
                "msg": f"Pedido a Proveedor. Nro: {sucursal.upper()} - {self.PREFIJO_PEDIDO}-{nro_actual:06d}"
            }

        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al insertar pedido proveedor: {e}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error de integridad al aprobar: {e.pgerror or str(e)}"
            }

        except Exception as e:
            con.rollback()
            print(f"Error al insertar pedido proveedor: {e}")
            return {
                "status": "error",
                "type": "sistema",
                "msg": f"Ocurrió un error inesperado: {str(e)}"
            }
        finally:
            cur.close()
            con.close()

    def validar_duplicados(self, proveedor_id, fecha_entrega, detalle, id_pedido):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        repetidos = []
        try:
            for item in detalle:
                codigo = item['id_insumo']
                if id_pedido and id_pedido > 0:
                    cur.execute("""
                        SELECT EXISTS(
                            SELECT 1
                            FROM detalle_pedido_de_compras d
                            JOIN pedido_compras_proveedores p
                              ON d.pedido_compra_id = p.id_pedido_compra
                            WHERE p.proveedor_id = %s
                              AND p.fecha_entrega_plazo_pedido = %s
                              AND d.codigo_item = %s
                              AND p.id_pedido_compra != %s
                              AND p.estado_id != 4
                        );
                    """, (proveedor_id, fecha_entrega, codigo, id_pedido))
                else:
                    cur.execute("""
                        SELECT EXISTS(
                            SELECT 1
                            FROM detalle_pedido_de_compras d
                            JOIN pedido_compras_proveedores p
                              ON d.pedido_compra_id = p.id_pedido_compra
                            WHERE p.proveedor_id = %s
                              AND p.fecha_entrega_plazo_pedido = %s
                              AND d.codigo_item = %s
                        );
                    """, (proveedor_id, fecha_entrega, codigo))

                if cur.fetchone()[0]:
                    repetidos.append(codigo)

            return repetidos
        finally:
            cur.close()
            con.close()

    def validar_pedido_interno_duplicado(self, proveedor_id, id_solicitud, fecha_entrega, id_pedido):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            if id_pedido and id_pedido > 0:
                cur.execute("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM pedido_compras_proveedores
                        WHERE proveedor_id = %s
                          AND solicitud_pedidos_internos_id = %s
                          AND fecha_entrega_plazo_pedido = %s
                          AND id_pedido_compra != %s
                          AND estado_id != 4
                    );
                """, (proveedor_id, id_solicitud, fecha_entrega, id_pedido))
            else:
                cur.execute("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM pedido_compras_proveedores
                        WHERE proveedor_id = %s
                          AND solicitud_pedidos_internos_id = %s
                          AND fecha_entrega_plazo_pedido = %s
                    );
                """, (proveedor_id, id_solicitud, fecha_entrega))

            (existe,) = cur.fetchone()
            return existe
        finally:
            cur.close()
            con.close()

    def validar_todo_duplicado(self, proveedor_id, id_solicitud, fecha_entrega, detalle, id_pedido=None):
        cabecera = self.validar_pedido_interno_duplicado(
            proveedor_id, id_solicitud, fecha_entrega, id_pedido
        )
        items = self.validar_duplicados(
            proveedor_id, fecha_entrega, detalle, id_pedido
        )
        return {'cabecera': cabecera, 'items': items}

    def get_pedido_proveedor_completo_by_id(self, id_pedido_proveedor):
        sql = """
            SELECT
                a.id_pedido_compra,
                a.fecha_entrega_plazo_pedido,
                a.estado_id,
                h.descripcion AS estado_pedido,
                a.solicitud_pedidos_internos_id,
                spi.nro_solicitud,
                a.proveedor_id,
                b.id_proveedor,
                a.nro_pedido,
                a.sucursal_id,
                d.nombre_sucursal,
                b.ruc,
                b.razon_social,
                a.creacion_fecha AS fecha_alta,
                i.codigo_item,
                i.descripcion,
                um.abreviatura AS unidad_medida,
                m.descripcion AS marca,
                dpdc.cantidad,
                i2.descripcion AS impuesto_descripcion,
                i2.porcentaje AS por,
                i2.divisor_incluido,
                spi.id_solicitud,
                i.id_unidad_medida,
                i.id_impuesto
            FROM pedido_compras_proveedores a
            JOIN detalle_pedido_de_compras dpdc
              ON dpdc.pedido_compra_id = a.id_pedido_compra
            JOIN items i
              ON i.codigo_item = dpdc.codigo_item
            JOIN impuestos i2
              ON i.id_impuesto = i2.id
            JOIN unidad_medida um
              ON um.id = i.id_unidad_medida
            JOIN marcas m
              ON m.id = i.id_marca
            JOIN proveedores b
              ON a.proveedor_id = b.id_proveedor
            JOIN sucursales d
              ON a.sucursal_id = d.id_sucursal
            JOIN usuarios e
              ON a.creador_usuario_id = e.id_usuario
            JOIN funcionarios f
              ON e.funcionario_id = f.id
            JOIN personas g
              ON g.id_persona = f.persona_id
            JOIN estados h
              ON a.estado_id = h.id
            LEFT JOIN solicitud_pedidos_internos spi
              ON a.solicitud_pedidos_internos_id = spi.id_solicitud
            WHERE a.id_pedido_compra = %s
            ORDER BY a.id_pedido_compra DESC
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_pedido_proveedor,))
            rows = cur.fetchall()
            if not rows:
                return None

            first = rows[0]
            nombre_sucursal = first[10] or ""
            nro_pedido_num = int(first[8]) if first[8] is not None else 0

            pedido = {
                'id_pedido_compra': first[0],
                'fecha_entrega_plazo_pedido': to_iso_date(first[1]),
                'estado_id': first[2],
                'estado_pedido': first[3],
                'solicitud_pedidos_internos_id': first[4],
                'nro_solicitud': first[5],
                'proveedor_id': first[6],
                'id_proveedor': first[7],
                'nro_pedido': f"{nombre_sucursal.upper()} - {self.PREFIJO_PEDIDO}-{nro_pedido_num:06d}",
                'sucursal_id': first[9],
                'nombre_sucursal': nombre_sucursal,
                'ruc': first[11],
                'razon_social': first[12],
                'fecha_alta': to_iso_date(first[13]),
                'id_solicitud': first[22],
                'detalle': []
            }

            for row in rows:
                detalle = {
                    'codigo_item': row[14],
                    'descripcion': row[15],
                    'unidad_medida': row[16],
                    'marca': row[17],
                    'cantidad': float(row[18]),
                    'impuesto_descripcion': row[19],
                    'porcentaje': float(row[20]),
                    'divisor_incluido': float(row[21]),
                    'id_unidad_medida': row[23],
                    'id_impuesto': row[24]
                }
                pedido['detalle'].append(detalle)

            return pedido

        except psycopg2.Error as e:
            print(f"Error al obtener el pedido completo de proveedor: {e}")
            return None
        finally:
            cur.close()
            con.close()

    def editar_pedido_proveedor(
        self,
        id_pedido,
        sucursal_id,
        id_solicitud,
        id_proveedor,
        id_usuario,
        id_estado,
        fecha_entrega,
        detalle,
        username_creado,
        sucursal
    ):
        sql_update_cab = """
            UPDATE public.pedido_compras_proveedores
            SET solicitud_pedidos_internos_id = %s,
                fecha_entrega_plazo_pedido = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME,
                modificacion_usuario_id = %s,
                proveedor_id = %s,
                sucursal_id = %s,
                estado_id = %s,
                modificacion_username = %s
            WHERE id_pedido_compra = %s
            RETURNING nro_pedido;
        """

        sql_delete_detalle = """
            DELETE FROM public.detalle_pedido_de_compras
            WHERE pedido_compra_id = %s;
        """

        sql_insert_detalle = """
            INSERT INTO public.detalle_pedido_de_compras
                (pedido_compra_id, codigo_item, cantidad)
            VALUES (%s, %s, %s);
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(
                sql_update_cab,
                (
                    id_solicitud,
                    fecha_entrega,
                    id_usuario,
                    id_proveedor,
                    sucursal_id,
                    id_estado,
                    username_creado,
                    id_pedido
                )
            )

            row = cur.fetchone()
            if not row:
                raise Exception("No se pudo obtener el número del pedido editado.")

            nro_pedido = int(row[0]) if row[0] is not None else 0

            cur.execute(sql_delete_detalle, (id_pedido,))

            for item in detalle:
                cur.execute(
                    sql_insert_detalle,
                    (id_pedido, item['id_insumo'], item['cantidad'])
                )

            con.commit()
            return {
                "status": "ok",
                "msg": f"Pedido a Proveedor editado. Nro: {sucursal.upper()} - {self.PREFIJO_PEDIDO}-{nro_pedido:06d}"
            }

        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al modificar pedido proveedor: {e}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error de integridad al editar: {e.pgerror or str(e)}"
            }
        except Exception as e:
            con.rollback()
            print(f"Error al modificar pedido proveedor: {e}")
            return {
                "status": "error",
                "type": "sistema",
                "msg": f"Ocurrió un error inesperado: {str(e)}"
            }
        finally:
            cur.close()
            con.close()

    def anular_pedido_proveedor(self, id_pedido, id_usuario, username_logeado):
        sql_update_pedido = """
            UPDATE public.pedido_compras_proveedores
            SET estado_id = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME,
                modificacion_usuario_id = %s,
                modificacion_username = %s
            WHERE id_pedido_compra = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_update_pedido, (4, id_usuario, username_logeado, id_pedido))
            con.commit()
            return {
                "status": "ok",
                "msg": "Pedido anulado correctamente."
            }
        except psycopg2.Error as e:
            con.rollback()
            print(f"Error al anular el pedido proveedor: {e}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error al anular el pedido: {e.pgerror or str(e)}"
            }
        finally:
            cur.close()
            con.close()

    def actualizar_estado_pedido(self, id_pedido, id_estado):
        sql_update_estado = """
            UPDATE public.pedido_compras_proveedores
            SET estado_id = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME
            WHERE id_pedido_compra = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_update_estado, (id_estado, id_pedido))
            con.commit()
            return {
                "status": "ok",
                "msg": "Estado del pedido actualizado correctamente."
            }
        except psycopg2.Error as e:
            con.rollback()
            print(f"Error al actualizar el estado del pedido: {e}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error al actualizar el estado del pedido: {e.pgerror or str(e)}"
            }
        finally:
            cur.close()
            con.close()