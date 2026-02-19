
from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO

class NotaCreditoDao:
    
    def guardar_nota_credito(self, datos_nota_credito):
        """
        Crea la nota de crédito completa con:
        0. Validación de acumulado de NC previas por ítem
        1. Registro en compra_nota_credito y compra_detalle_nc
        2. Actualización de stock
        3. Registro en cuentas_a_pagar (valor negativo)
        4. Registro en libro_compras (valores negativos)
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Iniciar transacción
            con.autocommit = False

            #tipo docuemnto 
            TIPO_DOCUMENTO_ID = 7   
            ESTADO_INICIAL_ID = 1    # ID para 'Generado', según tu tabla de estados
            
            print(f"DEBUG: Iniciando creación de nota de crédito {datos_nota_credito['nro_nota_credito']}")
            
            # Obtener información del proveedor desde la factura original
            query_proveedor = '''
                SELECT proveedor_id
                FROM compra_fac 
                WHERE id = %s
            '''
            cur.execute(query_proveedor, (datos_nota_credito['id_factura_compra_original'],))
            proveedor_info = cur.fetchone()
            
            if not proveedor_info:
                raise Exception("No se encontró la factura original")
            
            proveedor_id = proveedor_info[0]
            
            # Extraer establecimiento y punto de expedición del número de NC
            nro_nc_parts = datos_nota_credito['nro_nota_credito'].split('-')
            print(nro_nc_parts)
            if len(nro_nc_parts) >= 2:
                establecimiento = nro_nc_parts[0]
                punto_expedicion = nro_nc_parts[1]
                nro_nc = nro_nc_parts[2]
            else:
                establecimiento = '001'
                punto_expedicion = '001'
                nro_nc = datos_nota_credito['nro_nota_credito']
            
            print(f"DEBUG: Proveedor ID: {proveedor_id}, Establecimiento: {establecimiento}, Punto expedición: {punto_expedicion}")
            
            # 0. VALIDAR ACUMULADO DE NC PREVIAS POR ÍTEM
            for detalle in datos_nota_credito['detalle']:
                id_detalle_fc = detalle['id_detalle_fc_original']
                cantidad_nueva = float(detalle['cantidad_acreditada'])
                
                # Obtener cantidad original facturada
                cur.execute("""
                    SELECT cantidad FROM compra_detalle_fac WHERE id = %s
                """, (id_detalle_fc,))
                row_fac = cur.fetchone()
                if not row_fac:
                    raise Exception(f"Detalle de factura {id_detalle_fc} no encontrado")
                cantidad_facturada = float(row_fac[0])
                
                # Obtener total ya acreditado en NC anteriores (excluyendo anuladas estado_id = 2)
                cur.execute("""
                    SELECT COALESCE(SUM(cantidad_acreditada), 0)
                    FROM compra_detalle_nc dnc
                    INNER JOIN compra_nota_credito nc ON nc.id_nota_credito = dnc.id_nota_credito
                    WHERE dnc.id_detalle_fc_original = %s
                    AND nc.estado_id != 14
                """, (id_detalle_fc,))
                ya_acreditado = float(cur.fetchone()[0])
                
                disponible = cantidad_facturada - ya_acreditado
                
                if cantidad_nueva > disponible:
                    # Obtener nombre del ítem para mensaje descriptivo
                    cur.execute("""
                        SELECT i.descripcion 
                        FROM items i 
                        INNER JOIN compra_detalle_fac cdf ON cdf.item_id = i.codigo_item 
                        WHERE cdf.id = %s
                    """, (id_detalle_fc,))
                    nombre_item = cur.fetchone()[0]
                    raise Exception(
                        f"Item '{nombre_item}': cantidad a acreditar ({cantidad_nueva}) "
                        f"supera el disponible ({disponible}). "
                        f"Facturado: {cantidad_facturada}, Ya acreditado: {ya_acreditado}"
                    )
            
            print("DEBUG: Validación de acumulado NC superada correctamente")
            
            # 1. CREAR CABECERA DE NOTA DE CRÉDITO
            query_cabecera = '''
                INSERT INTO compra_nota_credito (
                    id_factura_compra_original,
                    timbrado_id,
                    nro_nota_credito,
                    tipo_documento_id,
                    fecha_emision,
                    motivo,
                    subtotal,
                    total_iva,
                    monto_total,
                    estado_id,
                    fecha_creacion,
                    usuario_creacion_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
                RETURNING id_nota_credito
            '''
            
            # Calcular totales
            total_subtotal = sum(float(detalle['subtotal']) for detalle in datos_nota_credito['detalle'])
            total_iva = sum(float(detalle['iva']) for detalle in datos_nota_credito['detalle'])
            
            cur.execute(query_cabecera, (
                datos_nota_credito['id_factura_compra_original'],
                datos_nota_credito['id_timbrado_nc'],
                datos_nota_credito['nro_nota_credito'],
                TIPO_DOCUMENTO_ID,  # Tipo documento: Nota de Crédito (ajustar según tu catálogo)
                datos_nota_credito['fecha_emision_nc'],
                datos_nota_credito['motivo_nc'],
                total_subtotal,
                total_iva,
                datos_nota_credito['monto_total_credito'],
                ESTADO_INICIAL_ID,  # Estado activo (ajustar según tu catálogo)
                datos_nota_credito['id_usuario']   # Usuario ID (obtener de sesión)
            ))
            
            result = cur.fetchone()
            if not result:
                raise Exception("No se pudo crear la cabecera de la nota de crédito")
            
            id_nota_credito = result[0]
            print(f"DEBUG: Nota de crédito creada con ID: {id_nota_credito}")
            
            # 2. INSERTAR DETALLES Y ACTUALIZAR STOCK
            for detalle in datos_nota_credito['detalle']:
                # Obtener el código del item desde el detalle de factura original
                query_item_codigo = '''
                    SELECT item_id
                    FROM compra_detalle_fac
                    WHERE id = %s
                '''
                cur.execute(query_item_codigo, (detalle['id_detalle_fc_original'],))
                item_result = cur.fetchone()
                
                if not item_result:
                    raise Exception(f"No se encontró el item para el detalle {detalle['id_detalle_fc_original']}")
                
                item_codigo = item_result[0]
                
                # Insertar detalle de nota de crédito
                query_detalle = '''
                    INSERT INTO compra_detalle_nc (
                        id_nota_credito,
                        id_detalle_fc_original,
                        item_id,
                        cantidad_acreditada,
                        precio_unitario,
                        subtotal_linea,
                        iva_linea,
                        total_linea,
                        porcentaje_iva
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_detalle_nc
                '''
                
                cur.execute(query_detalle, (
                    id_nota_credito,
                    detalle['id_detalle_fc_original'],
                    item_codigo,  # Código correcto del item
                    detalle['cantidad_acreditada'],
                    detalle['precio_unitario'],
                    detalle['subtotal'],
                    detalle['iva'],
                    detalle['monto_total_linea'],
                    detalle['porcentaje_iva']
                ))
                
                result_detalle = cur.fetchone()
                if not result_detalle:
                    raise Exception("No se pudo crear el detalle de la nota de crédito")
                
                print(f"DEBUG: Detalle creado con ID: {result_detalle[0]} para item: {item_codigo}")
                
                # 3. ACTUALIZAR STOCK SEGÚN LAS AFECTACIONES CALCULADAS
                if 'afectaciones_stock' in detalle:
                    for afectacion in detalle['afectaciones_stock']:
                        if afectacion['cantidad_a_descontar'] > 0:
                            # Actualizar stock
                            query_actualizar_stock = '''
                                UPDATE stock_lote_deposito 
                                SET cantidad = cantidad - %s
                                WHERE id = %s
                                AND cantidad >= %s
                            '''
                            
                            cur.execute(query_actualizar_stock, (
                                afectacion['cantidad_a_descontar'],
                                afectacion['id_registro_stock'],
                                afectacion['cantidad_a_descontar']
                            ))
                            
                            if cur.rowcount == 0:
                                raise Exception(f"No se pudo actualizar el stock para el registro {afectacion['id_registro_stock']}")
                            
                            print(f"DEBUG: Stock actualizado - Depósito {afectacion['deposito_nombre']}: -{afectacion['cantidad_a_descontar']}")
            
            # 4. REGISTRAR EN CUENTAS A PAGAR (VALOR NEGATIVO)
            query_cuenta_pagar = '''
                INSERT INTO cuentas_a_pagar (
                    nota_credito_id,
                    proveedor_id,
                    numero_documento,
                    fecha_emision,
                    fecha_vencimiento,
                    condicion_pago_id,
                    monto_total,
                    monto_pagado,
                    saldo_pendiente,
                    estado,
                    fecha_creacion,
                    usuario_creacion_id,
                    metodo_pago_id 
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s, %s)
            '''
            
            cur.execute(query_cuenta_pagar, (
                id_nota_credito,
                proveedor_id,
                f"NC-{datos_nota_credito['nro_nota_credito']}",
                datos_nota_credito['fecha_emision_nc'],
                datos_nota_credito['fecha_emision_nc'],  # Crédito disponible inmediatamente
                1,  # Condición contado
                -datos_nota_credito['monto_total_credito'],  # NEGATIVO
                0,
                -datos_nota_credito['monto_total_credito'],  # NEGATIVO
                'PENDIENTE',
                datos_nota_credito['id_usuario'],   # Usuario ID
                6  # Método de pago: Contado
            ))
            
            print(f"DEBUG: Cuenta a pagar creada con monto: -{datos_nota_credito['monto_total_credito']}")
            
            # 5. REGISTRAR EN LIBRO DE COMPRAS (VALORES NEGATIVOS)
            # Calcular período (YYYY-MM)
            fecha_emision = datos_nota_credito['fecha_emision_nc']
            periodo = f"{fecha_emision[:4]}-{fecha_emision[5:7]}"
            
            # Separar montos por tipo de IVA
            gravadas_10 = 0
            gravadas_5 = 0
            iva_10 = 0
            iva_5 = 0
            
            for detalle in datos_nota_credito['detalle']:
                porcentaje = float(detalle['porcentaje_iva'])
                if porcentaje == 10:
                    gravadas_10 += float(detalle['subtotal'])
                    iva_10 += float(detalle['iva'])
                elif porcentaje == 5:
                    gravadas_5 += float(detalle['subtotal'])
                    iva_5 += float(detalle['iva'])
            
            query_libro_compras = '''
                INSERT INTO libro_compras (
                    periodo,
                    compra_fac_id,
                    proveedor_id,
                    tipo_documento_id,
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
                    estado,
                    fecha_creacion,
                    usuario_creacion_id,
                     compra_nc_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s, %s)
            '''
            
            cur.execute(query_libro_compras, (
                periodo,
                datos_nota_credito['id_factura_compra_original'],  # factura afectada
                proveedor_id,
                TIPO_DOCUMENTO_ID,  # Tipo documento: Nota de Crédito
                establecimiento,
                punto_expedicion,
                nro_nc,
                datos_nota_credito['fecha_emision_nc'],
                -gravadas_10,  # NEGATIVO
                -gravadas_5,   # NEGATIVO
                0,  # Exentas
                -iva_10,       # NEGATIVO
                -iva_5,        # NEGATIVO
                -datos_nota_credito['monto_total_credito'],  # NEGATIVO
                1,  # Condición contado
                'ACTIVO',
                datos_nota_credito['id_usuario'],   # Usuario ID
                id_nota_credito
            ))
            
            print(f"DEBUG: Libro de compras registrado - Período: {periodo}")
            
            # Confirmar transacción
            con.commit()
            print("DEBUG: Transacción confirmada exitosamente")
            
            return {
                'success': True,
                'message': 'Nota de crédito creada exitosamente',
                'id_nota_credito': id_nota_credito,
                'numero_nota_credito': datos_nota_credito['nro_nota_credito']
            }
            
        except Exception as e:
            # Rollback en caso de error
            if con:
                con.rollback()
                print("DEBUG: Transacción revertida por error")
            
            print(f"Error en crear_nota_credito_con_stock: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'success': False,
                'message': f'Error al crear nota de crédito: {str(e)}'
            }
            
        finally:
            if cur:
                cur.close()
            if con:
                con.close()