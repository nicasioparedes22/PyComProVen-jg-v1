from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,fecha_hora_actual_gmt
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item

from datetime import datetime



class FacturaCompraDAO:
    def get_timbrado_by_prove(self, id_proveedor):
        query = '''
            SELECT 
            id_timbrado, 
            id_proveedor, 
            nro_timbrado, 
            fecha_inicio, 
            fecha_vencimiento, 
            nro_resolucion, 
            activo
        FROM public.proveedor_timbrados
        WHERE id_proveedor =  %s
        AND now()::date BETWEEN fecha_inicio AND fecha_vencimiento
        AND activo = true; '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc = []
        try:
            cur.execute(query, (id_proveedor,))
            rows = cur.fetchall()
            if not rows:
                return None
            dicc = [{
                'id_timbrado': row[0],
                'id_proveedor': row[1],
                'nro_timbrado': row[2],
                'fecha_inicio': to_iso_date(row[3]),
                'fecha_vencimiento': to_iso_date(row[4]),
                'nro_resolucion': row[5],
                'activo': row[6]
            } for row in rows]

        except psycopg2.Error as e:
            print(f"Error al obtener timbrado por ID: {e}")
            dicc = []
        finally:
            cur.close()
            con.close()
        return dicc
    
    def get_ordenes_compra_fact_por_by_id(self, id_orden_compra):
        """Método para obtener orden de compra por ID con estructura completa para el frontend"""
        
        # === CONSULTA PRINCIPAL DE LA ORDEN DE COMPRA ===
        query_oc = '''
        SELECT 
            oc.id_orden_compra,
            oc.nro_documento,
            oc.fecha_emision,
            oc.fecha_entrega,
            oc.proveedor_id,
            oc.sucursal_id,
            oc.condicion_pago_id,
            oc.cantidad_cuotas,
            oc.metodo_pago_id,
            oc.cotizacion_proveedor_id,
            oc.estado_id,
            -- Datos del proveedor
            p.razon_social,
            p.ruc,
            e.descripcion as estado_descripcion
        FROM orden_compra oc
        INNER JOIN proveedores p ON oc.proveedor_id = p.id_proveedor
        INNER JOIN estados e ON oc.estado_id = e.id
        WHERE oc.id_orden_compra = %s
        '''
        

        # === CONSULTA DE LA COTIZACIÓN RELACIONADA ===
        query_cotizacion = '''
        SELECT 
            cp.id_cotizacion_proveedor,
            cp.nro_presupuesto,
            cp.fecha_entrega,
            p.id_proveedor as proveedor_id,
            p.razon_social,
            p.ruc
        FROM cotizacion_proveedor cp
        INNER JOIN proveedores p ON cp.proveedor_id = p.id_proveedor
        WHERE cp.id_cotizacion_proveedor = %s
        '''

        # === CONSULTA DEL DETALLE DE LA ORDEN DE COMPRA ===
        query_detalle = '''
        SELECT 
            ocd.items_codigo as codigo_item,
            i.descripcion,
            ocd.cantidad,
            ocd.precio_unitario,
            um.descripcion as unidad_medida,
            um.id as id_unidad_medida,
            imp.porcentaje,
            imp.id as id_impuesto,
            um.abreviatura,
            imp.factor_aplicacion,
            imp.divisor_incluido 
        FROM orden_compra_detalle ocd
        INNER JOIN items i ON ocd.items_codigo = i.codigo_item
        INNER JOIN unidad_medida um ON i.id_unidad_medida = um.id
        INNER JOIN impuestos imp ON ocd.impuesto_item_id = imp.id
        WHERE ocd.orden_compra_id = %s
        ORDER BY ocd.items_codigo
        '''

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        
        try:
            # === EJECUTAR CONSULTA PRINCIPAL ===
            cur.execute(query_oc, (id_orden_compra,))
            oc_data = cur.fetchone()
            
            if not oc_data:
                return None

            # === EJECUTAR CONSULTA DE COTIZACIÓN ===
            cur.execute(query_cotizacion, (oc_data[9],))  # oc_data[9] es cotizacion_proveedor_id
            cotizacion_data = cur.fetchone()

            if not cotizacion_data:
                return None

            # === EJECUTAR CONSULTA DE DETALLE ===
            cur.execute(query_detalle, (id_orden_compra,))
            detalle_rows = cur.fetchall()
              # fecha actual con hora 
            fecha_actual, hora = fecha_hora_actual_gmt(-3)

            # === ESTRUCTURAR LA RESPUESTA ===
            
            # Formatear datos de cotización
            cotizacion = {
                'id_cotizacion_proveedor': cotizacion_data[0],
                'nro_presupuesto': cotizacion_data[1],
                'fecha_entrega': to_iso_date(cotizacion_data[2]) if cotizacion_data[2] else '',
                'proveedor_id': cotizacion_data[3],
                'razon_social': cotizacion_data[4],
                'ruc': cotizacion_data[5]
            }

            # Formatear detalle de la OC
            detalle_oc = []
            for row in detalle_rows:
                detalle_oc.append({
                    'codigo_item': row[0],
                    'descripcion': row[1],
                    'cantidad_cotizada': float(row[2]) if row[2] else 0.0,  # Tu JS espera este nombre
                    'precio_unitario': float(row[3]) if row[3] else 0.0,
                    'unidad_medida': row[4],
                    'id_unidad_medida': row[5],
                    'porcentaje': float(row[6]) if row[6] else 0.0,
                    'id_impuesto': row[7],
                    'abreviatura': row[8],
                    'cantidad_recibida': float(row[2]) if row[2] else 0.0,  # Tu JS espera este nombre
                    'fecha_actual': fecha_actual,
                    'factor_aplicacion': float(row[9]) if row[9] else 0.0,
                    'divisor_incluido': float(row[10]) if row[10] else 0.0  #
                })
          
            

            # Estructura final de respuesta que coincide con tu JavaScript
            response_data = {
                'id_orden_compra': oc_data[0],
                'numero_documento': oc_data[1],
                'fecha_emision': to_iso_date(oc_data[2]) if oc_data[2] else '',
                'fecha_entrega': to_iso_date(oc_data[3]) if oc_data[3] else '',
                'sucursal_id_seleccionada': oc_data[5],
                'id_condicion_pago': oc_data[6],
                'cuotas': oc_data[7],
                'id_metodo_pago': oc_data[8],
                'cotizacion': cotizacion,
                'detalle_oc': detalle_oc,
                'id_estado': oc_data[10],
                'estado_descripcion': oc_data[13],
                'fecha_actual': fecha_actual,
                'hora_actual': hora
            }

            return response_data

        except Exception as e:
            print(f"Error al obtener orden de compra por ID: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

## listar todas las facturas
    def get_depositos_activos(self, id_sucu):
        query = '''
            select d.id, d.descripcion as nombre, s.nombre_sucursal as sucursal from depositos d 
                join sucursales s ON d.sucursal_id = d.sucursal_id where  d.sucursal_id = %s
            '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc = []
        try:
            cur.execute(query, (id_sucu,))
            rows = cur.fetchall()
            if not rows:
                return None
            dicc = [{
                'id': row[0],
                'nombre': row[1],
                'sucursal': row[2]
            } for row in rows]
            
        except psycopg2.Error as e:
            print(f"Error al obtener depositos: {e}")
            dicc = []
        finally:
            cur.close()
            con.close()
        return dicc
    
    def registrar_factura(self, data,id_usuario,username_logeado):
        '''inserar factura compra'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            
            # 1) calcular totales recorrer por detalles 
            total_compra = 0.0
            total_iva_compra = 0.0
            total_descuento = 0.0

            TIPO_DOCUMENTO_ID = 5   
            ESTADO_INICIAL_ID = 7    # ID para 'Generado', según tu tabla de estados
            detalles_para_insercion = []

            for item in data['items']:
                    # Llama a la función para obtener los valores calculados
                    resultados = calcular_impuesto_item(item)
                    
                    # Acumula los totales
                    total_compra += resultados['total']
                    total_iva_compra += resultados['monto_iva']
                    
                    # Prepara los datos para la inserción
                    detalles_para_insercion.append((
                        item['codigo_item'],
                        item['cantidad_recibida'],
                        item['precio_unitario'],
                        resultados['total'],  # Usa el total redondeado
                        resultados['monto_iva'],  # Usa el IVA redondeado
                        item['lote'],
                        item['fecha_vencimiento'],
                        item['porcentaje']
                    ))

                # Redondea los totales finales para la cabecera de la factura
            total_compra_final = total_compra
            total_iva_compra_final = total_iva_compra
            total_descuento_final = total_descuento

            # 2) Insertar la cabecera en la tabla compra_fac
            sql_compra_fac = """
            INSERT INTO public.compra_fac (
                proveedor_id, timbrado_id, nro_factura, fecha_emision, fecha_recepcion,
                total, total_iva, total_descuento, orden_compra_id, sucursal_id,
                usuario_creacion_id, creacion_fecha, creacion_hora, estado_id,
                condicion_pago_id, cantidad_cuotas, metodo_pago_id, tipo_documento_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
            """ 
            current_date = datetime.now().strftime('%Y-%m-%d')
            current_time = datetime.now().strftime('%H:%M:%S') 
            
            datos_fac = (
                data['id_proveedor'], data['id_timbrado'], data['nro_factura'], 
                data['fecha_emision'], data['fecha_recepcion'], total_compra_final,
                total_iva_compra_final, total_descuento_final, data['id_orden_compra'],
                data['id_sucursal'], id_usuario, current_date, current_time,
                ESTADO_INICIAL_ID, data['id_condicion_pago'], data['cantidad_cuotas'],
                data['id_metodo_pago'], TIPO_DOCUMENTO_ID
            )
            cur.execute(sql_compra_fac, datos_fac)
            id_compra_fac = cur.fetchone()[0]

            # 3) Insertar los detalles de forma masiva
            sql_detalle = """
            INSERT INTO public.compra_detalle_fac (
                compra_fac_id, item_id, cantidad, precio_unitario,
                valor_total, iva, lote, fecha_vencimiento, porcentaje_impuesto
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            detalles_final = [(id_compra_fac,) + detalle for detalle in detalles_para_insercion]

            execute_batch(cur, sql_detalle, detalles_final)
            con.commit()
            return {"success": True, "message": "Factura registrada con éxito.", "nro_factura": data['nro_factura']}
        except (Exception, psycopg2.Error) as error:
            con.rollback()
            print("Error al registrar la factura:", error)
            return {"success": False, "message": str(error), "nro_factura": None}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()







    

          