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
        query = '''SELECT COUNT(*) FROM orden_compra oc where oc.cotizacion_proveedor_id  = %s;'''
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
                usuario_creacion_id)
                VALUES( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                id_usuario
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
            return {'success': True, 'msg': 'Orden de compra guardada exitosamente.'}
        except Exception as e:
            con.rollback()
            print(f"Error al guardar orden de compra: {e}")
            return {'success': False, 'msg': f'Error al guardar orden de compra: {e}'}
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

