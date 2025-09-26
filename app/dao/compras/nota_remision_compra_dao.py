from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,fecha_hora_actual_gmt,from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta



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
                    compra_fac_id,
                    proveedor_id,
                    nro_remision_proveedor,
                    fecha_remision,
                    fecha_verificacion,
                    responsable_verificacion,
                    nro_guia_transporte,
                    observacion_general,
                    timbrado_id,
                    tipo_documento_id,
                    usuario_creacion,
                    fecha_creacion
                ) VALUES (%s, %s, %s, %s, %s, %s, %s,%s, %s, %s, %s, %s)
                RETURNING id;
            '''

            query_insert_detalle = '''
                INSERT INTO compra_nota_remision_detalle (
                    compra_nota_remision_id,
                    item_id,
                    codigo_item,
                    cantidad_facturada,
                    cantidad_fisica,
                    diferencia,
                    observacion
                ) VALUES (%s, %s, %s, %s, %s, %s, %s);
            '''

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            try:
                # Iniciar transacción
                con.autocommit = False

                # Insertar cabecera de nota de remisión
                fecha_actual = fecha_hora_actual_gmt()
                cur.execute(query_insert_remision, (
                    data['id_factura_compra'],
                    data['id_proveedor'],
                    data['nro_remision_proveedor'],
                    from_iso_date(data['fecha_remision']),
                    from_iso_date(data['fecha_verificacion']),
                    data['responsable_verificacion'],
                    data['nro_guia_transporte'],
                    data['observacion_general'],
                    data['timbrado_id'],
                    data['id_tipo_documento'],
                    data['username'],
                    fecha_actual
                ))
                id_nota_remision = cur.fetchone()[0]
                print(f"ID de nota de remisión insertada: {id_nota_remision}")  # Depuración
                # Preparar datos para inserción masiva de detalles
                detalles = []
                for item in data['detalle']:
                    diferencia = item['cantidad_fisica'] - item['cantidad_facturada']
                    detalles.append((
                        id_nota_remision,
                        item['id_item'],
                        item['codigo_item'],
                        item['cantidad_facturada'],
                        item['cantidad_fisica'],
                        diferencia,
                        item.get('observacion', None)
                    ))
                    print(f"Detalle a insertar: {detalles[-1]}")  # Depuración
                # Insertar detalles de nota de remisión
                execute_batch(cur, query_insert_detalle, detalles)
                # Confirmar transacción
                con.commit()
                return {'success': True}
            except Exception as e:
                con.rollback()
                print(f"Error al guardar verificación de remisión: {e}")
                return {'success': False, 'error': str(e)}
            finally:
                cur.close()
                con.close()