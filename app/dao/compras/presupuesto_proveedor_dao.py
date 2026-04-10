from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,validar_rango_fechas

class PresupuestoProveedorDAO:
    def obtener_presupuesto_proveedor(self):
        diccionario_presup = []
        sqlPedidoCabecera = """ 
        SELECT distinct
                    cp.id_cotizacion_proveedor,
                    cp.nro_presupuesto,
                    cp.fecha_vigencia ,
                    cp.fecha_entrega ,
                    cp.fecha_vencimiento,
                    cp.creacion_fecha,
                   cp.observacion AS observacion_cotizacion,
                      p.ruc_nro_identificador AS ruc,
                    p.razon_social AS nombre_proveedor,
                    u.username AS nombre_usuario, 
                    e_cot.descripcion AS descripcion_estado_cotizacion
                FROM
                    public.cotizacion_proveedor AS cp
                LEFT JOIN
                    public.cotizacion_proveedor_detalle AS cpd ON cp.id_cotizacion_proveedor = cpd.id_cotizacion_proveedor
                LEFT JOIN
                    public.proveedores AS p ON cp.proveedor_id = p.id_proveedor
                LEFT JOIN
                    public.usuarios AS u ON cp.usuario_id = u.id_usuario
                LEFT JOIN
                    public.estados AS e_cot ON cp.estado_id = e_cot.id
                LEFT JOIN
                    public.pedido_compras_proveedores AS pcp ON cp.pedido_compra_id = pcp.id_pedido_compra
                LEFT JOIN
                    public.unidad_medida AS um ON cpd.unidad_medida_id = um.id;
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
                diccionario_presu = {
                        'id_cotizacion_proveedor': pedido[0],
                        'nro_presupuesto': pedido[1],
                        'fecha_vigencia': to_iso_date(pedido[2]),
                        'fecha_entrega': to_iso_date(pedido[3]),
                        'fecha_vencimiento': to_iso_date(pedido[4]),
                        'creacion_fecha': to_iso_date(pedido[5]),
                        'observacion_cotizacion': pedido[6],
                        'ruc': pedido[7],
                        'nombre_proveedor': pedido[8],
                        'nombre_usuario': pedido[9],
                        'descripcion_estado_cotizacion': pedido[10],
                    }
         
           
                diccionario_presup.append(diccionario_presu)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_presup =[]
        finally:
            cur.close()
            con.close()
        return diccionario_presup
    
    def obtener_presupuesto_proveedor_aprobada(self):
        diccionario_presup = []
        sqlPedidoCabecera = """ 
        SELECT distinct
                    cp.id_cotizacion_proveedor,
                    cp.nro_presupuesto,
                    cp.fecha_vigencia ,
                    cp.fecha_entrega ,
                    cp.fecha_vencimiento,
                    cp.creacion_fecha,
                   cp.observacion AS observacion_cotizacion,
                      p.ruc_nro_identificador AS ruc,
                    p.razon_social AS nombre_proveedor,
                    u.username AS nombre_usuario, 
                    e_cot.descripcion AS descripcion_estado_cotizacion,
                  sum(cpd.cantidad_cotizada * cpd.precio_unitario) as total_cotizacion

                FROM
                    public.cotizacion_proveedor AS cp
                LEFT JOIN
                    public.cotizacion_proveedor_detalle AS cpd ON cp.id_cotizacion_proveedor = cpd.id_cotizacion_proveedor
                LEFT JOIN
                    public.proveedores AS p ON cp.proveedor_id = p.id_proveedor
                LEFT JOIN
                    public.usuarios AS u ON cp.usuario_id = u.id_usuario
                LEFT JOIN
                    public.estados AS e_cot ON cp.estado_id = e_cot.id
                LEFT JOIN
                    public.pedido_compras_proveedores AS pcp ON cp.pedido_compra_id = pcp.id_pedido_compra
                LEFT JOIN
                    public.unidad_medida AS um ON cpd.unidad_medida_id = um.id
                    where e_cot.descripcion  in('Aprobado')
                     group by  cp.id_cotizacion_proveedor,
                    cp.nro_presupuesto,
                    cp.fecha_vigencia ,
                    cp.fecha_entrega ,
                    cp.fecha_vencimiento,
                    cp.creacion_fecha,
                   cp.observacion ,
                      p.ruc_nro_identificador ,
                    p.razon_social ,
                    u.username , 
                    e_cot.descripcion;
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
                diccionario_presu = {
                        'id_cotizacion_proveedor': pedido[0],
                        'nro_presupuesto': pedido[1],
                        'fecha_vigencia': to_iso_date(pedido[2]),
                        'fecha_entrega': to_iso_date(pedido[3]),
                        'fecha_vencimiento': to_iso_date(pedido[4]),
                        'creacion_fecha': to_iso_date(pedido[5]),
                        'observacion_cotizacion': pedido[6],
                        'ruc': pedido[7],
                        'nombre_proveedor': pedido[8],
                        'nombre_usuario': pedido[9],
                        'descripcion_estado_cotizacion': pedido[10],
                        'total_cotizacion': float(pedido[11]) if pedido[11] is not None else 0.0
                    }
         
           
                diccionario_presup.append(diccionario_presu)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_presup =[]
        finally:
            cur.close()
            con.close()
        return diccionario_presup
    

    
    def obtener_presupuesto_proveedor_aprobada_oc(self):
        diccionario_presup = []
        sqlPedidoCabecera = """ 
        SELECT distinct
                    cp.id_cotizacion_proveedor,
                    cp.nro_presupuesto,
                    cp.fecha_vigencia ,
                    cp.fecha_entrega ,
                    cp.fecha_vencimiento,
                    cp.creacion_fecha,
                   cp.observacion AS observacion_cotizacion,
                      p.ruc_nro_identificador AS ruc,
                    p.razon_social AS nombre_proveedor,
                    u.username AS nombre_usuario, 
                    e_cot.descripcion AS descripcion_estado_cotizacion,
                  sum(cpd.cantidad_cotizada * cpd.precio_unitario) as total_cotizacion

                FROM
                    public.cotizacion_proveedor AS cp
                LEFT JOIN
                    public.cotizacion_proveedor_detalle AS cpd ON cp.id_cotizacion_proveedor = cpd.id_cotizacion_proveedor
                LEFT JOIN
                    public.proveedores AS p ON cp.proveedor_id = p.id_proveedor
                LEFT JOIN
                    public.usuarios AS u ON cp.usuario_id = u.id_usuario
                LEFT JOIN
                    public.estados AS e_cot ON cp.estado_id = e_cot.id
                LEFT JOIN
                    public.pedido_compras_proveedores AS pcp ON cp.pedido_compra_id = pcp.id_pedido_compra
                LEFT JOIN
                    public.unidad_medida AS um ON cpd.unidad_medida_id = um.id
                    where e_cot.descripcion  in('Aprobado')
                    AND NOT EXISTS (
                            SELECT 1 
                            FROM public.orden_compra oc 
                            WHERE oc.cotizacion_proveedor_id  = cp.id_cotizacion_proveedor 
                            AND  oc.estado_id = 13 
                        )
                     group by  cp.id_cotizacion_proveedor,
                    cp.nro_presupuesto,
                    cp.fecha_vigencia ,
                    cp.fecha_entrega ,
                    cp.fecha_vencimiento,
                    cp.creacion_fecha,
                   cp.observacion ,
                      p.ruc_nro_identificador ,
                    p.razon_social ,
                    u.username , 
                    e_cot.descripcion;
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
                diccionario_presu = {
                        'id_cotizacion_proveedor': pedido[0],
                        'nro_presupuesto': pedido[1],
                        'fecha_vigencia': to_iso_date(pedido[2]),
                        'fecha_entrega': to_iso_date(pedido[3]),
                        'fecha_vencimiento': to_iso_date(pedido[4]),
                        'creacion_fecha': to_iso_date(pedido[5]),
                        'observacion_cotizacion': pedido[6],
                        'ruc': pedido[7],
                        'nombre_proveedor': pedido[8],
                        'nombre_usuario': pedido[9],
                        'descripcion_estado_cotizacion': pedido[10],
                        'total_cotizacion': float(pedido[11]) if pedido[11] is not None else 0.0
                    }
         
           
                diccionario_presup.append(diccionario_presu)
        except psycopg2.Error as e:
            print(f"Error al obtener pedidos de proveedores: {e}")
            diccionario_presup =[]
        finally:
            cur.close()
            con.close()
        return diccionario_presup
   

    def registrar_cotizacion(
        self,
        pedido_presupuesto_id,
        nro_presupuesto,
        id_proveedor,
        pedido_compra_id,
        estado_id,
        fecha_vigencia,
        fecha_vencimiento,
        fecha_entrega,
        observacion,
        id_solicitud_original,
        detalle,
        username_creado,
        id_usuario
    ):
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dao_doc = TipoDocumentoDAO()
        
        sql_insert_cab = """
            INSERT INTO public.cotizacion_proveedor (
                pedido_compra_id,
                proveedor_id,
                fecha_vigencia,
                usuario_id,
                observacion,
                estado_id,
                nro_presupuesto,
                tipo_docu_id,
                fecha_vencimiento,
                fecha_entrega,
                creacion_fecha,
                creacion_hora
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_DATE, CURRENT_TIME)
            RETURNING id_cotizacion_proveedor;
        """
        
        sql_insert_det = """
            INSERT INTO public.cotizacion_proveedor_detalle (
                id_cotizacion_proveedor,
                codigo_item,
                cantidad_cotizada,
                precio_unitario,
                unidad_medida_id,
                id_impuesto,
                observacion,
                estado_item
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
        """
        try:
            tipo_doc = "NRO_PRESU"
            
            # 1) Obtener el documento y BLOQUEAR fila
            datos_doc = dao_doc.obtener_datos_documento(tipo_doc, cur)
            
            if not datos_doc:
                raise ValueError("No se encontró configuración del tipo de documento.")
            
            # Corrección: Desempaqueta solo tres variables, ya que el SELECT solo devuelve tres columnas.
            # tipo_documen ya está disponible en la variable `tipo_doc`
            # En lugar de intentar desempaquetar, asigna cada valor a su variable
            id_tipo_documento = datos_doc['id_tipo_documento']
            nro_actual = datos_doc['nro_actual']
            nro_fin = datos_doc['nro_fin']
            
            # 2) Calcular nuevo número y validar contra nro_fin
            nuevo_nro = (nro_actual or 0) + 1
            if nro_fin is not None and nuevo_nro > nro_fin:
                raise ValueError(f"Se alcanzó el número final permitido ({nro_fin}) para el tipo de documento {id_tipo_documento}.")
            
            # 3) Validar detalle
            if not detalle:
                raise ValueError("El detalle de la cotización está vacío.")
            
            # 3.1) validar que la fecha de pedido no sea menor de la fecha de emision del presupuesto y la fecha de vencimiento no sea menor a la fecha de vigencia
            if fecha_entrega < fecha_vigencia:
                raise ValueError("La fecha de entrega no puede ser menor a la fecha de vigencia.")
            if fecha_vencimiento < fecha_vigencia:
                raise ValueError("La fecha de vencimiento no puede ser menor a la fecha de vigencia.")
            
       

            # 4) Insertar cabecera
            cur.execute(sql_insert_cab, (
                pedido_compra_id,
                id_proveedor,
                fecha_vigencia,
                id_usuario,
                observacion,
                estado_id,
                nuevo_nro,
                id_tipo_documento,
                fecha_vencimiento,
                fecha_entrega
            ))
            
            id_cotizacion = cur.fetchone()[0]
            
            # 5) Insertar detalle
            for item in detalle:
                cur.execute(sql_insert_det, (
                    id_cotizacion,
                    item['codigo_item'],
                    item['cantidad_proveedor'],
                    item['precio_unitario'],
                    item['id_unidad_medida'],
                    item['id_impuesto'],
                    item.get('observacion', ''),
                    item['estado_item']
                ))
            
            msg_faltantes = ""
            items_faltantes = []
            for item in detalle:
                if item.get('estado_item') in ('parcial', 'no_disponible'):
                    cantidad_faltante = float(item.get('cantidad_pedido', 0)) - float(item.get('cantidad_proveedor', 0))
                    if cantidad_faltante > 0:
                        item_faltante = item.copy()
                        item_faltante['cantidad'] = cantidad_faltante
                        items_faltantes.append(item_faltante)

            if items_faltantes and  id_solicitud_original is not None and id_solicitud_original > 0:
                datos_solicitud_original = self.obtener_cabecera_por_id(id_solicitud_original, cur)
                if not datos_solicitud_original:
                    raise ValueError(f"No se encontró la solicitud interna original ID: {id_solicitud_original}")

                obs_faltantes = f"Generado por faltantes en Cotización Nro. {nuevo_nro}"
                id_nuevo_pedido = self.crear_para_faltantes(
                    datos_solicitud_original, items_faltantes, obs_faltantes, cur
                )
                msg_faltantes = f". Se generó una nueva Solicitud Interna por faltantes con el Nro: {id_nuevo_pedido}."

            
            # 6) Actualizar correlativo en la MISMA transacción
            dao_doc.actualizar_numero_documento(id_tipo_documento, nuevo_nro, cur)
        
            # 7) Commit actualizar el estado del presupuesto a utilizado
            actualizar_estado_pedido = self.actualizar_estado_pedido(pedido_compra_id, cur)
            msg_base = f"Cotización registrada con éxito, nro de presupuesto: {nuevo_nro}"

            mensaje_final = f"{msg_base}{msg_faltantes}"

            con.commit()
            
            return {
                "status": "ok",
                "msg": mensaje_final,
                "id_cotizacion_proveedor": id_cotizacion,
                "nro_presupuesto": nuevo_nro
            }
        
        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al {e.pgerror or str(e)}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error de integridad al aprobar: {e.pgerror or str(e)}"
            }
        except Exception as e:
            con.rollback()
            print(f"Error al insertar presu : { str(e)}")
            return {
                "status": "error",
                "type": "sistema",
                "msg": f"Ocurrió un error inesperado: {str(e)}"
            }
        finally:
            try:
                if cur: cur.close()
            finally:
                if con: con.close()



#actualizar estado de pedido 
    def actualizar_estado_pedido(self, pedido_compra_id, cursor):
        """actualizar el estado del pedido a utilizado en un presupuesto """
        sql = """
            UPDATE public.pedido_compras_proveedores set estado_id = 8 where id_pedido_compra = %s
            """
        try:
            cursor.execute(sql, (pedido_compra_id,))
            if cursor.rowcount == 0:
                raise ValueError(f"No se encontró el Pedido de Compra con ID {pedido_compra_id} para actualizar su estado.")
            
        except (Exception, psycopg2.Error) as e:
            print(f"Error al crear pedido de faltantes: {e}")
            raise e

# pedido interno automaticos

    def obtener_cabecera_por_id(self, id_solicitud, cursor):
        """
        (MÉTODO NUEVO - TRANSACCIONAL)
        Recupera los datos de la cabecera de una solicitud interna usando un cursor existente.
        """
        # Adapto esta consulta a la que ya tenías en tu método get_by_id

        sql = """
            SELECT
                id_solicitud,
                nro_solicitud, 
                id_estado, 
                id_funcionario, 
                creacion_fecha, 
                creacion_usuario, 
                creacion_hora, 
                modificacion_usuario, 
                modificacion_fecha, 
                modificacion_hora, 
                fecha_entrega, 
                documento_id, 
                id_funcionario_apro_anu,
                id_funcionario_creador_pedido, 
                observacion_saldo, 
                id_pedido_referencia_saldo
        FROM public.solicitud_pedidos_internos 
            WHERE id_solicitud = %s
        """
        try:
            cursor.execute(sql, (id_solicitud,))
            datos = cursor.fetchone()
            
            if datos:
                # Forma robusta de crear el diccionario sin depender del orden
                columnas = [desc[0] for desc in cursor.description]
                return dict(zip(columnas, datos))
            return None
        except (Exception, psycopg2.Error) as e:
            print(f"Error al obtener cabecera de solicitud original: {e}")
            raise e

    def crear_para_faltantes(self, datos_cabecera_original, detalle_faltante, observacion, cursor):
        """
        (MÉTODO NUEVO - TRANSACCIONAL)
        Crea un nuevo pedido interno para los ítems faltantes.
        Usa el mismo cursor para ser parte de una transacción externa.
        """
        try:
            
            # 1. Obtener y validar el nuevo número para el Pedido Interno
            dao_doc = TipoDocumentoDAO()
            tipo_doc = "PED-INT"

            datos_doc = dao_doc.obtener_datos_documento(tipo_doc, cursor)
            nuevo_nro = datos_doc["nro_actual"] + 1
            nro_documento = f"{tipo_doc}-{nuevo_nro:06d}"

            # 2. Insertar la cabecera del nuevo pedido, usando los datos del original
            sql_insert_cab = """
                INSERT INTO public.solicitud_pedidos_internos (
                    nro_solicitud, 
                    id_estado, 
                    id_funcionario, 
                    creacion_fecha, 
                    creacion_usuario, 
                    creacion_hora, 
                    modificacion_usuario, 
                    modificacion_fecha, 
                    modificacion_hora, 
                    fecha_entrega, 
                    documento_id, 
                    id_funcionario_apro_anu,
                    id_funcionario_creador_pedido, 
                    id_pedido_referencia_saldo,
                    observacion_saldo
                ) VALUES (%s, %s, %s, CURRENT_DATE, %s,CURRENT_TIME, %s,CURRENT_DATE, CURRENT_TIME , %s, %s, %s, %s, %s, %s)
                RETURNING id_solicitud;
            """
            cursor.execute(sql_insert_cab, (
                nro_documento,
                5,  # ID de estado inicial, ej: 'Pendiente' 
                datos_cabecera_original['id_funcionario'],
                datos_cabecera_original['creacion_usuario'],
                datos_cabecera_original['modificacion_usuario'],
                datos_cabecera_original['fecha_entrega'],
                datos_cabecera_original["documento_id"],
                datos_cabecera_original["id_funcionario_apro_anu"],
                datos_cabecera_original["id_funcionario_creador_pedido"],
                datos_cabecera_original["id_solicitud"],
                observacion
            ))
            id_nuevo_pedido = cursor.fetchone()[0]

            # 3. Insertar el detalle del nuevo pedido (los ítems faltantes)
            sql_insert_det = """
                INSERT INTO public.detalle_solicitud (
                    id_solicitud, id_insumo, cantidad
                ) VALUES (%s, %s, %s);
            """
            for item in detalle_faltante:
                # Tu detalle de cotización tiene 'codigo_item', pero el pedido interno necesita 'id_insumo'.
                # Deberás asegurarte de que este dato esté disponible.
                # Si 'codigo_item' es lo mismo que 'id_insumo', puedes usarlo directamente.
                id_insumo_para_insertar = item['codigo_item'] 
                cursor.execute(sql_insert_det, (
                    id_nuevo_pedido,
                    id_insumo_para_insertar,
                    item['cantidad']
                ))
            
            # 4. Actualizar el número de documento del pedido interno que acabamos de usar
            dao_doc.actualizar_numero_documento(datos_doc["id_tipo_documento"], nuevo_nro, cursor)

            return nro_documento

        except (Exception, psycopg2.Error) as e:
            print(f"Error al crear pedido de faltantes: {e}")
            raise e

    # --- MÉTODOS ORIGINALES (NO TRANSACCIONALES) ---
    # Estos métodos siguen siendo útiles para cuando necesites realizar
    # una operación simple y aislada desde otras partes de tu aplicación.


##----- Metodo para actualizar presupuesto


    def get_presupuesto_by_id(self, id_presupuesto):
        """
        Obtiene un pedido de proveedor con todos sus detalles por su ID.
        Devuelve un diccionario con los datos del pedido y su detalle.
        """
        sql = """ SELECT
            a.id_cotizacion_proveedor,
            a.fecha_entrega,
            a.fecha_vigencia,
            a.fecha_vencimiento,
            a.estado_id,
            h.descripcion AS estado_pedido,
            a.nro_presupuesto,
            a.proveedor_id,
            b.ruc,
            b.razon_social,
            a.creacion_fecha AS fecha_alta,
            c.id_tipo_documento AS id_tipo_documento_presupuesto,
            a.pedido_compra_id,
            spi.nro_pedido,
            docu_compra.id_tipo_documento AS id_tipo_documento_pedido,
            docu_compra.tipo_documen AS tipo_documen_pedido,
            i.codigo_item,
            i.descripcion,
            um.abreviatura AS unidad_medida,
            m.descripcion AS marca,
            dpdc2.cantidad AS cantidad_pedido, -- Cantidad del pedido de compra original
            dpdc.cantidad_cotizada,         -- Cantidad cotizada por el proveedor
            dpdc.precio_unitario,
            dpdc.observacion,
            dpdc.estado_item,
            i2.descripcion AS impuesto_descripcion,
            i2.porcentaje AS por,
            i2.divisor_incluido,
            i.id_unidad_medida,
            i.id_impuesto,
            sup.nombre_sucursal  as nombre_suc_pedido,
            a.observacion as observacion_cabecera
        FROM
            cotizacion_proveedor a
        JOIN cotizacion_proveedor_detalle dpdc ON
            dpdc.id_cotizacion_proveedor = a.id_cotizacion_proveedor
        JOIN items i ON
            i.codigo_item = dpdc.codigo_item
        JOIN impuestos i2 ON
            i.id_impuesto = i2.id
        JOIN unidad_medida um ON
            um.id = i.id_unidad_medida
        JOIN marcas m ON
            m.id = i.id_marca
        JOIN proveedores b ON
            a.proveedor_id = b.id_proveedor
        JOIN tipo_documento c ON
            a.tipo_docu_id = c.id_tipo_documento
        JOIN usuarios e ON
            a.usuario_id = e.id_usuario
        JOIN funcionarios f ON
            e.funcionario_id = f.id
        JOIN personas g ON
            g.id_persona = f.persona_id
        JOIN estados h ON
            a.estado_id = h.id
        JOIN pedido_compras_proveedores spi ON
            a.pedido_compra_id = spi.id_pedido_compra
        JOIN tipo_documento docu_compra ON
            spi.documento_id = docu_compra.id_tipo_documento
        JOIN sucursales sup on 
        sup.id_sucursal = spi.sucursal_id 
        JOIN detalle_pedido_de_compras dpdc2 ON
            dpdc2.pedido_compra_id = spi.id_pedido_compra AND dpdc2.codigo_item = dpdc.codigo_item
        where a.id_cotizacion_proveedor = %s
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_presupuesto,))
            rows = cur.fetchall()
            
            if not rows:
                return None

            # 1. Tomar los datos de la cabecera (que son iguales en todas las filas)
            #    usando el primer registro obtenido.
            first_row = rows[0]
            presupuesto = {
                'id_cotizacion_proveedor': first_row[0],
                'fecha_entrega': to_iso_date(first_row[1]),
                'fecha_vigencia': to_iso_date(first_row[2]),
                'fecha_vencimiento': to_iso_date(first_row[3]),
                'estado_id': first_row[4],
                'estado_presupuesto': first_row[5],
                'nro_presupuesto': first_row[6],
                'proveedor_id': first_row[7],
                'ruc': first_row[8],
                'razon_social': first_row[9],
                'fecha_alta': to_iso_date(first_row[10]),
                'pedido_compra_id': first_row[12],
                'nro_pedido': f"{ first_row[30].upper()} - {first_row[15]}-{int(first_row[13]):06d}",
                'observacion_cabecera': first_row[31],
                'detalle': [] 
            }

            # 2. Recorrer TODAS las filas para construir la lista de detalles
            for row in rows:
                detalle_item = {
                    'codigo_item': row[16],
                    'descripcion': row[17],
                    'unidad_medida': row[18],
                    'marca': row[19],
                    'cantidad_pedido': float(row[20]),
                    'cantidad_cotizada': float(row[21]),
                    'precio_unitario': float(row[22]),
                    'observacion': row[23],
                    'estado_item': row[24],
                    'impuesto_descripcion': row[25],
                    'porcentaje': float(row[26]),
                    'divisor_incluido': float(row[27]),
                    'id_unidad_medida': row[28],
                    'id_impuesto': row[29]
                }
                presupuesto['detalle'].append(detalle_item)
                
            return presupuesto

        except psycopg2.Error as e:
            # Es buena práctica registrar el error específico
            print(f"Error en la base de datos al obtener la cotización: {e}")
            return None
        finally:
            # Asegurarse de que la conexión siempre se cierre
            if cur:
                cur.close()
            if con:
                con.close()




