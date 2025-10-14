from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO

class AjusteStockDao:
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
                std.id as id_registro_stock,              -- 8
                std.precio_compra,                        -- 9
                std.compra_fac_id,                        -- 10
                std.proveedor_id,                         -- 11
                p.razon_social as proveedor_nombre,       -- 12
                std.fecha_compra                          -- 13
            FROM
                items AS i
            INNER JOIN
                unidad_medida AS um ON i.id_unidad_medida = um.id
            INNER JOIN
                stock_lote_deposito AS std ON std.items_codigo = i.codigo_item
            LEFT JOIN
                proveedor AS p ON std.proveedor_id = p.id_proveedor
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
                    }
                
                if row[3]:  # Si requiere lote
                    lote_info = {
                        'id_lote': row[4],
                        'id_registro_stock': row[8],
                        'numero_lote': row[5],
                        'fecha_vencimiento': row[6].isoformat() if row[6] else None,
                        'stock_actual': float(row[7]) if row[7] else 0,
                        'precio_compra': float(row[9]) if row[9] else 0,
                        'compra_fac_id': row[10],
                        'proveedor_id': row[11],
                        'proveedor_nombre': row[12],
                        'fecha_compra': row[13].isoformat() if row[13] else None
                    }
                    productos_dict[codigo_item]['lotes'].append(lote_info)
                else:  # Si no requiere lote
                    productos_dict[codigo_item]['id_registro_stock'] = row[8]
                    productos_dict[codigo_item]['stock_actual'] += float(row[7]) if row[7] else 0
                    productos_dict[codigo_item]['precio_compra'] = float(row[9]) if row[9] else 0
                    productos_dict[codigo_item]['compra_fac_id'] = row[10]
                    productos_dict[codigo_item]['proveedor_id'] = row[11]
                    productos_dict[codigo_item]['proveedor_nombre'] = row[12]
                    productos_dict[codigo_item]['fecha_compra'] = row[13].isoformat() if row[13] else None
            
            productos = list(productos_dict.values())
            return productos
            
        except Exception as e:
            print(f"Error en buscar_productos_con_stock: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def obtener_stock_lotes_por_producto_deposito(self, id_deposito, items_codigo):
        query = '''
            SELECT 
                sld.id, 
                sld.items_codigo, 
                i.descripcion as item_descripcion, 
                i.presentacion,
                sld.lote, 
                sld.deposito_id, 
                d.descripcion as deposito_nombre,
                sld.cantidad, 
                sld.fecha_vencimiento, 
                sld.precio_compra,
                sld.compra_fac_id, 
                sld.proveedor_id, 
                p.razon_social as proveedor_nombre,
                sld.fecha_compra
            FROM 
                stock_lote_deposito sld
            JOIN 
                items i ON sld.items_codigo = i.codigo_item
            JOIN 
                depositos d ON sld.deposito_id = d.id
            LEFT JOIN 
                proveedor p ON sld.proveedor_id = p.id_proveedor
            WHERE 
                sld.deposito_id = %s 
                AND sld.items_codigo = %s 
                AND sld.cantidad > 0
            ORDER BY 
                sld.fecha_vencimiento ASC NULLS LAST
        '''

        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            cur.execute(query, (id_deposito, items_codigo))
            rows = cur.fetchall()
            
            lotes = []
            for row in rows:
                lotes.append({
                    'id': row[0],
                    'items_codigo': row[1],
                    'descripcion': row[2],
                    'presentacion': row[3],
                    'lote': row[4],
                    'deposito_id': row[5],
                    'deposito_nombre': row[6],
                    'cantidad': float(row[7]) if row[7] else 0,
                    'fecha_vencimiento': to_iso_date(row[8]) if row[8] else None,
                    'precio_compra': float(row[9]) if row[9] else 0,
                    'compra_fac_id': row[10],
                    'proveedor_id': row[11],
                    'proveedor_nombre': row[12],
                    'fecha_compra': to_iso_date(row[13]) if row[13] else None
                })
            
            return lotes
            
        except Exception as e:
            print(f"Error en obtener_stock_lotes_por_producto_deposito: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def guardar_ajuste_stock(self, data):
            query_insert_ajuste = '''
                INSERT INTO ajuste_stock (
                    fecha,
                    motivo_id,
                    tipo_ajuste,
                    observacion,
                    usuario_creador_id,
                    estado_id,
                    deposito_id
                ) VALUES (now(), %s, %s, %s, %s, %s, %s)
                RETURNING id_ajuste;
            '''

            query_insert_detalle = '''
                INSERT INTO detalle_ajuste_stock (
                    ajuste_id,
                    stock_lote_deposito_id,
                    cantidad_stock,
                    cantidad_ajustar,
                    cantidad_nueva,
                    costo_unitario,
                    observacion_detalle
                ) VALUES (%s, %s, %s, %s, %s, %s, %s);
            '''
            
            # Nueva consulta para actualizar el stock
            query_update_stock = '''
                UPDATE stock_lote_deposito
                SET cantidad = %s
                WHERE id = %s;
            '''

            conexion = None
            con = None
            cur = None

            try:
                conexion = Conexion()
                con = conexion.getConexion()
                con.autocommit = False
                cur = con.cursor()

                # Extraer datos del ajuste
                motivo_id = data.get('id_motivo_ajuste')
                tipo_ajuste = data.get('tipo_ajuste', 'E')  # Valor por defecto si no se envía
                observacion = data.get('observaciones', '')
                usuario_creador_id = data.get('usuario_creador_id')
                estado_id = 3  # Cambiado a 3 (aprobado)
                id_deposito = data.get('id_deposito')

                # Validar que ningún ítem quedará con stock negativo
                for detalle in data.get('items', []):
                    cantidad_stock = float(detalle.get('stock_actual_snapshot', 0))
                    cantidad_ajustar = float(detalle.get('cantidad_ajuste', 0))
                    cantidad_nueva = cantidad_stock + cantidad_ajustar
                    
                    # Validar stock negativo
                    if cantidad_nueva < 0:
                        item_codigo = detalle.get('codigo_item', 'desconocido')
                        mensaje_error = f"El ítem {item_codigo} quedaría con stock negativo ({cantidad_nueva}). Operación cancelada."
                        return {'success': False, 'error': mensaje_error}

                # Verificar si es una actualización o nuevo registro
                id_ajuste = int(data.get('id_ajuste', 0))
                if id_ajuste != 0:
                    # Es una actualización
                    query_update_ajuste = '''
                        UPDATE ajuste_stock SET
                            fecha_modificacion = now(),
                            motivo_id = %s,
                            tipo_ajuste = %s,
                            observacion = %s,
                            usuario_modificador_id = %s,
                            estado_id = %s
                        WHERE id_ajuste = %s;
                    '''
                    usuario_modificador_id = data.get('usuario_modificador_id')
                    cur.execute(query_update_ajuste, (
                        motivo_id, tipo_ajuste, observacion,
                         usuario_modificador_id, estado_id, id_ajuste
                    ))

                    # Eliminar detalles existentes
                    query_delete_detalles = '''
                        DELETE FROM detalle_ajuste_stock
                        WHERE ajuste_id = %s;
                    '''
                    cur.execute(query_delete_detalles, (id_ajuste,))
                else:
                    # Es un nuevo registro
                    cur.execute(query_insert_ajuste, (
                        motivo_id, tipo_ajuste, observacion,
                         usuario_creador_id, estado_id, id_deposito
                    ))
                    id_ajuste = cur.fetchone()[0]

                # Preparar detalles y actualizaciones de stock
                detalles = []
                actualizaciones_stock = []
                
                for detalle in data.get('items', []):
                    id_stock_lote = detalle.get('id_registro_stock')
                    cantidad_stock = float(detalle.get('stock_actual_snapshot', 0))
                    cantidad_ajustar = float(detalle.get('cantidad_ajuste', 0))
                    cantidad_nueva = cantidad_stock + cantidad_ajustar
                    
                    detalles.append((
                        id_ajuste,
                        id_stock_lote,
                        cantidad_stock,
                        cantidad_ajustar,
                        cantidad_nueva,
                        float(detalle.get('costo_unitario', 0)),
                        detalle.get('observacion_detalle', '')
                    ))
                    
                    # Agregar actualización del stock a la lista
                    actualizaciones_stock.append((
                        cantidad_nueva,
                        id_stock_lote
                    ))

                # Insertar detalles
                execute_batch(cur, query_insert_detalle, detalles)
                
                # Actualizar stock directamente
                execute_batch(cur, query_update_stock, actualizaciones_stock)

                con.commit()
                return {'success': True, 'id_ajuste': id_ajuste}

            except Exception as e:
                if con:
                    con.rollback()
                print(f"Error en guardar_ajuste_stock: {e}")
                import traceback
                traceback.print_exc()
                return {'success': False, 'error': str(e)}

            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()

    def consultar_ajustes_stock(self):
        query = '''
             SELECT
                a.id_ajuste,
                a.fecha,
                a.fecha_modificacion,
                m.descripcion as motivo,
                a.tipo_ajuste,           
                CASE 
                    WHEN a.tipo_ajuste = 'E' THEN 'Entrada'
                    WHEN a.tipo_ajuste = 'S' THEN 'Salida'
                    ELSE 'Desconocido'
                END as tipo_ajuste_desc,
                a.observacion,
                uc.username as usuario_creador,
                um.username as usuario_modificador,
                e.descripcion as estado,
                a.estado_id,
                a.deposito_id,
                d2.descripcion as nombre_deposito,
                COUNT(d.id_detalle) as cantidad_items,
                SUM(CASE WHEN a.tipo_ajuste = 'E' THEN d.cantidad_ajustar 
                        ELSE -d.cantidad_ajustar END) as total_ajustado
            FROM
                ajuste_stock a
            JOIN
                motivo_ajuste m ON a.motivo_id = m.id_motivo
            JOIN
                estados e ON a.estado_id = e.id
            JOIN
                usuarios uc ON a.usuario_creador_id = uc.id_usuario
            LEFT JOIN
                usuarios um ON a.usuario_modificador_id = um.id_usuario
            LEFT JOIN
                detalle_ajuste_stock d ON a.id_ajuste = d.ajuste_id
            left join depositos d2 on d2.id = a.deposito_id 
            GROUP BY
                a.id_ajuste, a.fecha, a.fecha_modificacion,
                m.descripcion, a.tipo_ajuste, a.observacion, 
                uc.username, um.username, e.descripcion, a.estado_id,
                 a.deposito_id,
                d2.descripcion 
            ORDER BY
                a.fecha desc;
        '''

        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            cur.execute(query)
            rows = cur.fetchall()
            
            ajustes = []
            for row in rows:
                ajustes.append({
                    'id_ajuste': row[0],
                    'fecha_ajuste': to_iso_date(row[1]) if row[1] else None,
                    'fecha_modificacion': to_iso_date(row[2]) if row[2] else None,
                    'motivo_descripcion': row[3],
                    'tipo_ajuste': row[4],
                    'tipo_ajuste_desc': row[5],
                    'observacion': row[6],
                    'usuario_creador': row[7],
                    'usuario_modificador': row[8],
                    'estado_descripcion': row[9],
                    'estado_id': row[10],
                    'deposito_id': row[11],
                    'nombre_deposito': row[12],
                    'cantidad_items': row[13],
                    'total_ajustado': float(row[14]) if row[14] else 0,
                    'nro_ajuste': f"AJS-{str(row[0]).zfill(6)}"
                })
            
            return ajustes
        
        except Exception as e:
            print(f"Error en consultar_ajustes_stock: {e}")
            import traceback
            traceback.print_exc()
            return None
        
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def obtener_detalle_ajuste(self, id_ajuste):
        # Query para obtener cabecera del ajuste
        query_cabecera = '''
            SELECT
                a.id_ajuste,
                a.fecha,
                a.fecha_modificacion,
                a.motivo_id,
                m.descripcion as motivo_desc,
                a.tipo_ajuste,
                CASE 
                    WHEN a.tipo_ajuste = 'E' THEN 'Entrada'
                    WHEN a.tipo_ajuste = 'S' THEN 'Salida'
                    ELSE 'Desconocido'
                END as tipo_ajuste_desc,
                a.observacion,
                a.usuario_creador_id,
                uc.username as usuario_creador,
                a.usuario_modificador_id,
                um.username as usuario_modificador,
                a.estado_id,
                e.descripcion as estado_desc,
                d.sucursal_id as id_sucursal,
                a.deposito_id
            FROM
                ajuste_stock a
            JOIN
                motivo_ajuste m ON a.motivo_id = m.id_motivo
            JOIN
                estados e ON a.estado_id = e.id
            JOIN
                usuarios uc ON a.usuario_creador_id = uc.id_usuario
                join depositos d on d.id = a.deposito_id 
            LEFT JOIN
                usuarios um ON a.usuario_modificador_id = um.id_usuario
            WHERE
                a.id_ajuste = %s;
        '''
        
        # Query para obtener los detalles
        query_detalles = '''
                 SELECT
                d.id_detalle,
                d.ajuste_id,
                d.stock_lote_deposito_id,
                s.items_codigo,
                i.descripcion as producto_desc,
                um.abreviatura as presentacion,
                s.lote,
                s.deposito_id,
                dep.descripcion as deposito_desc,
                d.cantidad_stock,
                d.cantidad_ajustar,
                d.cantidad_nueva,
                d.costo_unitario,
                d.observacion_detalle,
                s.fecha_vencimiento
            FROM
                detalle_ajuste_stock d
            JOIN
                stock_lote_deposito s ON d.stock_lote_deposito_id = s.id
            JOIN
                items i ON s.items_codigo = i.codigo_item
            join
                depositos dep ON s.deposito_id = dep.id
            join 
            	unidad_medida um on um.id = i.id_unidad_medida 
            WHERE
                d.ajuste_id = %s
            ORDER BY
                d.id_detalle;
        '''

        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener datos de cabecera
            cur.execute(query_cabecera, (id_ajuste,))
            row_cabecera = cur.fetchone()
            
            if not row_cabecera:
                return None
                
            cabecera = {
                    'id_ajuste': row_cabecera[0],                    # a.id_ajuste
                    'fecha': to_iso_date(row_cabecera[1]) if row_cabecera[1] else None,  # a.fecha
                    'fecha_modificacion': to_iso_date(row_cabecera[2]) if row_cabecera[2] else None,  # a.fecha_modificacion
                    'motivo_id': row_cabecera[3],                    # a.motivo_id
                    'motivo_desc': row_cabecera[4],                  # m.descripcion
                    'tipo_ajuste': row_cabecera[5],                  # a.tipo_ajuste
                    'tipo_ajuste_desc': row_cabecera[6],             # CASE tipo_ajuste_desc
                    'observacion': row_cabecera[7],                  # a.observacion
                    'usuario_creador_id': row_cabecera[8],           # a.usuario_creador_id
                    'usuario_creador': row_cabecera[9],              # uc.username
                    'usuario_modificador_id': row_cabecera[10],      # a.usuario_modificador_id
                    'usuario_modificador': row_cabecera[11],         # um.username
                    'estado_id': row_cabecera[12],                   # a.estado_id
                    'estado_desc': row_cabecera[13],                 # e.descripcion
                    'id_sucursal': row_cabecera[14],                 # s.id_sucursal
                    'deposito_id': row_cabecera[15], # a.deposito_id
                    'nro_ajuste': f"AJS-{str(row_cabecera[0]).zfill(6)}"     
                }
            
            # Obtener detalles
            cur.execute(query_detalles, (id_ajuste,))
            rows_detalles = cur.fetchall()
            
            detalles = []
            for row in rows_detalles:
                detalles.append({
                    'id_detalle': row[0],
                    'ajuste_id': row[1],
                    'stock_lote_deposito_id': row[2],
                    'items_codigo': row[3],
                    'producto_desc': row[4],
                    'presentacion': row[5],
                    'lote': row[6],
                    'deposito_id': row[7],
                    'deposito_desc': row[8],
                    'cantidad_stock': float(row[9]) if row[9] else 0,
                    'cantidad_ajustar': float(row[10]) if row[10] else 0,
                    'cantidad_nueva': float(row[11]) if row[11] else 0,
                    'costo_unitario': float(row[12]) if row[12] else 0,
                    'observacion_detalle': row[13],
                    'fecha_vencimiento': to_iso_date(row[14]) if row[14] else None
                })
                
            return {
                'cabecera': cabecera,
                'detalles': detalles
            }
            
        except Exception as e:
            print(f"Error en obtener_detalle_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return None
        
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def confirmar_ajuste(self, id_ajuste, id_usuario, items):
        query_update_estado = '''
            UPDATE ajuste_stock
            SET estado_id = 2, -- Asumiendo 2 para Confirmado
                fecha_modificacion = now(),
                usuario_modificador_id = %s
            WHERE id_ajuste = %s;
        '''

        conexion = None
        con = None
        cur = None

        try:
            conexion = Conexion()
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            # Verificar estado actual del ajuste
            query_verificar = '''
                SELECT 
                    a.estado_id, 
                    a.tipo_ajuste 
                FROM 
                    ajuste_stock a
                WHERE 
                    a.id_ajuste = %s;
            '''
            cur.execute(query_verificar, (id_ajuste,))
            resultado = cur.fetchone()
            
            if not resultado:
                raise Exception("Ajuste de stock no encontrado")
            
            estado_id, tipo_ajuste = resultado
            
            if estado_id != 1:  # Si no está en estado pendiente (asumiendo 1 = Pendiente)
                raise Exception("Solo se pueden confirmar ajustes en estado 'Pendiente'")
                
            # Procesar cada ítem del ajuste
            for item in items:
                stock_lote_deposito_id = item.get('stock_lote_deposito_id')
                cantidad_ajustar = float(item.get('cantidad_ajustar', 0))
                
                # Actualizar el stock según tipo de ajuste
                if tipo_ajuste == 'E':  # Entrada - incremento
                    query_update_stock = '''
                        UPDATE stock_lote_deposito
                        SET cantidad = cantidad + %s
                        WHERE id = %s;
                    '''
                    cur.execute(query_update_stock, (abs(cantidad_ajustar), stock_lote_deposito_id))
                else:  # Salida - decremento
                    # Verificar que haya stock suficiente
                    query_verificar_stock = '''
                        SELECT cantidad FROM stock_lote_deposito WHERE id = %s;
                    '''
                    cur.execute(query_verificar_stock, (stock_lote_deposito_id,))
                    stock_actual = float(cur.fetchone()[0])
                    
                    if stock_actual < abs(cantidad_ajustar):
                        raise Exception("Stock insuficiente para realizar el ajuste de salida")
                        
                    # Restar cantidad
                    query_update_stock = '''
                        UPDATE stock_lote_deposito
                        SET cantidad = cantidad - %s
                        WHERE id = %s;
                    '''
                    cur.execute(query_update_stock, (abs(cantidad_ajustar), stock_lote_deposito_id))
                
                # Aquí podrías registrar en una tabla de histórico de movimientos si existe
            
            # Actualizar estado del ajuste a confirmado
            cur.execute(query_update_estado, (id_usuario, id_ajuste))
            
            con.commit()
            return {'success': True}
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en confirmar_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}
            
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def anular_ajuste(self, id_ajuste, id_usuario):
            motivo_anulacion = "Ajuste anulado"
            query_update_estado = '''
                UPDATE ajuste_stock
                SET estado_id = 14, -- Estado 14 para Anulado
                    fecha_modificacion = now(),
                    usuario_modificador_id = %s,
                    observacion = CASE
                        WHEN observacion IS NULL OR observacion = '' THEN %s
                        ELSE observacion || ' | Anulado: ' || %s
                    END
                WHERE id_ajuste = %s;
            '''

            # Consulta para obtener los detalles del ajuste
            query_obtener_detalles = '''
                SELECT stock_lote_deposito_id, cantidad_stock, cantidad_ajustar, cantidad_nueva
                FROM detalle_ajuste_stock
                WHERE ajuste_id = %s;
            '''
            
            # Consulta para revertir el stock
            query_update_stock = '''
                UPDATE stock_lote_deposito
                SET cantidad = %s
                WHERE id = %s;
            '''

            conexion = None
            con = None
            cur = None

            try:
                conexion = Conexion()
                con = conexion.getConexion()
                con.autocommit = False
                cur = con.cursor()

                # Verificar estado actual del ajuste
                query_verificar = '''
                    SELECT estado_id FROM ajuste_stock WHERE id_ajuste = %s;
                '''
                cur.execute(query_verificar, (id_ajuste,))
                resultado = cur.fetchone()
                
                if not resultado:
                    raise Exception("Ajuste de stock no encontrado")
                
                estado_id = resultado[0]
                
                if estado_id == 14:  # Si ya está anulado (estado 14)
                    raise Exception("El ajuste ya se encuentra anulado")
                
                # Obtener los detalles del ajuste para revertir el stock
                cur.execute(query_obtener_detalles, (id_ajuste,))
                detalles = cur.fetchall()
                
                # Revertir el stock para cada detalle
                actualizaciones_stock = []
                for detalle in detalles:
                    stock_lote_deposito_id = detalle[0]
                    cantidad_stock_original = detalle[1]  # Stock antes del ajuste
                    
                    # Agregamos la actualización para devolver el stock a su valor original
                    actualizaciones_stock.append((
                        cantidad_stock_original,  # Revertimos al stock original
                        stock_lote_deposito_id
                    ))
                
                # Actualizar el estado a anulado
                cur.execute(query_update_estado, (id_usuario, motivo_anulacion, motivo_anulacion, id_ajuste))
                
                # Ejecutar las actualizaciones de stock
                if actualizaciones_stock:
                    execute_batch(cur, query_update_stock, actualizaciones_stock)
                
                con.commit()
                return {'success': True}
                
            except Exception as e:
                if con:
                    con.rollback()
                print(f"Error en anular_ajuste: {e}")
                import traceback
                traceback.print_exc()
                return {'success': False, 'error': str(e)}
                
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()

    def validar_stock_nota_credito(self, items_solicitados, id_factura):
        """
        Valida si hay stock suficiente para la nota de crédito
        y calcula cómo se distribuirá el descuento entre depósitos
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            resultado = {
                'success': True,
                'stock_suficiente': True,
                'errores': [],
                'detalle_afectacion': []
            }
            
            for item_solicitado in items_solicitados:
                item_id = item_solicitado['item_id']
                cantidad_solicitada = float(item_solicitado['cantidad_solicitada'])
                descripcion = item_solicitado.get('descripcion', 'Item sin descripción')
                
                print(f"DEBUG: Procesando item_id={item_id}, cantidad={cantidad_solicitada}")
                
                # CORREGIDO: Obtener información del item específico desde la factura original
                query_item_factura = '''
                    SELECT df.item_id as codigo_item, i.descripcion, i.requiere_lote
                    FROM compra_detalle_fac df
                    INNER JOIN items i ON df.item_id = i.codigo_item
                    WHERE df.compra_fac_id = %s 
                    AND df.item_id = %s
                    LIMIT 1
                '''
                
                print(f"DEBUG: Buscando item_id={item_id} en compra_fac_id={id_factura}")
                cur.execute(query_item_factura, (id_factura, item_id))
                item_info = cur.fetchone()
                print(f"DEBUG: Resultado query_item_factura: {item_info}")
                
                if not item_info:
                    print(f"ERROR: No se encontró item {item_id} en factura {id_factura}")
                    resultado['errores'].append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_solicitada': cantidad_solicitada,
                        'stock_actual': 0
                    })
                    resultado['stock_suficiente'] = False
                    continue
                
                codigo_item = item_info[0]
                descripcion_real = item_info[1]
                requiere_lote = item_info[2]
                
                print(f"DEBUG: Item encontrado - codigo_item={codigo_item}, descripcion={descripcion_real}, requiere_lote={requiere_lote}")
                
                # NUEVO: Primero obtener el/los lotes de esta factura específica
                if requiere_lote:
                    query_lotes_factura = '''
                        SELECT DISTINCT sld.lote
                        FROM stock_lote_deposito sld
                        WHERE sld.items_codigo = %s 
                        AND sld.compra_fac_id = %s
                        AND sld.lote IS NOT NULL
                    '''
                    
                    print(f"DEBUG: Obteniendo lotes de la factura {id_factura} para item {codigo_item}")
                    cur.execute(query_lotes_factura, (codigo_item, id_factura))
                    lotes_factura = cur.fetchall()
                    
                    print(f"DEBUG: Lotes encontrados en la factura: {[lote[0] for lote in lotes_factura]}")
                    
                    if not lotes_factura:
                        print(f"ERROR: No se encontraron lotes para item {codigo_item} en factura {id_factura}")
                        resultado['errores'].append({
                            'item_id': item_id,
                            'descripcion': descripcion_real,
                            'cantidad_solicitada': cantidad_solicitada,
                            'stock_actual': 0
                        })
                        resultado['stock_suficiente'] = False
                        continue
                    
                    # Ahora buscar TODO el stock de esos lotes específicos (en todos los depósitos)
                    registros_stock = []
                    
                    for lote_row in lotes_factura:
                        lote_numero = lote_row[0]
                        print(f"DEBUG: Buscando stock del lote {lote_numero} en todos los depósitos")
                        
                        query_stock_lote = '''
                            SELECT 
                                sld.deposito_id,
                                d.descripcion as deposito_nombre,
                                sld.id as id_registro_stock,
                                sld.lote,
                                sld.fecha_vencimiento,
                                COALESCE(sld.cantidad, 0) as stock_actual,
                                sld.compra_fac_id
                            FROM stock_lote_deposito sld
                            INNER JOIN depositos d ON sld.deposito_id = d.id
                            WHERE sld.items_codigo = %s 
                            AND sld.cantidad > 0
                            AND sld.lote = %s  AND sld.compra_fac_id = %s
                            ORDER BY sld.fecha_vencimiento ASC, sld.fecha_compra ASC
                        '''
                        
                        cur.execute(query_stock_lote, (codigo_item, lote_numero, id_factura))
                        registros_lote = cur.fetchall()
                        print(f"DEBUG: Encontrados {len(registros_lote)} registros para lote {lote_numero}")
                        
                        for reg in registros_lote:
                            print(f"  - Depósito: {reg[1]}, Stock: {reg[5]}, Lote: {reg[3]}")
                            registros_stock.append(reg)
                    
                    print(f"DEBUG: Total registros stock encontrados: {len(registros_stock)}")
                    
                else:
                    # Para items sin lote, usar la consulta original
                    query_stock = '''
                        SELECT 
                            sld.deposito_id,
                            d.descripcion as deposito_nombre,
                            sld.id as id_registro_stock,
                            'SIN LOTE' as lote,
                            NULL as fecha_vencimiento,
                            COALESCE(sld.cantidad, 0) as stock_actual,
                            sld.compra_fac_id
                        FROM stock_lote_deposito sld
                        INNER JOIN depositos d ON sld.deposito_id = d.id
                        WHERE sld.items_codigo = %s 
                        AND sld.cantidad > 0
                        AND sld.compra_fac_id = %s
                        ORDER BY sld.fecha_compra ASC
                    '''
                    
                    print(f"DEBUG: Ejecutando query_stock SIN LOTE con codigo_item={codigo_item}, id_factura={id_factura}")
                    cur.execute(query_stock, (codigo_item, id_factura))
                    registros_stock = cur.fetchall()
                    
                    print(f"DEBUG: Registros stock encontrados: {len(registros_stock)}")
                    for i, reg in enumerate(registros_stock):
                        print(f"  Registro {i+1}: deposito_id={reg[0]}, deposito={reg[1]}, stock={reg[5]}")
                
                # Calcular stock total disponible
                stock_total = sum(float(reg[5]) for reg in registros_stock)
                print(f"DEBUG: Stock total calculado: {stock_total}")
                
                if stock_total < cantidad_solicitada:
                    print(f"ERROR: Stock insuficiente. Disponible: {stock_total}, Solicitado: {cantidad_solicitada}")
                    resultado['errores'].append({
                        'item_id': item_id,
                        'descripcion': descripcion_real,
                        'cantidad_solicitada': cantidad_solicitada,
                        'stock_actual': stock_total
                    })
                    resultado['stock_suficiente'] = False
                    continue
                
                # Calcular distribución de descuento (FIFO - First In, First Out)
                afectaciones_deposito = []
                cantidad_restante = cantidad_solicitada
                
                print(f"DEBUG: Iniciando distribución FIFO para {cantidad_solicitada} unidades")
                
                for i, registro in enumerate(registros_stock):
                    if cantidad_restante <= 0:
                        break
                    
                    deposito_id = registro[0]
                    deposito_nombre = registro[1]
                    id_registro_stock = registro[2]
                    lote = registro[3]
                    stock_actual = float(registro[5])
                    
                    # Calcular cuánto descontar de este registro
                    cantidad_a_descontar = min(cantidad_restante, stock_actual)
                    stock_final = stock_actual - cantidad_a_descontar
                    cantidad_restante -= cantidad_a_descontar
                    
                    print(f"  Afectación {i+1}: Depósito {deposito_nombre}, Stock actual: {stock_actual}, A descontar: {cantidad_a_descontar}, Stock final: {stock_final}")
                    
                    afectaciones_deposito.append({
                        'deposito_id': deposito_id,
                        'deposito_nombre': deposito_nombre,
                        'id_registro_stock': id_registro_stock,
                        'lote': lote,
                        'stock_actual': stock_actual,
                        'cantidad_a_descontar': cantidad_a_descontar,
                        'stock_final': stock_final
                    })
                
                print(f"DEBUG: Distribución completada. Cantidad restante: {cantidad_restante}")
                
                resultado['detalle_afectacion'].append({
                    'item_id': item_id,
                    'codigo_item': codigo_item,
                    'descripcion': descripcion_real,
                    'cantidad_solicitada': cantidad_solicitada,
                    'stock_total_actual': stock_total,
                    'afectaciones_deposito': afectaciones_deposito
                })
            
            print(f"DEBUG: Validación completada. Stock suficiente: {resultado['stock_suficiente']}")
            return resultado
            
        except Exception as e:
            print(f"Error en validar_stock_nota_credito: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': 'Error interno al validar stock',
                'stock_suficiente': False,
                'errores': [],
                'detalle_afectacion': []
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def validar_stock_item_individual(self, item_id, cantidad_solicitada, id_factura):
        """
        Validación individual de stock para mostrar advertencias en tiempo real
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            print(f"DEBUG Individual: item_id={item_id}, cantidad={cantidad_solicitada}, factura={id_factura}")
            
            # CORREGIDO: Obtener código del item específico
            query_item = '''
                SELECT df.item_id as codigo_item
                FROM compra_detalle_fac df
                WHERE df.compra_fac_id = %s 
                AND df.item_id = %s
                LIMIT 1
            '''
            cur.execute(query_item, (id_factura, item_id))
            item_info = cur.fetchone()
            
            if not item_info:
                print(f"ERROR Individual: Item {item_id} no encontrado en factura {id_factura}")
                return {
                    'success': False,
                    'message': 'Item no encontrado'
                }
            
            codigo_item = item_info[0]
            print(f"DEBUG Individual: codigo_item encontrado: {codigo_item}")
            
            # Obtener stock total disponible
            query_stock = '''
                SELECT COALESCE(SUM(sld.cantidad), 0) as stock_total
                FROM stock_lote_deposito sld
                WHERE sld.items_codigo = %s 
                AND sld.cantidad > 0
                AND sld.compra_fac_id = %s
            '''
            
            cur.execute(query_stock, (codigo_item, id_factura))

            stock_total = float(cur.fetchone()[0])
            
            print(f"DEBUG Individual: stock_total encontrado: {stock_total}")
            
            return {
                'success': True,
                'stock_suficiente': stock_total >= cantidad_solicitada,
                'stock_actual': stock_total
            }
            
        except Exception as e:
            print(f"Error en validar_stock_item_individual: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': 'Error al validar stock'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()



    