from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,fecha_hora_actual_gmt,from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO



class NotaRemisionCompraDao:
        def obtener_factura_detalle_por_id(self, id_factura):
            query = '''
                    SELECT
                        cf.id,
                        cf.nro_factura,
                        cf.fecha_emision,
                        cf.fecha_recepcion,
                        cf.total,
                        cf.total_iva,
                        cf.total_descuento,
                        p.razon_social,
                        p.ruc,
                        e.descripcion AS estado,
                        cp.monto_pagado,
                        cp.saldo_pendiente,
                        oc.nro_documento AS nro_oc,
                        cp2.descripcion AS condicion_pago_descripcion,
                        cdf.item_id,
                        i.descripcion AS item_descripcion,
                        um.abreviatura AS unidad,
                        cdf.cantidad AS cantidad_facturada,
                        cdf.precio_unitario,
                        cdf.valor_total,
                        cdf.iva,
                        cdf.fecha_vencimiento,
                        cdf.lote,
                        p.id_proveedor,
                        SUM(std.cantidad) AS stock_actual
                    FROM
                        compra_fac AS cf
                    INNER JOIN
                        proveedores AS p ON cf.proveedor_id = p.id_proveedor
                    INNER JOIN
                        estados AS e ON cf.estado_id = e.id
                    INNER JOIN
                        orden_compra AS oc ON oc.id_orden_compra = cf.orden_compra_id
                    LEFT JOIN
                        cuentas_a_pagar AS cp ON cf.id = cp.compra_fac_id
                    INNER JOIN
                        compra_detalle_fac AS cdf ON cf.id = cdf.compra_fac_id
                    INNER JOIN
                        items AS i ON cdf.item_id = i.codigo_item
                    LEFT JOIN
                        unidad_medida AS um ON i.id_unidad_medida = um.id
                    LEFT JOIN
                        condiciones_pago AS cp2 ON cp2.id_condicion_pago = cf.condicion_pago_id
                    LEFT JOIN
                        stock_lote_deposito AS std ON std.items_codigo = i.codigo_item
                    WHERE cf.id = %s
                    GROUP BY
                        cf.id,
                        cf.nro_factura,
                        cf.fecha_emision,
                        cf.fecha_recepcion,
                        cf.total,
                        cf.total_iva,
                        cf.total_descuento,
                        p.razon_social,
                        p.ruc,
                        e.descripcion,
                        cp.monto_pagado,
                        cp.saldo_pendiente,
                        oc.nro_documento,
                        cp2.descripcion,
                        cdf.item_id,
                        i.descripcion,
                        um.abreviatura,
                        cdf.cantidad,
                        cdf.precio_unitario,
                        cdf.valor_total,
                        cdf.iva,
                        cdf.fecha_vencimiento,
                        cdf.lote,
                        p.id_proveedor
                    ORDER BY
                        cdf.item_id;
                    '''

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            try:
                cur.execute(query, (id_factura,))
                rows = cur.fetchall()

                if not rows:
                    return None

                # Estructurar datos de cabecera (se toman del primer registro)
                primer_row = rows[0]
                factura_detalle = {
                    'cabecera': {
                        'id_factura': primer_row[0],
                        'nro_factura': primer_row[1],
                        'fecha_emision': to_iso_date(primer_row[2]),
                        'fecha_recepcion': to_iso_date(primer_row[3]) if primer_row[3] else None,
                        'total': float(primer_row[4]),
                        'total_iva': float(primer_row[5]),
                        'total_descuento': float(primer_row[6]),
                        'proveedor_razon_social': primer_row[7],
                        'proveedor_ruc': primer_row[8],
                        'estado': primer_row[9],
                        'monto_pagado': float(primer_row[10]) if primer_row[10] else 0.0,
                        'saldo_pendiente': float(primer_row[11]) if primer_row[11] else 0.0,
                        'nro_oc': primer_row[12] if primer_row[12] else None,
                        'condicion_pago_descripcion': primer_row[13] if primer_row[13] else None,
                        'id_proveedor': primer_row[23] if primer_row[23] else None
                    },
                    'items': []
                }
                
                # Agregar items
                for row in rows:
                    factura_detalle['items'].append({
                        'codigo_item': row[14],
                        'descripcion': row[15],
                        'unidad': row[16],
                        'cantidad': float(row[17]),
                        'precio_unitario': float(row[18]),
                        'valor_total': float(row[19]),
                        'iva': float(row[20]),
                        'fecha_vencimiento': to_iso_date(row[21]) if row[21] else None,
                        'lote': row[22] if row[22] else None,
                        'stock_actual': float(row[24]) if row[24] else 0.0
                    })

                return factura_detalle

            except Exception as e:
                print(f"Error al obtener detalle de factura: {e}")
                return None
            finally:
                cur.close()
                con.close()

        def guardar_verificacion_remision(self, data):
            query_insert_remision = '''
                INSERT INTO compra_nota_remision (
                    nro_remision,
                    fecha_traslado,
                    id_deposito_origen,
                    id_deposito_destino,
                    motivo_traslado,
                    estado,
                    fecha_creacion,
                    tipo_documento_id,
                    id_usuario_creador
                ) VALUES (%s, %s, %s, %s, %s, %s, now(), %s, %s)
                  RETURNING id_nota_remision;
            '''

            query_insert_detalle = '''
                INSERT INTO compra_detalle_nota_remision (
                    nota_remision_id,
                    items_codigo_item,
                    cantidad_transferida,
                    stock_origen_snapshot,
                    id_registro_stock
                ) VALUES (%s, %s, %s, %s, %s);
            '''
            conexion = None
            con = None
            cur = None

            try:
                conexion = Conexion()
                con = conexion.getConexion()

                # Iniciar transacción
                con.autocommit = False
                cur = con.cursor()
                # obtener tipo de documento para nota de remision
                tipo_documento_dao = TipoDocumentoDAO()
                #definir tipo documento para nota de remision

            
                datos_doc_lista = tipo_documento_dao.obtener_datos_documento_by_por_id_tipo_docu(data['id_tipo_documento'], cur)
                if not datos_doc_lista:
                    raise Exception("Tipo de documento para Nota de Remisión no encontrado.")
                datos_doc = datos_doc_lista[0] 
                id_tipo_documento = datos_doc[0]
                nro_actual = datos_doc[1]
                nro_fin = datos_doc[2]

                # 2) Calcular nuevo número y validar contra nro_fin
                nuevo_nro = (nro_actual or 0) + 1
                if nro_fin is not None and nuevo_nro > nro_fin:
                    raise ValueError(f"Se alcanzó el número final permitido ({nro_fin}) para el tipo de documento {id_tipo_documento}.")
                

                # Insertar cabecera de nota de remisión
                estado = 'Pendiente'  # Estado inicial
                cur.execute(query_insert_remision, (
                    nuevo_nro,
                    from_iso_date(data['fecha_traslado']),
                    data['id_deposito_origen'],
                    data['id_deposito_destino'],
                    data['motivo_traslado'],
                    estado,
                    id_tipo_documento,
                    data['id_usuario_creador']
                ))
                id_nota_remision = cur.fetchone()[0]
                # Preparar datos para inserción masiva de detalles
                detalles = []
                for item in data['items']:
                    detalles.append((
                        id_nota_remision,
                        item['codigo_item'],
                        float(item['cantidad']),
                        float(item['stock_origen_snapshot']),
                        item.get('id_registro_stock') 
                    ))
                # Insertar detalles de nota de remisión
                execute_batch(cur, query_insert_detalle, detalles)
                # actualizar el número actual en tipo_documento
                resul_ope = tipo_documento_dao.actualizar_numero_documento(id_tipo_documento, nuevo_nro, cur)
                if not resul_ope:
                    raise Exception("Error al actualizar el número de documento para Nota de Remisión.")
                # Confirmar transacción
                con.commit()
                return {'success': True}
            except Exception as e:
                if con:
                    con.rollback()
                return {'success': False, 'error': str(e)}
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()


        def consultar_nota_remision(self):
            query = '''
                    SELECT
                    cnr.id_nota_remision,
                    cnr.nro_remision,
                    cnr.fecha_traslado,
                    d_origen.descripcion AS deposito_origen,
                    d_destino.descripcion AS deposito_destino,
                    cnr.motivo_traslado,
                    cnr.estado,
                    cnr.fecha_creacion,
                    u.username AS usuario_creador,
                    origen_su.id_sucursal as id_sucursal_origen,
                    origen_su.nombre_sucursal as nombre_sucursal_origen ,
                    destino_su.id_sucursal as id_sucursal_destino,
                    destino_su.nombre_sucursal as nombre_sucursal_destino,
                    d_origen.id AS id_deposito_origen,
                    d_destino.id AS id_deposito_destino      
                FROM
                    compra_nota_remision AS cnr
                INNER JOIN
                    depositos AS d_origen ON cnr.id_deposito_origen = d_origen.id
                INNER JOIN
                    depositos AS d_destino ON cnr.id_deposito_destino = d_destino.id
                INNER JOIN
                    usuarios AS u ON cnr.id_usuario_creador = u.id_usuario
                INNER join sucursales origen_su on origen_su.id_sucursal = d_origen.sucursal_id
                INNER join sucursales destino_su on destino_su.id_sucursal = d_destino.sucursal_id 
                ORDER BY
                    cnr.fecha_creacion desc;
            '''
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            try:
                cur.execute(query)
                rows = cur.fetchall()

                notas_remision = []
                for row in rows:
                    notas_remision.append({
                        'id_nota_remision': row[0],
                        'nro_remision': row[1],
                        'fecha_traslado': to_iso_date(row[2]),
                        'deposito_origen': row[3],
                        'deposito_destino': row[4],
                        'motivo_traslado': row[5],
                        'estado': row[6],
                        'fecha_creacion': to_iso_date(row[7]),
                        'usuario_creador': row[8],
                        'id_sucursal_origen': row[9],
                        'nombre_sucursal_origen': row[10],
                        'id_sucursal_destino': row[11],
                        'nombre_sucursal_destino': row[12],
                        'id_deposito_origen': row[13],
                        'id_deposito_destino': row[14]
                    })

                return notas_remision

            except Exception as e:
                print(f"Error al consultar notas de remisión: {e}")
                return None
            finally:
                cur.close()
                con.close()

        def obtener_detalle_nota_remision(self, id_nota_remision):
            #obtener resmen de la nota de remision y su detalle
            query = '''
                SELECT
                    cdnr.items_codigo_item,
                    i.descripcion AS item_descripcion,
                    um.abreviatura AS unidad,
                    cdnr.cantidad_transferida,
                    cdnr.stock_origen_snapshot,
                    cdnr.id_registro_stock,
                    COALESCE(sld.lote, 'SIN LOTE') AS lote,
                    COALESCE(sld.fecha_vencimiento, NULL) AS fecha_vencimiento
                FROM
                    compra_detalle_nota_remision AS cdnr
                INNER JOIN
                    items AS i ON cdnr.items_codigo_item = i.codigo_item
                LEFT JOIN
                    stock_lote_deposito AS sld ON cdnr.id_registro_stock = sld.id  -- Alias 'sld' añadido y 'on' correcto
                LEFT JOIN
                    unidad_medida AS um ON i.id_unidad_medida = um.id
                WHERE
                    cdnr.nota_remision_id = %s;
            '''
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            try:
                cur.execute(query, (id_nota_remision,))
                rows = cur.fetchall()

                detalles = []
                for row in rows:
                    detalles.append({
                        'codigo_item': row[0],
                        'item_descripcion': row[1],
                        'unidad': row[2],
                        'cantidad_transferida': float(row[3]),
                        'stock_origen_snapshot': float(row[4]),
                        'id_registro_stock': row[5],
                        'lote': row[6],
                        'fecha_vencimiento': to_iso_date(row[7]) if row[7] else None
                    })

                return detalles

            except Exception as e:
                print(f"Error al obtener detalle de nota de remisión: {e}")
                return None
            finally:
                cur.close()
                con.close()


        def buscar_productos_con_stock(self, id_deposito, termino_busqueda):
            query = '''
                SELECT
                    i.codigo_item,                           -- 0
                    i.descripcion,                            -- 1
                    um.abreviatura AS unidad,                 -- 2
                    i.requiere_lote,                          -- 3
                    std.id AS id_lote,                        -- 4
                    COALESCE(std.lote, 'SIN LOTE') AS lote,  -- 5
                    std.fecha_vencimiento,                    -- 6
                    COALESCE(std.cantidad, 0) AS stock_actual,-- 7
                    std.id as id_registro_stock               -- 8 (mismo que 4, pero más claro)
                FROM
                    items AS i
                INNER JOIN
                    unidad_medida AS um ON i.id_unidad_medida = um.id
                INNER JOIN
                    stock_lote_deposito AS std ON std.items_codigo = i.codigo_item
                WHERE
                    std.deposito_id = %s 
                    AND std.cantidad > 0
                    AND (
                        CAST(i.codigo_item AS TEXT) ILIKE %s OR 
                        i.descripcion ILIKE %s
                    )
                ORDER BY
                    i.codigo_item, 
                    std.lote;
            '''
            
            parametro_busqueda = f"%{termino_busqueda}%"
            parametros = (id_deposito, parametro_busqueda, parametro_busqueda)
            
            conexion = Conexion()
            con = None
            cur = None
            
            try:
                con = conexion.getConexion()
                cur = con.cursor()
                
                cur.execute(query, parametros)
                rows = cur.fetchall()
                
                productos_dict = {}
                
                for row in rows:
                    codigo_item = row[0]
                    
                    if codigo_item not in productos_dict:
                        productos_dict[codigo_item] = {
                            'codigo_item': codigo_item,
                            'descripcion': row[1],
                            'unidad': row[2],
                            'requiere_lote': row[3],
                            'lotes': [] if row[3] else None,
                            'stock_actual': 0 if not row[3] else None,
                            # NO poner id_registro_stock aquí para productos con lote
                        }
                    
                    if row[3]:  # Si requiere lote
                        # CRÍTICO: Cada lote DEBE tener su propio id_registro_stock
                        lote_info = {
                            'id_lote': row[4],
                            'id_registro_stock': row[8],  # AQUÍ VA - cada lote tiene su ID único
                            'numero_lote': row[5],
                            'fecha_vencimiento': row[6].isoformat() if row[6] else None,
                            'stock_actual': float(row[7]) if row[7] else 0
                        }
                        productos_dict[codigo_item]['lotes'].append(lote_info)
                    else:  # Si no requiere lote
                        # Para productos sin lote, sí va directo en el producto
                        productos_dict[codigo_item]['id_registro_stock'] = row[8]
                        productos_dict[codigo_item]['stock_actual'] += float(row[7]) if row[7] else 0
                
                productos = list(productos_dict.values())
                return productos
                
            except Exception as e:
                print(f"Error en buscar_productos_con_stock: {e}")
                return []
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()
                    

        def confirmar_nota_remision(self, id_nota_remision, id_usuario, id_deposito_origen, id_deposito_destino, items):
            query_update_estado = '''
                UPDATE compra_nota_remision
                SET estado = %s,
                    fecha_aprobacion = now(),
                    id_usuario_aprobador = %s
                WHERE id_nota_remision = %s;
            '''
            conexion = None
            con = None
            cur = None

            try:
                conexion = Conexion()
                con = conexion.getConexion()
                con.autocommit = False
                cur = con.cursor()

                # Validar estado actual
                query_obtener_estado = '''
                    SELECT estado FROM compra_nota_remision WHERE id_nota_remision = %s;
                '''
                cur.execute(query_obtener_estado, (id_nota_remision,))
                estado_actual = cur.fetchone()
                if not estado_actual or estado_actual[0] != 'Pendiente':
                    raise Exception("Solo se pueden confirmar notas de remisión en estado 'Pendiente'.")

                # Procesar cada ítem recibido desde el frontend
                for item in items:
                    codigo_item = item['codigo_item']
                    cantidad_transferida = item['cantidad']
                    id_stock_lote_origen = item['id_registro_stock']
                    stock_origen_snapshot = item['stock_origen_snapshot']

                    # Obtener lote y fecha de vencimiento del lote origen
                    query_lote_info = '''
                        SELECT lote, fecha_vencimiento,compra_fac_id, proveedor_id FROM stock_lote_deposito
                        WHERE id = %s AND deposito_id = %s AND items_codigo = %s;
                    '''
                    cur.execute(query_lote_info, (id_stock_lote_origen, id_deposito_origen, codigo_item))
                    lote_info = cur.fetchone()
                    if not lote_info:
                        raise Exception(f"Lote no encontrado para el item {codigo_item}")
                    lote, fecha_vencimiento, compra_fac_id, proveedor_id = lote_info

                    # A. Restar del depósito origen
                    query_update_stock_origen = '''
                        UPDATE stock_lote_deposito
                        SET cantidad = cantidad - %s
                        WHERE id = %s AND deposito_id = %s AND items_codigo = %s;
                    '''
                    cur.execute(query_update_stock_origen, (
                        cantidad_transferida,
                        id_stock_lote_origen,
                        id_deposito_origen,
                        codigo_item
                    ))

                    # B. Sumar al depósito destino
                    query_update_stock_destino = '''
                        INSERT INTO stock_lote_deposito
                            (deposito_id, items_codigo, cantidad, lote, fecha_vencimiento, compra_fac_id, proveedor_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (deposito_id, items_codigo, lote) 
                        DO UPDATE SET 
                            cantidad = stock_lote_deposito.cantidad + EXCLUDED.cantidad;
                    '''
                   
                    cur.execute(query_update_stock_destino, (
                        id_deposito_destino,
                        codigo_item,
                        cantidad_transferida,
                        lote,
                        fecha_vencimiento,
                        compra_fac_id,
                        proveedor_id
                    ))


                # Actualizar estado y otros datos
                nuevo_estado = 'Confirmado'
                cur.execute(query_update_estado, (
                    nuevo_estado,
                    id_usuario,
                    id_nota_remision
                ))

                con.commit()
                return {'success': True}

            except Exception as e:
                if con:
                    con.rollback()
                return {'success': False, 'error': str(e)}

            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()