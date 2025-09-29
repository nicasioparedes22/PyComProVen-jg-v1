from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date,from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, redondear_guaranies

class OrdenDeCompraDAO:
    def get_pedidos_proveedor_sin_presupuesto(self):
        pass

    def get_all_codicion_pago(self):
        dicc_condicion_pago = []
        query = '''SELECT id_condicion_pago, descripcion  FROM public.condiciones_pago;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            lista = cur
            lista = cur.fetchall()
            if lista:
                for item in lista:
                    dicc_condicion_pago.append({
                        'id_condicion_pago': item[0],
                        'descripcion': item[1],
                    })
                return dicc_condicion_pago
            else:
                dicc_condicion_pago = []
                return dicc_condicion_pago
        except Exception as e:
            print(f"Error al obtener condición de pago: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def get_all_sucursales_oc(self):
        dicc_sucursales = []
        query = '''SELECT su.id_sucursal, 
                su.id_establecimiento, 
                nombre_sucursal, 
                direccion,
                concat('Depto: ',du.nombre_departamento,' Ciudad: ', c.descripcion) as ciudad 
                , su.telefono, 
                correo,
                activo,
                e.nombre_establecimiento,
                su.ciudad_id,
                punto_expedicion,
                td.timbrado_doc,
                td.expedicion,
                td.validez_ini_timbrado,
                td.validez_timbrado_doc 
                FROM public.sucursales su
                join ciudades c on c.id = su.ciudad_id
                join departamento_ubicacion du on du.id = c.id_depar_ubicacion
                join establecimiento e on e.id_establecimiento = su.id_establecimiento 
                join tipo_documento td on td.id_sucursal = su.id_sucursal 
                where td.tipo_documen in ('OC');'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            lista = cur.fetchall()
            if lista:
                for item in lista:
                    dicc_sucursales.append({
                        'id_sucursal': item[0],
                        'id_establecimiento': item[1],
                        'nombre_sucursal': item[2],
                        'direccion': item[3],
                        'ciudad': item[4],
                        'telefono': item[5],
                        'correo': item[6],
                        'activo': item[7],
                        'nombre_establecimiento': item[8],
                        'ciudad_id': item[9],
                        'punto_expedicion': item[10],
                        'timbrado_doc': item[11],
                        'expedicion': item[12],
                        'validez_ini_timbrado': to_iso_date(item[13]) if item[13] else None,
                        'validez_timbrado_doc': to_iso_date(item[14]) if item[14] else None
                    })
                return dicc_sucursales
            else:
                dicc_sucursales = []
                return dicc_sucursales
        except Exception as e:
            print(f"Error al obtener sucursales: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def verificar_oc_existente(self, id_cotizacion):
        query = '''SELECT COUNT(*) FROM orden_compra oc where oc.cotizacion_proveedor_id  = %s
        and estado_id <> 14 ;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (id_cotizacion,))
            resultado = cur.fetchone()
            return resultado[0] > 0
        except Exception as e:
            print(f"Error al verificar orden de compra existente: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def guardar_orden_compra(self, data, id_usuario, username_logeado):

        query = '''INSERT INTO public.orden_compra
                (
                nro_documento, 
                tipo_documento_id, 
                cotizacion_proveedor_id, 
                sucursal_id, 
                proveedor_id,
                timbrado_nro, 
                fecha_emision,
                fecha_entrega, 
                condicion_pago_id, 
                cantidad_cuotas, 
                observacion,
                estado_id, 
                usuario_creacion_id,
                metodo_pago_id)
                VALUES( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_orden_compra;'''

        query_detalle = '''INSERT INTO public.orden_compra_detalle(
            orden_compra_id, items_codigo, impuesto_item_id, unidad_medida_id,cantidad, precio_unitario, subtotal, subtotal_gravado_5, subtotal_gravado_10, liquidacion_iva_5, liquidacion_iva_10
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        print(id_usuario)
        try:
            tipo_documento_dao = TipoDocumentoDAO() 
            tipo_doc = tipo_documento_dao.obtener_datos_documento_by_sucursal_val_timbrado_fecha(data['id_sucursal'], 'OC')
            if not tipo_doc:
                return {'success': False, 'msg': 'No hay un tipo de documento OC activo para la sucursal seleccionada o el timbrado no es válido en la fecha actual.'}
            id_tipo_documento, nro_inicial,nro_actual, nro_fin,nro_timbrado  = tipo_doc[0]
            if nro_actual >= nro_fin:
                return {'success': False, 'msg': 'El número actual ha alcanzado el número final para el timbrado de OC en la sucursal seleccionada.'}
            nro_actual = nro_actual + 1
            id_estado_vigente = 13 # Suponiendo que 13 es el ID para "Vigente"
            # observacion se envia vacio por ahora
            observacion = ''
            # validar fecha emision no sea menor a la fecha  de entrega
            if from_iso_date(data.get('fecha_emision')) > from_iso_date(data.get('fecha_entrega')):
                return {'success': False, 'msg': 'La fecha de emisión no puede ser menor a la fecha de entrega.'}
            
            cur.execute(query, (
                nro_actual,
                id_tipo_documento,
                data['id_cotizacion'],
                data['id_sucursal'],
                data['id_proveedor'],
                nro_timbrado,
                from_iso_date(data.get('fecha_emision')),
                from_iso_date(data.get('fecha_entrega')),
                data.get('id_condicion_pago'),
                data.get('cuotas'),
                observacion,
                id_estado_vigente,
                id_usuario,
                data.get('id_metodo_pago')
            ))

            id_orden_compra = cur.fetchone()[0]
            for item in data['detalle']:
                cur.execute(query_detalle, (
                    id_orden_compra,
                    item['items_codigo'],
                    item['impuesto_item_id'],
                    item['unidad_medida_id'],
                    item['cantidad'],
                    item['precio_unitario'],
                    redondear_guaranies(item['subtotal']),
                    redondear_guaranies(item['subtotal_gravado_5']),
                    redondear_guaranies(item['subtotal_gravado_10']),
                    redondear_guaranies(item['liquidacion_iva_5']),
                    redondear_guaranies(item['liquidacion_iva_10'])
                ))
            # Actualizar el número actual en tipo_documento
            update_tipo_doc_query = '''UPDATE tipo_documento SET nro_actual = %s WHERE id_tipo_documento = %s;'''
            cur.execute(update_tipo_doc_query, (nro_actual, id_tipo_documento))
            con.commit()
            #  pendiente actualizar el estado del pedido a utilizado pendiente
            return {'success': True, 'msg': 'Orden de compra guardada exitosamente.', 'id_orden_compra': id_orden_compra}
        except Exception as e:
            con.rollback()
            print(f"Error al guardar orden de compra: {e}")
            return {'success': False, 'msg': f'Error al guardar orden de compra: {e}'}
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def anular_orden_compra(self, data, id_usuario, username_logeado):
        query_anular = '''UPDATE public.orden_compra
            SET estado_id = %s,
                usuario_modificacion_id = %s,
                fecha_modificacion = NOW()
            WHERE id_orden_compra = %s AND estado_id != %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            id_estado_anulado = 14 # Suponiendo que 14 es el ID para "Anulado"
            id_estado_vigente = 13 # Suponiendo que 13 es el ID para "Vigente"
            cur.execute(query_anular, (
                id_estado_anulado,
                id_usuario,
                data['id_orden_compra'],
                id_estado_anulado  # Evitar anular si ya está anulado
            ))
            if cur.rowcount == 0:
                return {'success': False, 'msg': 'La orden de compra ya está anulada o no existe.'}
            con.commit()
            return {'success': True, 'msg': 'Orden de compra anulada exitosamente.'}
        except Exception as e:
            con.rollback()
            print(f"Error al anular orden de compra: {e}")
            return {'success': False, 'msg': f'Error al anular orden de compra: {e}'}
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def get_orden_compra_by_id_pdf(self, id_orden_compra):
        query = ''' SELECT
            oc.id_orden_compra,         
            oc.nro_documento,           
            oc.fecha_emision,           
            oc.fecha_entrega,           
            p.razon_social,             
            p.ruc,                    
            s.nombre_sucursal,          
            oc.timbrado_nro,            
            td.validez_timbrado_doc,    
            cp.descripcion,             
            e.descripcion  as estado,              
            SUM(ocd.subtotal) OVER (PARTITION BY oc.id_orden_compra) AS total_general,
            i.codigo_item,            
            i.descripcion,              
            um.abreviatura as unidad_medida,            
            ocd.cantidad,               
            ocd.precio_unitario,        
            ocd.subtotal,
            cantidad_cuotas,
            cp.id_condicion_pago,
            cp2.nro_presupuesto,
            u.username,
            concat(p2.nombres, ' ', p2.apellidos) as perso_nombre_creacion,
            mp.descripcion as metodo_pago
        FROM 
            orden_compra oc
            JOIN proveedores p ON oc.proveedor_id = p.id_proveedor
            JOIN sucursales s ON oc.sucursal_id = s.id_sucursal
            JOIN tipo_documento td ON td.id_tipo_documento = oc.tipo_documento_id 
            JOIN condiciones_pago cp ON oc.condicion_pago_id = cp.id_condicion_pago
            JOIN estados e ON oc.estado_id = e.id
            JOIN orden_compra_detalle ocd ON oc.id_orden_compra = ocd.orden_compra_id
            JOIN items i ON ocd.items_codigo = i.codigo_item 
            JOIN unidad_medida um ON i.id_unidad_medida = um.id 
            JOIN cotizacion_proveedor cp2 on cp2.id_cotizacion_proveedor = oc.cotizacion_proveedor_id
            join usuarios u on u.id_usuario = oc.usuario_creacion_id 
            join funcionarios f on f.id = u.funcionario_id 
            join personas p2 on p2.id_persona = f.persona_id 
            join metodos_pago mp on mp.id_metodo_pago = oc.metodo_pago_id
            where oc.id_orden_compra = %s;'''
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (id_orden_compra,))
            row = cur.fetchall()
            if not row:
                return None
            # Procesar los datos para el PDF
            orden_compra = {
                'id_orden_compra': row[0][0],
                'nro_documento': row[0][1],
                'fecha_emision': to_iso_date(row[0][2]) if row[0][2] else None,
                'fecha_entrega': to_iso_date(row[0][3]) if row[0][3] else None,
                'razon_social': row[0][4],
                'ruc': row[0][5],
                'nombre_sucursal': row[0][6],
                'timbrado_nro': row[0][7],
                'validez_timbrado_doc': to_iso_date(row[0][8]) if row[0][8] else None,
                'estado': row[0][10],
                'condicion_pago': f"{row[0][9]} Cant. Cuotas: {row[0][18]}" if row[0][19] == 2 else row[0][9],
                'total_general': float(row[0][11]) if row[0][11] else 0.0,
                'nro_presupuesto': row[0][20],
                'persona_nombre_creacion': row[0][22],
                'metodo_pago': row[0][23],
                'detalle': []
            }
            for item in row:
                orden_compra['detalle'].append({
                    'codigo_item': item[12],
                    'descripcion': item[13],
                    'unidad_medida': item[14],
                    'cantidad': float(item[15]) if item[15] else 0.0,
                    'precio_unitario': float(item[16]) if item[16] else 0.0,
                    'subtotal': float(item[17]) if item[17] else 0.0,
                })
            return orden_compra
        except Exception as e:
            print(f"Error al obtener datos para PDF de orden de compra: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def get_all_metodo_pago(self):
        dicc_metodo_pago = []
        query = '''SELECT id_metodo_pago, descripcion  FROM public.metodos_pago;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            lista = cur
            lista = cur.fetchall()
            if lista:
                for item in lista:
                    dicc_metodo_pago.append({
                        'id_metodo_pago': item[0],
                        'descripcion': item[1],
                    })
                return dicc_metodo_pago
            else:
                dicc_metodo_pago = []
                return dicc_metodo_pago
        except Exception as e:
            print(f"Error al obtener método de pago: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    def get_all_ordenes_compra(self):
        dicc_ordenes_compra = []
        query = ''' SELECT
            oc.id_orden_compra,         
            oc.nro_documento,           
            oc.fecha_emision,           
            oc.fecha_entrega,           
            p.razon_social,             
            p.ruc,                    
            s.nombre_sucursal,          
            oc.timbrado_nro,            
            td.validez_timbrado_doc,    
            cp.descripcion as codicion_pago,             
            e.descripcion  as estado,              
            SUM(ocd.subtotal)  AS total_general,
            cantidad_cuotas,
            cp.id_condicion_pago,
            cp2.nro_presupuesto,
            u.username,
            concat(p2.nombres, ' ', p2.apellidos) as perso_nombre_creacion,
            mp.descripcion as metodo_pago
        FROM 
            orden_compra oc
            JOIN proveedores p ON oc.proveedor_id = p.id_proveedor
            JOIN sucursales s ON oc.sucursal_id = s.id_sucursal
            JOIN tipo_documento td ON td.id_tipo_documento = oc.tipo_documento_id 
            JOIN condiciones_pago cp ON oc.condicion_pago_id = cp.id_condicion_pago
            JOIN estados e ON oc.estado_id = e.id
            JOIN orden_compra_detalle ocd ON oc.id_orden_compra = ocd.orden_compra_id
            JOIN items i ON ocd.items_codigo = i.codigo_item 
            JOIN unidad_medida um ON i.id_unidad_medida = um.id 
            JOIN cotizacion_proveedor cp2 on cp2.id_cotizacion_proveedor = oc.cotizacion_proveedor_id
            join usuarios u on u.id_usuario = oc.usuario_creacion_id 
            join funcionarios f on f.id = u.funcionario_id 
            join personas p2 on p2.id_persona = f.persona_id 
            join metodos_pago mp on mp.id_metodo_pago = oc.metodo_pago_id
        GROUP BY
            oc.id_orden_compra,
            p.razon_social,
            p.ruc,
            s.nombre_sucursal,
            td.validez_timbrado_doc,
            cp.descripcion,
            e.descripcion,
            cantidad_cuotas,
            cp.id_condicion_pago,
            cp2.nro_presupuesto,
            u.username,
            perso_nombre_creacion,
            mp.descripcion
        ORDER BY oc.id_orden_compra DESC;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            lista = cur.fetchall()
            if lista:
                for item in lista:
                    dicc_ordenes_compra.append({
                        'id_orden_compra': item[0],
                        'nro_documento': item[1],
                        'fecha_emision': to_iso_date(item[2]) if item[2] else None,
                        'fecha_entrega': to_iso_date(item[3]) if item[3] else None,
                        'razon_social': item[4],
                        'ruc': item[5],
                        'nombre_sucursal': item[6],
                        'timbrado_nro': item[7],
                        'validez_timbrado_doc': to_iso_date(item[8]) if item[8] else None,
                        'condicion_pago': f"{item[9]} Cant. Cuotas: {item[13]}" if item[17] == 2 else item[9],
                        'estado': item[10],
                        'total_general': float(item[11]) if item[11] else 0.0,
                        'nro_presupuesto': item[14],
                        'persona_nombre_creacion': item[16],
                        'metodo_pago': item[17],
                    })
                return dicc_ordenes_compra
            else:
                dicc_ordenes_compra = []
                return dicc_ordenes_compra
        except Exception as e:
            print(f"Error al obtener órdenes de compra: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


    def get_ordenes_compra_por_estado(self, estado_descripcion):
        dicc_ordenes_compra = []
        query = ''' SELECT
            oc.id_orden_compra,         
            oc.nro_documento,           
            oc.fecha_emision,           
            oc.fecha_entrega,           
            p.razon_social,             
            p.ruc,                    
            s.nombre_sucursal,          
            oc.timbrado_nro,            
            td.validez_timbrado_doc,    
            cp.descripcion as codicion_pago,             
            e.descripcion  as estado,              
            SUM(ocd.subtotal)  AS total_general,
            cantidad_cuotas,
            cp.id_condicion_pago,
            cp2.nro_presupuesto,
            u.username,
            concat(p2.nombres, ' ', p2.apellidos) as perso_nombre_creacion,
            mp.descripcion as metodo_pago
        FROM 
            orden_compra oc
            JOIN proveedores p ON oc.proveedor_id = p.id_proveedor
            JOIN sucursales s ON oc.sucursal_id = s.id_sucursal
            JOIN tipo_documento td ON td.id_tipo_documento = oc.tipo_documento_id 
            JOIN condiciones_pago cp ON oc.condicion_pago_id = cp.id_condicion_pago
            JOIN estados e ON oc.estado_id = e.id
            JOIN orden_compra_detalle ocd ON oc.id_orden_compra = ocd.orden_compra_id
            JOIN items i ON ocd.items_codigo = i.codigo_item 
            JOIN unidad_medida um ON i.id_unidad_medida = um.id 
            JOIN cotizacion_proveedor cp2 on cp2.id_cotizacion_proveedor = oc.cotizacion_proveedor_id
            join usuarios u on u.id_usuario = oc.usuario_creacion_id 
            join funcionarios f on f.id = u.funcionario_id 
            join personas p2 on p2.id_persona = f.persona_id 
            join metodos_pago mp on mp.id_metodo_pago = oc.metodo_pago_id
            WHERE e.descripcion = %s
        GROUP BY
            oc.id_orden_compra,
            p.razon_social,
            p.ruc,
            s.nombre_sucursal,
            td.validez_timbrado_doc,
            cp.descripcion,
            e.descripcion,
            cantidad_cuotas,
            cp.id_condicion_pago,
            cp2.nro_presupuesto,
            u.username,
            perso_nombre_creacion,
            mp.descripcion
        ORDER BY oc.id_orden_compra DESC;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (estado_descripcion,))
            lista = cur.fetchall()
            if lista:
                for item in lista:
                    dicc_ordenes_compra.append({
                        'id_orden_compra': item[0],
                        'nro_documento': item[1],
                        'fecha_emision': to_iso_date(item[2]) if item[2] else None,
                        'fecha_entrega': to_iso_date(item[3]) if item[3] else None,
                        'razon_social': item[4],
                        'ruc': item[5],
                        'nombre_sucursal': item[6],
                        'timbrado_nro': item[7],
                        'validez_timbrado_doc': to_iso_date(item[8]) if item[8] else None,
                        'condicion_pago': f"{item[9]} Cant. Cuotas: {item[13]}" if item[17] == 2 else item[9],
                        'estado': item[10],
                        'total_general': float(item[11]) if item[11] else 0.0,
                        'nro_presupuesto': item[14],
                        'persona_nombre_creacion': item[16],
                        'metodo_pago': item[17],
                    })
                return dicc_ordenes_compra
            else:
                dicc_ordenes_compra = []
                return dicc_ordenes_compra
        except Exception as e:
            print(f"Error al obtener órdenes de compra por estado: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


    def get_orden_compra_by_id(self, id_orden_compra):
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
            -- Unidad de medida
            um.descripcion as unidad_medida,
            um.id as id_unidad_medida,
            -- Impuesto
            imp.porcentaje,
            imp.id as id_impuesto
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
                    'cantidad': float(row[2]) if row[2] else 0.0,  # Tu JS espera este nombre
                    'precio_unitario': float(row[3]) if row[3] else 0.0,
                    'unidad_medida': row[4],
                    'id_unidad_medida': row[5],
                    'porcentaje': float(row[6]) if row[6] else 0.0,
                    'id_impuesto': row[7]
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
                'estado_descripcion': oc_data[13]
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