#aprobar

    def actualizar_estado(self, id_cotizacion_proveedor,id_estado):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        sql_update_estado = """
            UPDATE public.cotizacion_proveedor
            SET estado_id = %s -- ID para estado 'Aprobado'
            WHERE id_cotizacion_proveedor = %s;
        """
        try:
            cur.execute(sql_update_estado, (id_estado,id_cotizacion_proveedor,))
            con.commit()
            return {"status": "ok", "msg": "Operacion realizada con exito."}
        except psycopg2.Error as e:
            con.rollback()
            print(f"Error al aprobar cotización: {e}")
            return {"status": "error", "msg": f"Error operacion cotización: {e}"}
        finally:
            cur.close()
            con.close()
#editar


    def actualizar_cotizacion(
        self,
        pedido_presupuesto_id,
        nro_presupuesto,
        id_proveedor,
        pedido_compra_id,
        estado_id,
        fecha_vigencia,
        fecha_vencimiento,
        fecha_entrega,
        observacion,
        id_solicitud_original,
        detalle,
        username_creado,
        id_usuario
    ):
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dao_doc = TipoDocumentoDAO()
        sql_check_status = """
        SELECT estado_id FROM public.cotizacion_proveedor 
        WHERE id_cotizacion_proveedor = %s and estado_id=9 ;
    """
        
        sql_update_cab = """
        UPDATE public.cotizacion_proveedor
        SET 
            proveedor_id = %s,
            estado_id = %s,
            fecha_vigencia = %s,
            fecha_vencimiento = %s,
            fecha_entrega = %s,
            observacion = %s,
            modificacion_usuario_id = %s, -- Asumiendo que tienes un campo para el usuario que modifica
            modificacion_fecha = CURRENT_DATE,
            modificacion_hora = CURRENT_TIME
        WHERE id_cotizacion_proveedor = %s;
    """
    
        sql_delete_det = "DELETE FROM public.cotizacion_proveedor_detalle WHERE id_cotizacion_proveedor = %s;"

        sql_insert_det = """
            INSERT INTO public.cotizacion_proveedor_detalle (
                id_cotizacion_proveedor,
                codigo_item,
                cantidad_cotizada,
                precio_unitario,
                unidad_medida_id,
                id_impuesto,
                observacion,
                estado_item
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
        """
        
        
        try:


                # Paso 1: Validar si la cotización se puede modificar
            cur.execute(sql_check_status, (pedido_presupuesto_id,))
            estado_actual = cur.fetchone()
            
            if not estado_actual:
                raise ValueError(f"No se encontró la cotización con ID {pedido_presupuesto_id}.")
            
            if  estado_actual[0] != 9: 
                raise ValueError("La cotización no se puede modificar porque ya ha sido procesada (aprobada/rechazada).")
            
            if not detalle:
                raise ValueError("El detalle de la cotización no puede quedar vacío.")
                # Paso 2: Validar las fechas

            # 1. La fecha de entrega no puede ser anterior al inicio de la vigencia.
            if fecha_entrega < fecha_vigencia:
                raise ValueError("La fecha de entrega no puede ser anterior a la fecha de vigencia.")

            # 2. La fecha de vencimiento tampoco puede ser anterior al inicio de la vigencia.
            if fecha_vencimiento < fecha_vigencia:
                raise ValueError("La fecha de vencimiento no puede ser anterior a la fecha de vigencia.")

            # 3. (ESTA ES LA CORRECCIÓN) La fecha de entrega no puede ser posterior a la fecha de vencimiento.
            if fecha_entrega > fecha_vencimiento:
                raise ValueError("La fecha de entrega no puede ser posterior a la fecha de vencimiento.")

            


                # Paso 3: Actualizar la cabecera del documento
            cur.execute(sql_update_cab, (
                id_proveedor, estado_id, fecha_vigencia, fecha_vencimiento,
                fecha_entrega, observacion, id_usuario, pedido_presupuesto_id
            ))
            #eliminamos el detalle 
            cur.execute(sql_delete_det, (pedido_presupuesto_id,))

        
            
            # 3) Validar detalle
            if not detalle:
                raise ValueError("El detalle de la cotización está vacío.")
          
            
            
            # 5) Insertar detalle
            for item in detalle:

                cur.execute(sql_insert_det, (
                    pedido_presupuesto_id,
                    item['codigo_item'],
                    item['cantidad_proveedor'],
                    item['precio_unitario'],
                    item['id_unidad_medida'],
                    item['id_impuesto'],
                    item.get('observacion', ''),
                    item['estado_item']
                ))
            
            con.commit()
            
            return {
                "status": "ok",
                "msg": f"Cotización Nro. {nro_presupuesto} actualizada con éxito.",
                "id_cotizacion_proveedor": pedido_presupuesto_id,
                "nro_presupuesto":nro_presupuesto,

            }
        
        except psycopg2.IntegrityError as e:
            con.rollback()
            print(f"Error al {e.pgerror or str(e)}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": f"Error de integridad al aprobar: {e.pgerror or str(e)}"
            }
        except Exception as e:
            con.rollback()
            print(f"Error al insertar presu : { str(e)}")
            return {
                "status": "error",
                "type": "sistema",
                "msg": f"Ocurrió un error inesperado: {str(e)}"
            }
        finally:
            try:
                if cur: cur.close()
            finally:
                if con: con.close()


