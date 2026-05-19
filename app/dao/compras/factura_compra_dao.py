from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,fecha_hora_actual_gmt
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta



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
            imp.divisor_incluido,
            i.requiere_lote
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
                    'divisor_incluido': float(row[10]) if row[10] else 0.0 , #
                    'requiere_lote': row[11]  # Asumiendo que es booleano en la DB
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
    
    def get_depositos_activos_sin_depo_produccion(self, id_sucu):
            query = '''
                select d.id, d.descripcion as nombre, s.nombre_sucursal as sucursal from depositos d 
                    join sucursales s ON d.sucursal_id = d.sucursal_id where  d.sucursal_id = %s
                    and d.id != 4;  -- Excluir depósito de producción (ajusta el ID según tu configuración)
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
    
    def verificar_factura_existente(self, nro_factura, id_proveedor):
        """Verifica si ya existe una factura con el mismo número para el proveedor dado"""
        query = '''
            SELECT COUNT(*) 
            FROM compra_fac 
            WHERE nro_factura = %s AND proveedor_id = %s AND estado_id != 14;  -- Excluir facturas anuladas (ajusta el ID según tu tabla de estados)
        '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (nro_factura, id_proveedor))
            count = cur.fetchone()[0]
            return count > 0  # Retorna True si existe al menos una factura
        except psycopg2.Error as e:
            print(f"Error al verificar existencia de factura: {e}")
            return False  # En caso de error, asumimos que no existe
        finally:
            cur.close()
            con.close()
    
    def registrar_factura(self, data, id_usuario, username_logeado):
        '''insertar factura compra con cuentas a pagar y libro de compras'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # 1) calcular totales recorrer por detalles
            total_compra = 0.0
            total_iva_compra = 0.0
            total_descuento = 0.0
            sin_oc = bool(data.get('sin_oc', False)) 
            ESTADO_INICIAL_ID = 15
            detalles_para_insercion = []
            condicion_pago_id = int(data['id_condicion_pago']) if data.get('id_condicion_pago') else 1
            cantidad_cuotas_str = str(data.get('cantidad_cuotas')) if data.get('cantidad_cuotas') else None
            intervalo_dias_str = str(data.get('intervalo_dias')) if data.get('intervalo_dias') else None
            metodo_pago_id = int(data['id_metodo_pago']) if data.get('id_metodo_pago') else 6

            cantidad_cuotas_int = int(data.get('cantidad_cuotas')) if data.get('cantidad_cuotas') else None
            intervalo_dias_int = int(data.get('intervalo_dias')) if data.get('intervalo_dias') else 0

            for item in data['items']:
                resultados = calcular_impuesto_item(item)

                total_compra += resultados['total']
                total_iva_compra += resultados['monto_iva']

                detalles_para_insercion.append((
                    item['codigo_item'],
                    item['cantidad_recibida'],
                    item['precio_unitario'],
                    resultados['total'],
                    resultados['monto_iva'],
                    item['lote'],
                    item['fecha_vencimiento'],
                    item['porcentaje'],
                    item.get('es_item_adicional', False)
                ))

            total_compra_final = total_compra
            total_iva_compra_final = total_iva_compra
            total_descuento_final = total_descuento

            # 2) Insertar cabecera en compra_fac
            sql_compra_fac = """
            INSERT INTO public.compra_fac (
                proveedor_id,
                nro_timbrado,
                fecha_vigencia_timbrado,
                fecha_vencimiento_timbrado,
                es_factura_electronica,
                nro_factura,
                fecha_emision,
                fecha_recepcion,
                total,
                total_iva,
                total_descuento,
                orden_compra_id,
                sucursal_id,
                usuario_creacion_id,
                creacion_fecha,
                creacion_hora,
                estado_id,
                condicion_pago_id,
                cantidad_cuotas,
                metodo_pago_id,
                intervalo_dias
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            RETURNING id;
            """

            current_date = datetime.now().strftime('%Y-%m-%d')
            current_time = datetime.now().strftime('%H:%M:%S')

            datos_fac = (
                data['id_proveedor'],
                data.get('nro_timbrado'),
                data.get('fecha_vigencia_timbrado'),
                data.get('fecha_vencimiento_timbrado'),
                data.get('es_factura_electronica', False),
                data['nro_factura'],
                data['fecha_emision'],
                data['fecha_emision'],
                total_compra_final,
                total_iva_compra_final,
                total_descuento_final,
                None if sin_oc else data.get('id_orden_compra'),                
                data['id_sucursal'],
                id_usuario,
                current_date,
                current_time,
                ESTADO_INICIAL_ID,
                condicion_pago_id,
                cantidad_cuotas_str,
                metodo_pago_id,
                intervalo_dias_str
            )

            cur.execute(sql_compra_fac, datos_fac)
            id_compra_fac = cur.fetchone()[0]

            # 3) Insertar detalles
            sql_detalle = """
            INSERT INTO public.compra_detalle_fac (
                compra_fac_id, item_id, cantidad, precio_unitario,
                valor_total, iva, lote, fecha_vencimiento, porcentaje_impuesto, es_item_adicional
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            detalles_final = [(id_compra_fac,) + detalle for detalle in detalles_para_insercion]
            execute_batch(cur, sql_detalle, detalles_final)

            # 4) Cambiar estado de la orden de compra a FACTURADO
            if not sin_oc:
                id_estado_oc = 16
                sql_compra_factura = """
                UPDATE public.orden_compra
                SET estado_id = %s
                WHERE id_orden_compra = %s
                """
                cur.execute(sql_compra_factura, (id_estado_oc, data['id_orden_compra']))

            # 5) Insertar en cuentas_a_pagar
            # 5) Insertar directamente en cuentas_a_pagar_detalle
            fecha_emision_dt = datetime.strptime(data['fecha_emision'], '%Y-%m-%d')

            sql_cuotas = """
            INSERT INTO public.cuentas_a_pagar_detalle (
                factura_id,
                fecha_emision,
                fecha_vencimiento,
                cantidad_cuotas,
                intervalo_dias,
                monto_total,
                numero_cuota,
                monto_cuota,
                monto_pagado,
                saldo_pendiente,
                estado,
                usuario_creacion_id,
                observacion_saldo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """

            cuotas_data = []
            print(f">>> [CUOTAS DEBUG] condicion_pago_id={condicion_pago_id!r} tipo={type(condicion_pago_id).__name__}")
            print(f">>> [CUOTAS DEBUG] cantidad_cuotas_int={cantidad_cuotas_int!r}")
            print(f">>> [CUOTAS DEBUG] intervalo_dias_int={intervalo_dias_int!r}")
            print(f">>> [CUOTAS DEBUG] evaluacion: {condicion_pago_id == 2}, {bool(cantidad_cuotas_int)}, {bool(intervalo_dias_int)}, {cantidad_cuotas_int > 1 if cantidad_cuotas_int else False}")
            if condicion_pago_id == 2 and cantidad_cuotas_int and intervalo_dias_int and cantidad_cuotas_int > 1:
                monto_por_cuota = round(total_compra_final / cantidad_cuotas_int, 2)

                for i in range(cantidad_cuotas_int):
                    fecha_cuota = fecha_emision_dt + timedelta(days=intervalo_dias_int * (i + 1))
                    cuotas_data.append((
                        id_compra_fac,                          # factura_id
                        data['fecha_emision'],                 # fecha_emision
                        fecha_cuota.strftime('%Y-%m-%d'),      # fecha_vencimiento
                        cantidad_cuotas_int,                   # cantidad_cuotas
                        intervalo_dias_int,                    # intervalo_dias
                        total_compra_final,                    # monto_total
                        i + 1,                                 # numero_cuota
                        monto_por_cuota,                       # monto_cuota
                        0,                                     # monto_pagado
                        monto_por_cuota,                       # saldo_pendiente
                        'PENDIENTE',                           # estado
                        id_usuario,                            # usuario_creacion_id
                        None                                   # observacion_saldo
                    ))
            else:
                cuotas_data.append((
                    id_compra_fac,              # factura_id
                    data['fecha_emision'],      # fecha_emision
                    data['fecha_emision'],      # fecha_vencimiento
                    1,                          # cantidad_cuotas
                    0,                          # intervalo_dias
                    total_compra_final,         # monto_total
                    1,                          # numero_cuota
                    total_compra_final,         # monto_cuota
                    0,                          # monto_pagado
                    total_compra_final,         # saldo_pendiente
                    'PENDIENTE',                # estado
                    id_usuario,                 # usuario_creacion_id
                    None                        # observacion_saldo
                ))

            execute_batch(cur, sql_cuotas, cuotas_data)
        

            # 7) Insertar en libro_compras
            resultados_items = [calcular_impuesto_item(item) for item in data['items']]

            gravadas_10 = sum(
                resultados['total'] - resultados['monto_iva']
                for item, resultados in zip(data['items'], resultados_items)
                if item['porcentaje'] == 10
            )

            gravadas_5 = sum(
                resultados['total'] - resultados['monto_iva']
                for item, resultados in zip(data['items'], resultados_items)
                if item['porcentaje'] == 5
            )

            iva_10 = sum(
                resultados['monto_iva']
                for item, resultados in zip(data['items'], resultados_items)
                if item['porcentaje'] == 10
            )

            iva_5 = sum(
                resultados['monto_iva']
                for item, resultados in zip(data['items'], resultados_items)
                if item['porcentaje'] == 5
            )

            sql_libro_compras = """
            INSERT INTO public.libro_compras (
                periodo,
                compra_fac_id,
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
                usuario_creacion_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """

            partes_factura = data['nro_factura'].split('-')
            establecimiento = partes_factura[0]
            punto_expedicion = partes_factura[1]
            numero_documento = partes_factura[2]
            periodo = data['fecha_emision'][:7]

            datos_libro = (
                periodo,
                id_compra_fac,
                data['id_proveedor'],
                establecimiento,
                punto_expedicion,
                numero_documento,
                data['fecha_emision'],
                gravadas_10,
                gravadas_5,
                0,
                iva_10,
                iva_5,
                total_compra_final,
                data['id_condicion_pago'],
                id_usuario
            )
            cur.execute(sql_libro_compras, datos_libro)

            # 8) Actualizar stock
            sql_stock = """
            INSERT INTO public.stock_lote_deposito (
                items_codigo, lote, deposito_id, cantidad, fecha_vencimiento,
                compra_fac_id, proveedor_id, precio_compra, fecha_compra
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """

            stock_data = []
            for item in data['items']:
                cantidad_redondeada = round(float(item['cantidad_recibida']), 2)
                stock_data.append((
                    item['codigo_item'],
                    item['lote'],
                    item['id_deposito'],
                    cantidad_redondeada,
                    item['fecha_vencimiento'],
                    id_compra_fac,
                    data['id_proveedor'],
                    item['precio_unitario'],
                    data['fecha_emision']
                ))

            execute_batch(cur, sql_stock, stock_data)

            con.commit()
            return {
                "success": True,
                "message": "Factura registrada con éxito.",
                "nro_factura": data['nro_factura'],
                "id_compra_fac": id_compra_fac
            }

        except psycopg2.errors.UniqueViolation:
            return {
                "success": False,
                "message": "No se pudo guardar. El producto ya existe en ese depósito con el mismo número de lote.",
                "nro_factura": None
            }

        except (Exception, psycopg2.Error) as error:
            return {
                "success": False,
                "message": str(error),
                "nro_factura": None
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def registrar_factura_anterior(self, data, id_usuario, username_logeado):
        '''insertar factura compra con cuentas a pagar y libro de compras'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            
            # 1) calcular totales recorrer por detalles 
            total_compra = 0.0
            total_iva_compra = 0.0
            total_descuento = 0.0

            TIPO_DOCUMENTO_ID = 5   
            ESTADO_INICIAL_ID = 15    # ID para 'Vigente', según tu tabla de estados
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
                        item['porcentaje'],
                        item.get('es_item_adicional', False)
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
                condicion_pago_id, cantidad_cuotas, metodo_pago_id, tipo_documento_id, intervalo_dias
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                data['id_metodo_pago'], TIPO_DOCUMENTO_ID, data['intervalo_dias']
            )
            cur.execute(sql_compra_fac, datos_fac)
            id_compra_fac = cur.fetchone()[0]

            # 3) Insertar los detalles de forma masiva
            sql_detalle = """
            INSERT INTO public.compra_detalle_fac (
                compra_fac_id, item_id, cantidad, precio_unitario,
                valor_total, iva, lote, fecha_vencimiento, porcentaje_impuesto,es_item_adicional
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            detalles_final = [(id_compra_fac,) + detalle for detalle in detalles_para_insercion]
            execute_batch(cur, sql_detalle, detalles_final)

            # modificar el estado de la orden de compra a "FACTURADO"
            id_estado_oc = 16  # Ajusta este ID según tu tabla de estados
            sql_compra_facura = """ 
            UPDATE public.orden_compra set estado_id = %s where id_orden_compra = %s
            """
            cur.execute(sql_compra_facura, (id_estado_oc, data['id_orden_compra']))
            # fin modificacion estado orden de compra

            # 4) INSERTAR EN CUENTAS_A_PAGAR
            sql_cuentas_pagar = """
            INSERT INTO public.cuentas_a_pagar (
                factura_id, proveedor_id, numero_documento, fecha_emision, fecha_vencimiento,
                condicion_pago_id, metodo_pago_id, cantidad_cuotas, intervalo_dias,
                monto_total, saldo_pendiente, estado, usuario_creacion_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
            """
            
            # Calcular fecha de vencimiento (para la primera cuota)
            fecha_emision = datetime.strptime(data['fecha_emision'], '%Y-%m-%d')
            intervalo_dias = data.get('intervalo_dias')
            cantidad_cuotas = data.get('cantidad_cuotas')

            # Calcular fecha de vencimiento de la primera cuota
            if not cantidad_cuotas or cantidad_cuotas == 1 or intervalo_dias is None:
                fecha_vencimiento = fecha_emision  # misma fecha para al contado
            else:
                fecha_vencimiento = fecha_emision + timedelta(days=intervalo_dias)

            datos_cuenta_pagar = (
                id_compra_fac, data['id_proveedor'], data['nro_factura'],
                data['fecha_emision'], fecha_vencimiento.strftime('%Y-%m-%d'),
                data['id_condicion_pago'], data['id_metodo_pago'], 
                data['cantidad_cuotas'], data['intervalo_dias'],
                total_compra_final, total_compra_final, 'PENDIENTE', id_usuario
            )
            cur.execute(sql_cuentas_pagar, datos_cuenta_pagar)
            id_cuenta_pagar = cur.fetchone()[0]

            # 5) INSERTAR DETALLE DE CUOTAS (si es a crédito)
            if data['id_condicion_pago'] == 2 and data['cantidad_cuotas'] > 1:  # Crédito
                sql_cuotas = """
                INSERT INTO public.cuentas_a_pagar_detalle (
                    cuenta_a_pagar_id, numero_cuota, fecha_vencimiento, 
                    monto_cuota, saldo_pendiente
                ) VALUES (%s, %s, %s, %s, %s);
                """
                
                monto_por_cuota = total_compra_final / data['cantidad_cuotas']
                cuotas_data = []
                
                for i in range(data['cantidad_cuotas']):
                    fecha_cuota = fecha_emision + timedelta(days=data['intervalo_dias'] * i)
                    cuotas_data.append((
                        id_cuenta_pagar,
                        i + 1,
                        fecha_cuota.strftime('%Y-%m-%d'),
                        monto_por_cuota,
                        monto_por_cuota
                    ))
                
                execute_batch(cur, sql_cuotas, cuotas_data)

            # 6) INSERTAR EN LIBRO_COMPRAS
            # Calcular importes por IVA
            gravadas_10 = sum(resultados['total'] - resultados['monto_iva'] 
                            for item, resultados in zip(data['items'], [calcular_impuesto_item(item) for item in data['items']]) 
                            if item['porcentaje'] == 10)
            
            gravadas_5 = sum(resultados['total'] - resultados['monto_iva'] 
                            for item, resultados in zip(data['items'], [calcular_impuesto_item(item) for item in data['items']]) 
                            if item['porcentaje'] == 5)
            
            iva_10 = sum(resultados['monto_iva'] 
                        for item, resultados in zip(data['items'], [calcular_impuesto_item(item) for item in data['items']]) 
                        if item['porcentaje'] == 10)
            
            iva_5 = sum(resultados['monto_iva'] 
                    for item, resultados in zip(data['items'], [calcular_impuesto_item(item) for item in data['items']]) 
                    if item['porcentaje'] == 5)

            sql_libro_compras = """
            INSERT INTO public.libro_compras (
                periodo, compra_fac_id, proveedor_id, tipo_documento_id,
                establecimiento, punto_expedicion, numero_documento, fecha_emision,
                gravadas_10, gravadas_5, exentas, iva_10, iva_5, total_operacion,
                condicion_pago_id, usuario_creacion_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            # Parsear número de factura
            partes_factura = data['nro_factura'].split('-')
            establecimiento = partes_factura[0]
            punto_expedicion = partes_factura[1]
            numero_documento = partes_factura[2]
            
            # Período YYYY-MM
            periodo = data['fecha_emision'][:7]  # Toma solo YYYY-MM
            
            datos_libro = (
                periodo, id_compra_fac, data['id_proveedor'], TIPO_DOCUMENTO_ID,
                establecimiento, punto_expedicion, numero_documento, data['fecha_emision'],
                gravadas_10, gravadas_5, 0, iva_10, iva_5, total_compra_final,
                data['id_condicion_pago'], id_usuario
            )
            cur.execute(sql_libro_compras, datos_libro)

            # 7) ACTUALIZAR STOCK (si tienes la tabla stock_lote_deposito)
            sql_stock = """
            INSERT INTO public.stock_lote_deposito (
                items_codigo, lote, deposito_id, cantidad, fecha_vencimiento,
                compra_fac_id, proveedor_id, precio_compra, fecha_compra
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            stock_data = []
            for item in data['items']:
                cantidad_redondeada = round(float(item['cantidad_recibida']), 2)  # Redondear aquí a 2 decimales
                stock_data.append((
                    item['codigo_item'],           # items_codigo
                    item['lote'],                  # lote
                    item['id_deposito'],           # deposito_id  
                    cantidad_redondeada ,     # cantidad
                    item['fecha_vencimiento'],     # fecha_vencimiento
                    id_compra_fac,                 # compra_fac_id
                    data['id_proveedor'],          # proveedor_id
                    item['precio_unitario'],       # precio_compra
                    data['fecha_emision']          # fecha_compra
                ))

            
            execute_batch(cur, sql_stock, stock_data)

            con.commit()
            return {
                "success": True, 
                "message": "Factura registrada con éxito.", 
                "nro_factura": data['nro_factura'],
                "id_compra_fac": id_compra_fac,
                "id_cuenta_pagar": id_cuenta_pagar
            }
            
        except psycopg2.errors.UniqueViolation as error:
            user_message = "No se pudo guardar. El producto ya existe en ese depósito con el mismo número de lote."
            return {"success": False, "message": user_message, "nro_factura": None}

        # Atrapamos cualquier otro error de la base de datos o del programa
        except (Exception, psycopg2.Error) as error:
            return {"success": False, "message": str(error), "nro_factura": None}
        
        finally:
            if cur:
                cur.close()
            if con:
                con.close()





#copia original
    def registrar_factura_v1(self, data,id_usuario,username_logeado):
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
                condicion_pago_id, cantidad_cuotas, metodo_pago_id, tipo_documento_id, intervalo_dias
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                data['id_metodo_pago'], TIPO_DOCUMENTO_ID, data['intervalo_dias']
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




# Agregar estos métodos a tu clase FacturaCompraDAO

    
    def get_facturas_con_estado_pago(self):
        """Obtener todas las facturas registradas con información de pagos"""
        query = '''
            SELECT 
                cf.id,
                cf.nro_factura,
                cf.fecha_emision,
                cf.fecha_recepcion,
                cf.total,
                p.ruc AS ruc_proveedor,
                p.razon_social AS razon_social_proveedor,
                CASE 
                    WHEN e.descripcion = 'Anulado' THEN 'ANULADA'
                    ELSE 'VIGENTE'
                END AS estado_factura,
                COALESCE(cp.monto_pagado, 0) AS monto_pagado,
                COALESCE(cp.saldo_pendiente, cf.total) AS saldo_pendiente,
                cf.orden_compra_id,
                cf.sucursal_id,
                cf.creacion_fecha,
                p.id_proveedor
            FROM compra_fac cf
            INNER JOIN proveedores p 
                ON cf.proveedor_id = p.id_proveedor
            INNER JOIN estados e 
                ON cf.estado_id = e.id
            LEFT JOIN (
                SELECT 
                    factura_id,
                    SUM(COALESCE(monto_pagado, 0)) AS monto_pagado,
                    SUM(COALESCE(saldo_pendiente, 0)) AS saldo_pendiente
                FROM cuentas_a_pagar_detalle
                GROUP BY factura_id
            ) cp 
                ON cf.id = cp.factura_id
            ORDER BY cf.fecha_emision DESC, cf.creacion_fecha DESC
        '''

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        facturas = []

        try:
            cur.execute(query)
            rows = cur.fetchall()

            for row in rows:
                facturas.append({
                    'id': row[0],
                    'nro_factura': row[1],
                    'fecha_emision': to_iso_date(row[2]) if row[2] else '',
                    'fecha_recepcion': to_iso_date(row[3]) if row[3] else None,
                    'total': float(row[4]) if row[4] else 0.0,
                    'ruc_proveedor': row[5],
                    'razon_social_proveedor': row[6],
                    'estado_factura': row[7],
                    'monto_pagado': float(row[8]) if row[8] else 0.0,
                    'saldo_pendiente': float(row[9]) if row[9] else 0.0,
                    'orden_compra_id': row[10],
                    'sucursal_id': row[11],
                    'creacion_fecha': to_iso_date(row[12]) if row[12] else '',
                    'id_proveedor': row[13],
                })

        except psycopg2.Error as e:
            print(f"Error al obtener facturas: {e}")
            facturas = []
        finally:
            cur.close()
            con.close()

        return facturas


    def validar_puede_anular(self, factura_id):
        """Validar si una factura puede ser anulada según normativa SET Paraguay"""
        query = '''
            SELECT 
                cf.id,
                cf.nro_factura,
                cf.total,
                e.descripcion as estado_factura,
                COALESCE(cp.monto_pagado, 0) as monto_pagado,
                COALESCE(cp.saldo_pendiente, cf.total) as saldo_pendiente,
                p.razon_social
            FROM compra_fac cf
            INNER JOIN estados e ON cf.estado_id = e.id
            INNER JOIN proveedores p ON cf.proveedor_id = p.id_proveedor
            LEFT JOIN cuentas_a_pagar_detalle cp ON cf.id = cp.factura_id
            WHERE cf.id = %s
        '''
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        
        try:
            cur.execute(query, (factura_id,))
            row = cur.fetchone()
            
            if not row:
                return {
                    'puede_anular': False,
                    'tipo_proceso': 'ERROR',
                    'mensaje': 'Factura no encontrada',
                    'normativa_set': False
                }
            
            estado_factura = row[3]
            monto_pagado = float(row[4]) if row[4] else 0.0
            
            # Verificar si ya está anulada
            if estado_factura == 'Anulado':
                return {
                    'puede_anular': False,
                    'tipo_proceso': 'YA_ANULADA',
                    'mensaje': 'La factura ya está anulada',
                    'normativa_set': True
                }
            
            # Verificar si tiene pagos realizados (normativa SET)
            if monto_pagado > 0:
                return {
                    'puede_anular': False,
                    'tipo_proceso': 'NOTA_CREDITO',
                    'mensaje': f'Normativa SET: Factura con pagos realizados (₲{monto_pagado:,.0f}) requiere Nota de Crédito',
                    'normativa_set': True,
                    'monto_pagado': monto_pagado,
                    'requiere_nota_credito': True
                }
            # verificar si tiene nota de credito
            query_nc = """
                SELECT COUNT(*) 
                FROM compra_nota_credito nc
                INNER JOIN estados es ON nc.estado_id = es.id
                WHERE nc.id_factura_compra_original = %s
                AND es.id != 14;
            """
            cur.execute(query_nc, (factura_id,))
            tiene_nc = cur.fetchone()[0]

            if tiene_nc > 0:
                return {
                    'puede_anular': False,
                    'tipo_proceso': 'CON_NOTA_CREDITO',
                    'mensaje': 'No se puede anular esta factura porque tiene una Nota de Crédito asociada activa.',
                    'normativa_set': True,
                    'requiere_nota_credito': True
                }
            
            # Puede anularse directamente
            return {
                'puede_anular': True,
                'tipo_proceso': 'ANULACION_DIRECTA',
                'mensaje': 'Factura sin pagos - Puede anularse directamente según normativa SET',
                'normativa_set': True,
                'factura_info': {
                    'nro_factura': row[1],
                    'total': float(row[2]),
                    'proveedor': row[6]
                }
            }
        
        except psycopg2.Error as e:
            print(f"Error al validar anulación: {e}")
            return {
                'puede_anular': False,
                'tipo_proceso': 'ERROR',
                'mensaje': f'Error al validar factura: {str(e)}',
                'normativa_set': False
            }
        finally:
            cur.close()
            con.close()

    def get_detalle_factura_por_id(self, factura_id):
        """Obtener detalle completo de una factura específica"""
        query = '''
            SELECT  distinct
            cf.id, cf.nro_factura, cf.fecha_emision, cf.fecha_recepcion,
            cf.total, cf.total_iva, cf.total_descuento,
            p.razon_social, p.ruc,
            e.descripcion as estado,
            0 as monto_pagado, 
            0 as saldo_pendiente,
            cdf.item_id, cdf.cantidad, cdf.precio_unitario,
            cdf.valor_total, cdf.iva, cdf.lote, cdf.fecha_vencimiento,
            i.descripcion as item_descripcion,
            oc.nro_documento as nro_oc,
            cp2.descripcion as condicion_pago_descripcion,
            cdf.iva as iva_item,
            i2.descripcion as descripcion_iva,
            i2.porcentaje,
            i2.factor_aplicacion,
            i2.divisor_incluido,
            cf.id as id_detalle_fc_original
        FROM compra_fac cf
        INNER JOIN proveedores p ON cf.proveedor_id = p.id_proveedor
        INNER JOIN estados e ON cf.estado_id = e.id
        LEFT JOIN orden_compra oc ON oc.id_orden_compra = cf.orden_compra_id
        LEFT JOIN cuentas_a_pagar_detalle cp ON cf.id = cp.factura_id
        LEFT JOIN compra_detalle_fac cdf ON cf.id = cdf.compra_fac_id
        INNER JOIN items i ON cdf.item_id = i.codigo_item
        INNER JOIN impuestos i2 ON i2.id = i.id_impuesto 
        LEFT JOIN condiciones_pago cp2 ON cp2.id_condicion_pago = cf.condicion_pago_id 
        WHERE cf.id = %s
        ORDER BY cdf.item_id;
        '''
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        
        try:
            cur.execute(query, (factura_id,))
            rows = cur.fetchall()
            
            if not rows:
                return None
            
            # Estructurar datos de cabecera (primer registro)
            primer_row = rows[0]
            factura_detalle = {
                'cabecera': {
                    'id': primer_row[0],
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
                    'condicion_pago_descripcion': primer_row[21] if primer_row[21] else None
                },
                'items': []
            }
            
            # Agregar items
            for row in rows:
                if row[12]:  # Si tiene item_id
                    factura_detalle['items'].append({
                            'item_id': row[12],
                            'cantidad': float(row[13]),
                            'precio_unitario': float(row[14]),
                            'valor_total': float(row[15]),
                            'iva': float(row[16]),
                            'lote': row[17],
                            'fecha_vencimiento': to_iso_date(row[18]) if row[18] else None,
                            'descripcion': row[19],
                            'iva_item': float(row[22]) if row[22] else 0.0,
                            'descripcion_iva': row[23] if row[23] else None,
                            'porcentaje': float(row[24]) if row[24] else 0.0,
                            'factor_aplicacion': float(row[25]) if row[25] else 0.0,
                            'divisor_incluido': float(row[26]) if row[26] else 0.0,
                            'id_detalle_fc_original':  row[27],
                    })
            
            return factura_detalle
        
        except psycopg2.Error as e:
            print(f"Error al obtener detalle de factura: {e}")
            return None
        finally:
            cur.close()
            con.close()

    def get_proveedores_con_facturas(self):
        """Obtener lista de proveedores que tienen facturas registradas para filtros"""
        query = '''
            SELECT DISTINCT 
                p.id_proveedor,
                p.ruc,
                p.razon_social,
                COUNT(cf.id) as total_facturas,
                sum(cf.total) as monto_total,
                cf.nro_factura,
                cf.fecha_emision,
                cf.id as id_factura
            FROM proveedores p
            INNER JOIN compra_fac cf ON p.id_proveedor = cf.proveedor_id
            GROUP BY p.id_proveedor, p.ruc, p.razon_social, cf.nro_factura
              ,cf.fecha_emision, cf.id
            ORDER BY p.razon_social ASC
        '''
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        proveedores = []
        
        try:
            cur.execute(query)
            rows = cur.fetchall()
            
            for row in rows:
                proveedores.append({
                    'id': row[0],
                    'ruc': row[1],
                    'razon_social': row[2],
                    'texto_completo': f"{row[1]} - {row[2]}",
                    'total_facturas': row[3],
                    'monto_total': float(row[4]) if row[4] else 0.0,
                    'nro_documento': row[5],
                    'fecha_emision': to_iso_date(row[6]) if row[6] else '',
                    'id_factura': row[7]
                })
        
        except psycopg2.Error as e:
            print(f"Error al obtener proveedores: {e}")
            proveedores = []
        finally:
            cur.close()
            con.close()
        return proveedores



    def anular_factura(self, factura_id, motivo_anulacion, id_usuario, username_logeado):
        """Anular factura de compra (solo si no tiene pagos realizados)"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            con.autocommit = False

            # 1. Validar nuevamente que se puede anular
            validacion = self.validar_puede_anular(factura_id)
            if not validacion['puede_anular']:
                return {
                    'success': False,
                    'message': validacion['mensaje']
                }

            # 2. Obtener datos de la factura para reversiones
            query_factura = '''
                SELECT cf.nro_factura, cf.proveedor_id, cf.total, cf.orden_compra_id
                FROM compra_fac cf
                WHERE cf.id = %s
            '''
            cur.execute(query_factura, (factura_id,))
            factura_data = cur.fetchone()

            if not factura_data:
                return {'success': False, 'message': 'Factura no encontrada'}

            nro_factura = factura_data[0]
            id_orden_compra = factura_data[3]

            # 3. Actualizar estado de la factura a ANULADA
            ESTADO_ANULADO_ID = 14
            fecha_modificacion = datetime.now().strftime('%Y-%m-%d')

            sql_anular_factura = '''
                UPDATE compra_fac 
                SET estado_id = %s,
                    usuario_modificacion_id = %s,
                    fecha_modificacion = %s,
                    observacion = COALESCE(observacion || ' | ', '') || %s
                WHERE id = %s
            '''
            observacion_anulacion = f"ANULADA: {motivo_anulacion} - Usuario: {username_logeado} - Fecha: {fecha_modificacion}"

            cur.execute(sql_anular_factura, (
                ESTADO_ANULADO_ID,
                id_usuario,
                fecha_modificacion,
                observacion_anulacion,
                factura_id
            ))

            # 4. Anular cuentas a pagar directamente en detalle
            sql_anular_cuotas = '''
                UPDATE cuentas_a_pagar_detalle
                SET estado = 'ANULADA',
                    saldo_pendiente = 0,
                    usuario_modificacion_id = %s,
                    fecha_modificacion = %s
                WHERE factura_id = %s
                AND estado != 'PAGADA'
            '''
            cur.execute(sql_anular_cuotas, (id_usuario, fecha_modificacion, factura_id))

            # 5. Actualizar libro de compras
            sql_anular_libro = '''
                UPDATE libro_compras
                SET estado = 'ANULADA'
                WHERE compra_fac_id = %s
            '''
            cur.execute(sql_anular_libro, (factura_id,))

            # 6. Revertir movimientos de stock
            sql_revertir_stock = '''
                DELETE FROM stock_lote_deposito
                WHERE compra_fac_id = %s
            '''
            cur.execute(sql_revertir_stock, (factura_id,))

            # 7. Auditoría
            sql_log = '''
                INSERT INTO auditoria_facturas_compra (
                    factura_id, accion, motivo, usuario_id, username, fecha_accion
                ) VALUES (%s, %s, %s, %s, %s, %s)
            '''
            cur.execute(sql_log, (
                factura_id, 'ANULACION', motivo_anulacion,
                id_usuario, username_logeado, fecha_modificacion
            ))

            # 8. Actualizar orden de compra
            id_estado_oc = 13
            sql_compra_facura = """
            UPDATE public.orden_compra
            SET estado_id = %s
            WHERE id_orden_compra = %s
            """
            cur.execute(sql_compra_facura, (id_estado_oc, id_orden_compra))

            con.commit()

            return {
                'success': True,
                'message': f'Factura {nro_factura} anulada correctamente según normativa SET Paraguay',
                'nro_factura': nro_factura,
                'fecha_anulacion': fecha_modificacion,
                'usuario_anulacion': username_logeado
            }

        except psycopg2.Error as e:
            con.rollback()
            print(f"Error al anular factura: {e}")
            return {
                'success': False,
                'message': f'Error al anular factura: {str(e)}'
            }
        finally:
            cur.close()
            con.close()

    ## metodo get_facturas_compra_registradas
    def get_facturas_compra_registradas(self):
        """Obtener todas las facturas de compra registradas"""
        query = '''
            SELECT 
                cf.id,
                cf.nro_factura,
                cf.fecha_emision,
                cf.fecha_recepcion,
                cf.total,
                -- Información del proveedor
                p.ruc as ruc_proveedor,
                p.razon_social as razon_social_proveedor,
                -- Estado de la factura
                e.descripcion as estado_factura,
                 cf.estado_verificacion
            FROM compra_fac cf
            INNER JOIN proveedores p ON cf.proveedor_id = p.id_proveedor
            INNER JOIN estados e ON cf.estado_id = e.id
            ORDER BY cf.fecha_emision DESC, cf.creacion_fecha DESC
        '''
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        facturas = []
        
        try:
            cur.execute(query)
            rows = cur.fetchall()
            
            for row in rows:
                facturas.append({
                    'id_factura_compra': row[0],
                    'nro_factura': row[1],
                    'fecha_emision': to_iso_date(row[2]) if row[2] else '',
                    'fecha_recepcion': to_iso_date(row[3]) if row[3] else None,
                    'total': float(row[4]) if row[4] else 0.0,
                    'ruc_proveedor': row[5],
                    'razon_social_proveedor': row[6],
                    'estado_factura': row[7],
                    'estado_verificacion': row[8]
                })
        
        except psycopg2.Error as e:
            print(f"Error al obtener facturas: {e}")
            facturas = []
        finally:
            cur.close()
            con.close()
        
        return facturas

        

    def get_opciones_cuotas_intervalos(self):
        """Obtener valores permitidos de los ENUMs cantidad_cuotas e intervalo_dias"""
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # Obtener valores del ENUM cantidad_cuotas
            cur.execute("""
                SELECT enumlabel
                FROM pg_enum
                WHERE enumtypid = 'enum_cantidad_cuotas'::regtype
                ORDER BY enumsortorder;
            """)
            cuotas = [int(row[0]) for row in cur.fetchall()]

            # Obtener valores del ENUM intervalo_dias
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
                'cuotas': [2],
                'intervalos': [15]
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()