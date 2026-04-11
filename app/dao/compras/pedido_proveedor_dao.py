from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date

class PedidoProveedorDAO:
    def get_pedidos_proveedor_sin_presupuesto(self):
        diccionario_pedidos = []
        sqlPedidoCabecera = """ 
                select 
                    a.id_pedido_compra,
                    a.fecha_entrega_plazo_pedido ,
                    a.estado_id,
                    h.descripcion as estado_pedido,
                    a.solicitud_pedidos_internos_id,
                    spi.nro_solicitud,
                    a.proveedor_id,
                    a.nro_pedido,
                    a.documento_id,
                    c.tipo_documen ,
                    a.sucursal_id,
                    d.nombre_sucursal,
                    b.ruc ,
                    b.razon_social ,
                    a.creacion_fecha as fecha_alta
                    from pedido_compras_proveedores a 
                        join  proveedores b on a.proveedor_id = b.id_proveedor 
                        join tipo_documento c on a.documento_id = c.id_tipo_documento
                        join sucursales d on a.sucursal_id = d.id_sucursal
                        join usuarios e on a.creador_usuario_id = e.id_usuario 
                        join funcionarios f on e.funcionario_id = f.id 
                        join personas g on g.id_persona = f.persona_id 
                        join estados h on a.estado_id = h.id 
                        left join solicitud_pedidos_internos spi 
                        on a.solicitud_pedidos_internos_id = spi.id_solicitud 
                        where a.estado_id != 8
                        order by id_pedido_compra desc
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlPedidoCabecera)
            pedidos = cur.fetchall()
            if not pedidos:
                return []
            for pedido in pedidos:
                diccionario_pedido = {
                    'id_pedido_compra': pedido[0],
                    'fecha_entrega_plazo_pedido': to_iso_date(pedido[1]),
                    'estado_id': pedido[2],
                    'estado_pedido': pedido[3],
                    'solicitud_pedidos_internos_id': pedido[4],
                    'nro_solicitud': pedido[5],
                    'proveedor_id': pedido[6],
                    'nro_pedido': f"{pedido[11].upper()} - {pedido[9]}-{int(pedido[7]):06d}",
                    'documento_id': pedido[8],
                    'tipo_documen': pedido[9],
                    'sucursal_id': pedido[10],
                    'nombre_sucursal': pedido[11],
                    'ruc': pedido[12],
                    'razon_social': pedido[13],
                    'fecha_alta': to_iso_date(pedido[14])
                }
                diccionario_pedidos.append(diccionario_pedido)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_pedidos =[]
        finally:
            cur.close()
            con.close()
        return diccionario_pedidos
  
    def get_pedidos_proveedor(self):
        diccionario_pedidos = []
        sqlPedidoCabecera = """ select 
	a.id_pedido_compra,
	a.fecha_entrega_plazo_pedido ,
	a.estado_id,
	h.descripcion as estado_pedido,
	a.solicitud_pedidos_internos_id,
	spi.nro_solicitud,
	a.proveedor_id,
	a.nro_pedido,
	a.documento_id,
	c.tipo_documen ,
	a.sucursal_id,
	d.nombre_sucursal,
    b.ruc ,
	b.razon_social ,
    a.creacion_fecha as fecha_alta
    from pedido_compras_proveedores a 
        join  proveedores b on a.proveedor_id = b.id_proveedor 
        join tipo_documento c on a.documento_id = c.id_tipo_documento
        join sucursales d on a.sucursal_id = d.id_sucursal
        join usuarios e on a.creador_usuario_id = e.id_usuario 
        join funcionarios f on e.funcionario_id = f.id 
        join personas g on g.id_persona = f.persona_id 
        join estados h on a.estado_id = h.id 
        left join solicitud_pedidos_internos spi 
        on a.solicitud_pedidos_internos_id = spi.id_solicitud order by a.creacion_fecha  asc
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlPedidoCabecera)
            pedidos = cur.fetchall()
            if not pedidos:
                return []
            for pedido in pedidos:
                diccionario_pedido = {
                    'id_pedido_compra': pedido[0],
                    'fecha_entrega_plazo_pedido': to_iso_date(pedido[1]),
                    'estado_id': pedido[2],
                    'estado_pedido': pedido[3],
                    'solicitud_pedidos_internos_id': pedido[4],
                    'nro_solicitud': pedido[5],
                    'proveedor_id': pedido[6],
                    'nro_pedido': f"{pedido[11].upper()} - {pedido[9]}-{int(pedido[7]):06d}",
                    'documento_id': pedido[8],
                    'tipo_documen': pedido[9],
                    'sucursal_id': pedido[10],
                    'nombre_sucursal': pedido[11],
                    'ruc': pedido[12],
                    'razon_social': pedido[13],
                    'fecha_alta': to_iso_date(pedido[14])
                }
                diccionario_pedidos.append(diccionario_pedido)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_pedidos =[]
        finally:
            cur.close()
            con.close()
        return diccionario_pedidos
  

    def insertar_pedido_proveedor(self, sucursalId, id_tipo_docu, id_solicitud, id_proveedor, id_usuario, id_estado, fechaEntrega, detalle, username_creado, tipo_docu,sucursal):
        sql_insert_cab = """
            INSERT INTO public.pedido_compras_proveedores (
                solicitud_pedidos_internos_id,
                fecha_entrega_plazo_pedido,
                creador_usuario_id,
                creacion_fecha,
                creacion_hora,
                proveedor_id,
                documento_id,
                sucursal_id,
                nro_pedido,
                estado_id,
                creador_username
            )
            VALUES (
                %s, %s, %s, CURRENT_DATE, CURRENT_TIME, %s, %s, %s, %s, %s, %s
            )
            RETURNING id_pedido_compra;
        """
        sql_insert_detalle = """
            INSERT INTO public.detalle_pedido_de_compras
            (pedido_compra_id, codigo_item, cantidad)
            VALUES (%s, %s, %s);
        """

        sql_update_pedido_iterno = """
            UPDATE solicitud_pedidos_internos
            SET id_estado = %s, modificacion_fecha = CURRENT_DATE, modificacion_hora = CURRENT_TIME, modificacion_usuario = %s
            WHERE id_solicitud = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dao_doc = TipoDocumentoDAO()
        try:
            # Obtener datos del documento
            datos_doc = dao_doc.obtener_datos_documento_by_sucursal(sucursalId, id_tipo_docu)
            if not datos_doc:
                raise Exception("No se encontraron datos del documento para la sucursal y tipo de documento especificados.")
            
            id_tipo_documento, nro_actual, nro_fin, tipo_documen = datos_doc[0]
            nro_actual = nro_actual + 1  # Incrementar el número actual
            # Insertar cabecera del pedido
            cur.execute(sql_insert_cab, (
                id_solicitud,
                fechaEntrega,
                id_usuario,
                id_proveedor,
                id_tipo_documento,
                sucursalId,
                nro_actual,  # Incrementar el número actual
                id_estado,
                username_creado
            ))
            
            id_pedido = cur.fetchone()[0]  # Obtener el ID del nuevo pedido
            
            # Insertar detalle del pedido
            for item in detalle:
                cur.execute(sql_insert_detalle, (id_pedido, item['id_insumo'], item['cantidad']))
      
      
       #Actualizar el número del documento

            dao_doc.actualizar_numero_documento(id_tipo_documento, nro_actual, cur)

        #Actualizar el estado de la solicitud  interna
            id_estado = 8

            if id_solicitud:
                cur.execute(sql_update_pedido_iterno, (id_estado, id_usuario, id_solicitud))
            
            con.commit()  # Confirmar transacción
            return {
                "status": "ok",
                "msg": f"Pedido a Proveedor. Nro:  {sucursal.upper()} - {tipo_docu}-{nro_actual:06d}"
            }
        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al insertar pedido proveedor: {e}")
            return {
            "status": "error",
            "type":   "tecnico",
            "msg":    f"Error de integridad al aprobar: {e.pgerror or str(e)}"
             }
    

        except Exception as e:
            con.rollback()  # Revertir transacción en caso de error
            print(f"Error al insertar pedido proveedor: {e}")
            return {
            "status": "error",
            "type":   "sistema",
            "msg":    f"Ocurrió un error inesperado: {str(e)}"
        }
        finally:
            cur.close()
            con.close()


    def validar_duplicados(self, proveedor_id, fecha_entrega, detalle, id_pedido):
            """
            Devuelve la lista de códigos de ítem que ya existen
            para ese proveedor y fecha.
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            repetidos = []
            for item in detalle:
                codigo = item['id_insumo']
                if id_pedido > 0:
                    cur.execute("""
                        SELECT EXISTS(
                        SELECT 1
                            FROM detalle_pedido_de_compras d
                            JOIN pedido_compras_proveedores p
                            ON d.pedido_compra_id = p.id_pedido_compra
                        WHERE p.proveedor_id               = %s
                            AND p.fecha_entrega_plazo_pedido = %s
                            AND d.codigo_item                = %s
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
                        WHERE p.proveedor_id               = %s
                            AND p.fecha_entrega_plazo_pedido = %s
                            AND d.codigo_item                = %s
                        );
                    """, (proveedor_id, fecha_entrega, codigo))
                if cur.fetchone()[0]:
                    repetidos.append(codigo)
            return repetidos
    
    def validar_pedido_interno_duplicado(self, proveedor_id, id_solicitud, fecha_entrega, id_pedido):
        """
        Devuelve True si ya existe en la tabla pedido_compras_proveedores
        un registro con el mismo proveedor_id, id_solicitud y fechaEntrega.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            if id_pedido > 0:
                cur.execute("""
                    SELECT EXISTS (
                      SELECT 1
                        FROM pedido_compras_proveedores
                       WHERE proveedor_id                    = %s
                         AND solicitud_pedidos_internos_id  = %s
                         AND fecha_entrega_plazo_pedido     = %s
                         AND id_pedido_compra != %s and estado_id != 4
                    );
                """, (proveedor_id, id_solicitud, fecha_entrega, id_pedido))   
            else:
                cur.execute("""
                    SELECT EXISTS (
                    SELECT 1
                        FROM pedido_compras_proveedores
                    WHERE proveedor_id                    = %s
                        AND solicitud_pedidos_internos_id  = %s
                        AND fecha_entrega_plazo_pedido     = %s
                    );
                """, (proveedor_id, id_solicitud, fecha_entrega))
            (existe,) = cur.fetchone()
            return existe
        finally:
            cur.close()
            con.close()
        
    def validar_todo_duplicado(self, proveedor_id, id_solicitud, fecha_entrega, detalle, id_pedido=None):
        """
        Devuelve un dict con:
          - 'cabecera': True/False
          - 'items': lista de códigos de ítem duplicados
        """
        cabecera = self.validar_pedido_interno_duplicado(proveedor_id, id_solicitud, fecha_entrega , id_pedido)  # el método que ya tenías
        items    = self.validar_duplicados(proveedor_id, fecha_entrega, detalle , id_pedido)  # el método que ya tenías
   
        return { 'cabecera': cabecera, 'items': items }
    

    def get_pedido_proveedor_completo_by_id(self, id_pedido_proveedor):
        """
        Obtiene un pedido de proveedor con todos sus detalles por su ID.
        Devuelve un diccionario con los datos del pedido y su detalle.
        """
        sql = """
         SELECT 
                a.id_pedido_compra,
                a.fecha_entrega_plazo_pedido,
                a.estado_id,
                h.descripcion as estado_pedido,
                a.solicitud_pedidos_internos_id,
                spi.nro_solicitud,
                a.proveedor_id,
                b.id_proveedor,
                a.nro_pedido,
                a.documento_id,
                c.tipo_documen,
                a.sucursal_id,
                d.nombre_sucursal,
                b.ruc,
                b.razon_social,
                a.creacion_fecha as fecha_alta,
                i.codigo_item,
                i.descripcion, 
                um.abreviatura as unidad_medida,            -- agrega unidad de medida del item
                m.descripcion as  marca,                    -- marca si tienes
                dpdc.cantidad,
                i2.descripcion AS impuesto_descripcion,
                i2.porcentaje as por,
                i2.divisor_incluido,
                spi.id_solicitud,
                i.id_unidad_medida,
                i.id_impuesto
            FROM pedido_compras_proveedores a 
            JOIN detalle_pedido_de_compras dpdc ON dpdc.pedido_compra_id = a.id_pedido_compra 
            JOIN items i ON i.codigo_item = dpdc.codigo_item
            JOIN impuestos i2 on i.id_impuesto = i2.id 
            join unidad_medida um on um.id = i.id_unidad_medida 
            join marcas m on m.id = i.id_marca 
            JOIN proveedores b ON a.proveedor_id = b.id_proveedor 
            JOIN tipo_documento c ON a.documento_id = c.id_tipo_documento
            JOIN sucursales d ON a.sucursal_id = d.id_sucursal
            JOIN usuarios e ON a.creador_usuario_id = e.id_usuario 
            JOIN funcionarios f ON e.funcionario_id = f.id 
            JOIN personas g ON g.id_persona = f.persona_id 
            JOIN estados h ON a.estado_id = h.id 
            LEFT JOIN solicitud_pedidos_internos spi 
            ON a.solicitud_pedidos_internos_id = spi.id_solicitud
            WHERE a.id_pedido_compra = %s
            ORDER BY id_pedido_compra DESC
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_pedido_proveedor,))
            rows = cur.fetchall()
            if not rows:
                return None
            # Toma los datos generales del primer registro
            first = rows[0]
            pedido = {
                'id_pedido_compra': first[0],
                'fecha_entrega_plazo_pedido': to_iso_date(first[1]),
                'estado_id': first[2],
                'estado_pedido': first[3],
                'solicitud_pedidos_internos_id': first[4],
                'nro_solicitud': first[5],
                'proveedor_id': first[6],
                'id_proveedor': first[7],
                'nro_pedido': f"{first[12].upper()} - {first[10]}-{first[8]:06d}",
                'documento_id': first[9],
                'tipo_documen': first[10],
                'sucursal_id': first[11],
                'nombre_sucursal': first[12],
                'ruc': first[13],
                'razon_social': first[14],
                'fecha_alta': to_iso_date(first[15]),
                'id_solicitud': first[24],
                'detalle': []
            }
            for row in rows:
                detalle = {
                    'codigo_item': row[16],
                    'descripcion': row[17],
                    'unidad_medida': row[18],
                    'marca': row[19],
                    'cantidad': float(row[20]),
                    'impuesto_descripcion': row[21],
                    'porcentaje': float(row[22]),
                    'divisor_incluido': float(row[23]),
                    'id_unidad_medida': row[25],
                    'id_impuesto': row[26]

                }
                pedido['detalle'].append(detalle)
            return pedido
        except psycopg2.Error as e:
            print(f"Error al obtener el pedido completo de proveedor: {e}")
            return None
        finally:
            cur.close()
            con.close()


    def editar_pedido_proveedor(self, id_pedido,sucursalId,id_tipo_docu,id_solicitud,id_proveedor,id_usuario,id_estado,fechaEntrega,detalle, username_creado,tipo_docu,sucursal):
        """
        Edita un pedido de proveedor existente.
        """
        sql_update_cab = """
            UPDATE public.pedido_compras_proveedores
            SET solicitud_pedidos_internos_id = %s,
                fecha_entrega_plazo_pedido = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME,
                modificacion_usuario_id = %s,
                proveedor_id = %s,
                documento_id = %s,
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
            # Actualizar cabecera del pedido
            cur.execute(sql_update_cab, (
                id_solicitud,
                fechaEntrega,
                id_usuario,
                id_proveedor,
                id_tipo_docu,
                sucursalId,
                id_estado,
                username_creado,
                id_pedido
            ))
            nro_pedido = cur.fetchone()[0]
            nro_pedido_str = str(nro_pedido).zfill(6) 

            
            # Eliminar detalle existente
            cur.execute(sql_delete_detalle, (id_pedido,))
            
            # Insertar nuevo detalle del pedido
            for item in detalle:
                cur.execute(sql_insert_detalle, (id_pedido, item['id_insumo'], item['cantidad']))
      
            con.commit()  # Confirmar transacción
            return {
                "status": "ok",
                "msg": f"Pedido a Proveedor editado. Nro:  {sucursal.upper()} - {tipo_docu}-{nro_pedido_str}"
            }
        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al modificar pedido proveedor: {e}")
            return {
            "status": "error",
            "type":   "tecnico",
            "msg":    f"Error de integridad al editar: {e.pgerror or str(e)}"
             }
        except Exception as e:
            con.rollback()  # Revertir transacción en caso de error
            print(f"Error al modificar pedido proveedor: {e}")
            return {
            "status": "error",
            "type":   "sistema",
            "msg":    f"Ocurrió un error inesperado: {str(e)}"
        }
        finally:
            cur.close()
            con.close()

    def anular_pedido_proveedor(self, id_pedido, id_usuario, username_logeado):
        """
        Anula un pedido de proveedor cambiando su estado a 'Anulado'.
        """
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
            # Cambiar el estado del pedido a 'Anulado'
            cur.execute(sql_update_pedido, (4, id_usuario,username_logeado, id_pedido))  # 9 es el ID del estado 'Anulado'
            con.commit()  # Confirmar transacción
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
        """
        Actualiza el estado de un pedido de proveedor.
        """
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
            con.commit()  # Confirmar transacción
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