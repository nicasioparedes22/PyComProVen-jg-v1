from app.conexion.Conexion import Conexion
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date


class NotaDebitoDao:

    def guardar_nota_debito(self, datos_nota_debito):
        """
        Guarda la Nota de Débito con su detalle, registra en cuentas_a_pagar (positivo)
        y libro_compras (positivo). NO afecta stock.
        """
        conexion = None
        con = None
        cur = None

        try:
            conexion = Conexion()
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            id_factura_original = datos_nota_debito['id_factura_compra_original']
            id_timbrado = datos_nota_debito['id_timbrado_nd']
            nro_nota_debito = datos_nota_debito['nro_nota_debito']
            fecha_emision = datos_nota_debito['fecha_emision_nd']
            motivo = datos_nota_debito['motivo_nd']
            id_usuario = datos_nota_debito['id_usuario']
            detalle = datos_nota_debito['detalle']

            # 1. Obtener proveedor_id de la factura original
            cur.execute(
                "SELECT proveedor_id FROM compra_fac WHERE id = %s",
                (id_factura_original,)
            )
            row = cur.fetchone()
            if not row:
                raise Exception(f"Factura original {id_factura_original} no encontrada")
            proveedor_id = row[0]

            # 2. Calcular totales fiscales
            subtotal_total = 0
            iva_total = 0
            total_total = 0

            for item in detalle:
                subtotal_total += float(item.get('subtotal', 0))
                iva_total += float(item.get('iva', 0))
                total_total += float(item.get('monto_debitado', 0))

            # 3. Insertar cabecera nota de débito
            cur.execute("""
                INSERT INTO compra_nota_debito (
                    id_factura_compra_original, timbrado_id, nro_nota_debito,
                    tipo_documento_id, fecha_emision, motivo,
                    subtotal, total_iva, monto_total,
                    estado_id, usuario_creacion_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_nota_debito
            """, (
                id_factura_original, id_timbrado, nro_nota_debito,
                9,  # tipo_documento_id = 9 (Nota de Débito)
                fecha_emision, motivo,
                round(subtotal_total, 2), round(iva_total, 2), round(total_total, 2),
                3,  # estado_id = 3 (Aprobado)
                id_usuario
            ))
            id_nota_debito = cur.fetchone()[0]

            # 4. Insertar detalle de la nota de débito
            for item in detalle:
                id_detalle_fc_original = item['id_detalle_fc_original']

                # Obtener item_id del detalle original
                cur.execute(
                    "SELECT item_id FROM compra_detalle_fac WHERE id = %s",
                    (id_detalle_fc_original,)
                )
                row_det = cur.fetchone()
                if not row_det:
                    raise Exception(f"Detalle FC original {id_detalle_fc_original} no encontrado")
                item_id = row_det[0]

                monto_debitado = float(item.get('monto_debitado', 0))
                subtotal_linea = float(item.get('subtotal', 0))
                iva_linea = float(item.get('iva', 0))
                total_linea = monto_debitado
                porcentaje_iva = float(item.get('porcentaje_iva', 0))
                concepto = item.get('concepto', '')
                condicion_pago_id = 1
                metodo_pago_id = 6

                cur.execute("""
                    INSERT INTO compra_detalle_nd (
                        id_nota_debito, id_detalle_fc_original, item_id,
                        monto_debitado, subtotal_linea, iva_linea,
                        total_linea, porcentaje_iva, concepto, condicion_pago_id, matodo_pago_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    id_nota_debito, id_detalle_fc_original, item_id,
                    round(monto_debitado, 2), round(subtotal_linea, 2), round(iva_linea, 2),
                    round(total_linea, 2), round(porcentaje_iva, 2), concepto, condicion_pago_id, metodo_pago_id
                ))

            # 5. Insertar en cuentas_a_pagar (monto POSITIVO - aumenta deuda)
            cur.execute("""
                INSERT INTO cuentas_a_pagar (
                    nota_debito_id, proveedor_id, numero_documento,
                    fecha_emision, monto_total, saldo_pendiente, estado,
                    usuario_creacion_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                id_nota_debito, proveedor_id,
                f"ND-{nro_nota_debito}",
                fecha_emision,
                round(total_total, 2),       # Monto positivo
                round(total_total, 2),       # Saldo positivo
                'PENDIENTE',
                id_usuario
            ))

            # 6. Insertar en libro_compras (valores POSITIVOS)
            periodo = fecha_emision[:7]  # 'YYYY-MM'

            # Separar el nro_nota_debito en partes
            partes_nro = nro_nota_debito.split('-')
            establecimiento = partes_nro[0] if len(partes_nro) > 0 else ''
            punto_expedicion = partes_nro[1] if len(partes_nro) > 1 else ''
            nro_doc = partes_nro[2] if len(partes_nro) > 2 else nro_nota_debito

            # Calcular gravadas por tasa de IVA
            gravadas_10 = 0
            gravadas_5 = 0
            iva_10 = 0
            iva_5 = 0

            for item in detalle:
                porcentaje = float(item.get('porcentaje_iva', 0))
                sub = float(item.get('subtotal', 0))
                iva = float(item.get('iva', 0))

                if porcentaje == 10:
                    gravadas_10 += sub
                    iva_10 += iva
                elif porcentaje == 5:
                    gravadas_5 += sub
                    iva_5 += iva

            cur.execute("""
                INSERT INTO libro_compras (
                    periodo, compra_fac_id, proveedor_id, tipo_documento_id,
                    establecimiento, punto_expedicion, numero_documento,
                    fecha_emision, gravadas_10, gravadas_5, exentas,
                    iva_10, iva_5, total_operacion,
                    estado, usuario_creacion_id, compra_nd_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                periodo, id_factura_original, proveedor_id,
                9,  # tipo_documento_id = 9 (ND)
                establecimiento, punto_expedicion, nro_doc,
                fecha_emision,
                round(gravadas_10, 2),      # Positivo
                round(gravadas_5, 2),       # Positivo
                0,                          # Exentas
                round(iva_10, 2),           # Positivo
                round(iva_5, 2),            # Positivo
                round(total_total, 2),      # Positivo
                'ACTIVO',
                id_usuario,
                id_nota_debito
            ))

            con.commit()
            return {
                'success': True,
                'message': f'Nota de débito {nro_nota_debito} creada correctamente',
                'id_nota_debito': id_nota_debito
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error al guardar nota de débito: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': str(e)
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()