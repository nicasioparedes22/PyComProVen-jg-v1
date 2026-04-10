from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date
from datetime import datetime
import traceback
class GestionarMateriaPrimaDao:
    
    # ============================================
    # MÉTODOS PARA COMBOS/SELECTS
    # ============================================
    
    def obtener_tipos_documento(self):
        """
        Obtiene los tipos de documento activos
        """
        query = '''
            SELECT id_tipo_documento , tipo_documen 
            FROM tipo_documento
            WHERE  id_tipo_documento = 8;
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en obtener_tipos_documento: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def obtener_destinos_produccion(self):
        """
        Obtiene los depósitos activos
        """
        query = '''
            SELECT id, descripcion, 
		limite_fisico_insumo, 
		sucursal_id
		FROM public.depositos where id = 4;
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en obtener_depositos: {e}")
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    
    def obtener_programas_produccion(self):
        """
        Obtiene los programas de producción activos
        """
        query = '''
            SELECT id_programa, nombre_produccion, 
                periodo_producir, fecha_programa, 
                id_estado, total_producir, 
                usuario_creador_id, 
                username_creador, 
                establecimiento_id,
                fecha_creacion, 
                fecha_modificacion,
                observaciones
        FROM public.programa_produccion where id_estado in(5,18)  order by periodo_producir desc;
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en obtener_programas_produccion: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def obtener_formulas(self):
        """
        Obtiene todas las fórmulas activas
        """
        query = '''
            SELECT a.id_formula, a.nombre_formula,
            vf.descripcion as version_formula
            FROM cab_formula a
            join versiones_formula vf  on vf.id_version = a.id_version 
            WHERE id_estado = 1 
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en obtener_formulas: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    
    def obtener_detalle_formula(self, formula_id, cantidad):
        """
        Obtiene el detalle de insumos de una fórmula con cantidades calculadas
        """
        query = '''
           SELECT 
              df.id_detalle,
              df.codigo_item as item_id,
              i.descripcion AS item_descripcion,
              um.abreviatura AS unidad_medida,
              um.id as unidad_medida_id,
              um2.abreviatura AS unidad_medida_conversion,
              um2.id as unidad_medida_conversion_id,
            COALESCE(r.factor, 1) AS factor_conversion,
              sum( (df.cantidad_necesaria * %s) ) AS cantidad_calculada
            FROM detalle_formula df
             INNER JOIN items i ON df.codigo_item = i.codigo_item
             INNER JOIN unidad_medida um ON df.id_unidad_medida = um.id
            join unidad_medida um2 on um2.id = df.id_unidad_conversion
            join cab_formula cf on cf.id_formula = df.id_formula  
            LEFT JOIN ref_conversion_unidad_producto r ON r.codigo_item = i.codigo_item
             WHERE df.id_formula = %s
             group by 
                 df.id_detalle,
              df.codigo_item,
              i.descripcion,
              um.abreviatura,
              um.id,
              um2.abreviatura,
              um2.id,
              COALESCE(r.factor, 1)
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        dicc_retornos = {
            'success': True,
            'detalles': []
        }
  
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query, (cantidad, formula_id,))
            rows = cur.fetchall()
 
            for row in rows:
                unidad_origen_id = row[4]   # unidad de origen (del item)
                unidad_conversion_id = row[6]  # unidad de la fórmula (generalmente kg)
                factor_conversion = float(row[7]) if row[7] else 1
                cantidad_calculada = round(float(row[8]), 10) if row[8] else 0.00

                # 🧠 Lógica general
                if unidad_origen_id == unidad_conversion_id:
                    # Caso 1: misma unidad (kg→kg o unid→unid)
                    cantidad_equivalente = cantidad_calculada

                elif unidad_conversion_id == 1 and factor_conversion != 1:
                    # Caso 2: fórmula está en kg, ítem original está en litros u otra unidad → convertir de kg → unidad
                    cantidad_equivalente = round(cantidad_calculada / factor_conversion, 6)

                elif unidad_origen_id == 1 and factor_conversion != 1:
                    # Caso 3: fórmula está en otra unidad (ej. lt) pero se guarda en kg → convertir de unidad → kg
                    cantidad_equivalente = round(cantidad_calculada * factor_conversion, 6)

                else:
                    # Caso 4: cualquier otro (sin conversión definida)
                    cantidad_equivalente = cantidad_calculada

                # El total equivalente ya es el total para la producción
                total_equivalente = cantidad_equivalente

                dicc_retornos['detalles'].append({
                    'id_detalle': row[0],
                    'item_id': row[1],
                    'item_descripcion': row[2],
                    'unidad_medida': row[3],
                    'unidad_medida_id': row[4],
                    'unidad_medida_conversion': row[5],
                    'unidad_medida_conversion_id': row[6],
                    'factor_conversion': factor_conversion,
                    'cantidad_calculada': cantidad_calculada,       # en kg
                    'cantidad_equivalente': cantidad_equivalente,   # equivalente (por 1 producto)
                    'total_equivalente': total_equivalente          # ✅ total para toda la producción
                })

            return dicc_retornos
        except Exception as e:
            print(f"Error en sql: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def listar_pedidos(self):
        """
        Lista todos los pedidos de materia prima activos
        """
        query = '''
            SELECT 
       pmc.id_pedido_mp,
                pmc.nro_pedido,
                pmc.fecha_pedido,
                e.nombre_establecimiento,
                td.tipo_documen AS tipo_documento,
                d.descripcion AS deposito_destino,
                est.descripcion AS estado,
                pp.id_programa AS programa_numero,
                pp.nombre_produccion AS programa_descripcion,
                u.username AS usuario_creador,
                pmc.fecha_creacion
            FROM pedido_materia_prima_cabecera pmc
            INNER JOIN establecimiento e ON pmc.establecimiento_id = e.id_establecimiento
            INNER JOIN tipo_documento td ON pmc.tipo_documento_id = td.id_tipo_documento
            INNER JOIN depositos d ON pmc.deposito_destino_id = d.id
            INNER JOIN estados est ON pmc.estado_id = est.id
            INNER JOIN programa_produccion pp ON pmc.programa_produccion_id = pp.id_programa
            INNER JOIN usuarios u ON pmc.usuario_creador_id = u.id_usuario
            inner join depositos d2 on d2.id = pmc.deposito_destino_id 
            WHERE pmc.activo = TRUE
            ORDER BY pmc.fecha_creacion DESC
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            
            pedidos = []
            for row in rows:
                pedidos.append({
                    'id': row[0],
                    'nro_pedido': row[1],
                    'fecha_pedido': to_iso_date(row[2]) if row[2] else None,
                    'establecimiento': row[3],
                    'tipo_documento': row[4],
                    'destino_produccion': row[5],
                    'estado': row[6],
                    'programa_numero': row[7],
                    'programa_descripcion': row[8],
                    'usuario_creador': row[9],
                    'fecha_creacion': row[10].isoformat() if row[10] else None
                })
            
            return pedidos
        except Exception as e:
            print(f"Error en listar_pedidos: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
   
    def obtener_pedido_detalle(self, id_pedido):
        """
        Obtiene el detalle completo de un pedido:
        - Cabecera
        - Productos con sus insumos
        - Insumos agrupados por item_id (suma total)
        """
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # ============================================
            # 1️⃣ CABECERA
            # ============================================
            query_cabecera = '''
                SELECT 
                    pmc.id_pedido_mp,
                    pmc.establecimiento_id,
                    pmc.nro_pedido,
                    pmc.tipo_documento_id,
                    pmc.fecha_pedido,
                    pmc.deposito_destino_id,
                    d.descripcion as deposito_destino_nombre,
                    pmc.estado_id,
                    est.descripcion AS estado_desc,
                    pmc.programa_produccion_id,
                    pmc.observaciones,
                    pp.nombre_produccion,
                    concat(p.nombres, ' ', p.apellidos) as usuario_creador
                FROM pedido_materia_prima_cabecera pmc
                INNER JOIN estados est ON pmc.estado_id = est.id
                INNER JOIN programa_produccion pp ON pp.id_programa = pmc.programa_produccion_id 
                INNER JOIN depositos d ON pmc.deposito_destino_id = d.id
                INNER JOIN usuarios u ON u.id_usuario = pmc.usuario_creador_id 
                INNER JOIN funcionarios f ON f.id = u.funcionario_id 
                INNER JOIN personas p ON p.id_persona = f.persona_id 
                WHERE pmc.id_pedido_mp = %s
            '''
            cur.execute(query_cabecera, (id_pedido,))
            cab = cur.fetchone()

            if not cab:
                return {'success': False, 'message': 'Pedido no encontrado'}

            cabecera = {
                'id': cab[0],
                'establecimiento_id': cab[1],
                'nro_pedido': cab[2],
                'tipo_documento_id': cab[3],
                'fecha_pedido': str(cab[4]) if cab[4] else None,
                'deposito_destino_id': cab[5],
                'deposito_destino_nombre': cab[6],
                'estado_id': cab[7],
                'estado_desc': cab[8],
                'programa_produccion_id': cab[9],
                'observaciones': cab[10] or '',
                'nombre_produccion': f"({cab[9]}) {cab[11]}",
                'usuario_creacion': cab[12]
            }

            # ============================================
            # 2️⃣ PRODUCTOS DEL PEDIDO
            # ============================================
            query_productos = '''
                SELECT 
                    pdp.id_detalle_producto,
                    pdp.programa_produccion_id,
                    pdp.producto_producir_id,
                    i.descripcion AS producto_desc,
                    pdp.formula_id,
                    cf.nombre_formula AS formula_nombre,
                    pdp.cantidad_producir
                FROM pedido_materia_prima_detalle_productos pdp
                INNER JOIN items i ON pdp.producto_producir_id = i.codigo_item
                INNER JOIN cab_formula cf ON pdp.formula_id = cf.id_formula
                WHERE pdp.id_pedido_mp = %s
                AND pdp.activo = TRUE
            '''
            cur.execute(query_productos, (id_pedido,))
            productos = [
                {
                    'id_detalle_producto': r[0],
                    'programa_produccion_id': r[1],
                    'producto_producir_id': r[2],
                    'producto_desc': r[3],
                    'formula_id': r[4],
                    'formula_nombre': r[5],
                    'cantidad_producir': float(r[6])
                } for r in cur.fetchall()
            ]

            # ============================================
            # 3️⃣ INSUMOS DETALLADOS
            # ============================================
            query_insumos = '''
                SELECT 
                    pdi.id_detalle_insumo,
                    pdi.id_detalle_producto,
                    pdi.item_id,
                    i.descripcion AS item_descripcion,
                    i.id_unidad_medida AS unidad_base_id,
                    um_base.abreviatura AS unidad_base,
                    pdi.id_unidad_conversion,
                    um_conv.abreviatura AS unidad_conversion,
                    pdi.cantidad_solicitar,
                    pdi.total_equivalente
                FROM pedido_materia_prima_detalle_insumos pdi
                INNER JOIN items i ON pdi.item_id = i.codigo_item
                INNER JOIN unidad_medida um_conv ON pdi.id_unidad_conversion = um_conv.id
                INNER JOIN unidad_medida um_base ON i.id_unidad_medida = um_base.id
                WHERE pdi.id_pedido_mp = %s
                AND pdi.activo = TRUE
                ORDER BY pdi.id_detalle_producto, i.descripcion
            '''
            cur.execute(query_insumos, (id_pedido,))
            insumos_detalle = [
                {
                    'id_detalle_insumo': r[0],
                    'id_detalle_producto': r[1],
                    'item_id': r[2],
                    'item_descripcion': r[3],
                    'unidad_base_id': r[4],
                    'unidad_base': r[5],
                    'unidad_conversion_id': r[6],
                    'unidad_conversion': r[7],
                    'cantidad_solicitar': float(r[8]),
                    'total_equivalente': float(r[9]) if r[9] else float(r[8])
                }
                for r in cur.fetchall()
            ]

            # ============================================
            # 4️⃣ ASIGNAR INSUMOS A CADA PRODUCTO
            # ============================================
            for producto in productos:
                producto['insumos'] = [
                    i for i in insumos_detalle if i['id_detalle_producto'] == producto['id_detalle_producto']
                ]

            # ============================================
            # 5️⃣ AGRUPAR INSUMOS COMPARTIDOS POR item_id
            # ============================================
            insumos_agrupados = {}
            for ins in insumos_detalle:
                item_id = ins['item_id']
                if item_id not in insumos_agrupados:
                    insumos_agrupados[item_id] = {
                        'item_id': ins['item_id'],
                        'item_descripcion': ins['item_descripcion'],
                        'unidad_base': ins['unidad_base'],
                        'unidad_conversion': ins['unidad_conversion'],
                        'cantidad_total': 0.0,
                        'total_equivalente': 0.0
                    }
                insumos_agrupados[item_id]['cantidad_total'] += ins['cantidad_solicitar']
                insumos_agrupados[item_id]['total_equivalente'] += ins['total_equivalente']

            # Convertir a lista ordenada
            insumos_agrupados = sorted(insumos_agrupados.values(), key=lambda x: x['item_descripcion'])

            print(f"✅ Pedido {id_pedido}: {len(productos)} productos, {len(insumos_detalle)} insumos detallados, {len(insumos_agrupados)} agrupados")

            return {
                'success': True,
                'cabecera': cabecera,
                'productos': productos,
                'insumos': insumos_agrupados,
                'insumos_detallados': insumos_detalle  # 👈 Agregá esta línea

            }

        except Exception as e:
            print(f"❌ Error en obtener_pedido_detalle: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error al obtener detalle: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()





    
    def anular_pedido(self, id_pedido, id_usuario):
        """
        Anula un pedido de materia prima
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener ID del estado "Anulado"
            cur.execute("SELECT id FROM estados WHERE descripcion ILIKE '%anulad%' LIMIT 1")
            estado_anulado = cur.fetchone()
            
            if not estado_anulado:
                return {'success': False, 'message': 'Estado Anulado no encontrado'}
            
            query = '''
                UPDATE pedido_materia_prima_cabecera
                SET estado_id = %s,
                    usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP
                WHERE id_pedido_mp = %s
            '''
            
            cur.execute(query, (estado_anulado[0], id_usuario, id_pedido))
            con.commit()
            
            return {'success': True, 'message': 'Pedido anulado correctamente'}
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en anular_pedido: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error al anular: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    # ============================================
    # MÉTODOS PARA ORDEN DE TRANSFERENCIA
    # ============================================
    
    def aprobar_pedido_con_orden_transferencia(self, id_pedido, deposito_origen_id, id_usuario):
        """
        Aprueba el pedido y crea automáticamente la orden de transferencia
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # 1. Actualizar estado del pedido a "Aprobado"
            cur.execute('''
                UPDATE pedido_materia_prima_cabecera
                SET estado_id = (SELECT id FROM estados WHERE descripcion ILIKE '%aprobad%' LIMIT 1),
                    usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP
                WHERE id_pedido_mp = %s
                RETURNING deposito_destino_id
            ''', (id_usuario, id_pedido))
            
            result = cur.fetchone()
            if not result:
                return {'success': False, 'message': 'Pedido no encontrado'}
            
            deposito_destino_id = result[0]
            
            # 2. Generar número de orden de transferencia
            cur.execute('SELECT generar_nro_orden_transferencia()')
            nro_orden = cur.fetchone()[0]
            
            # 3. Insertar orden_transferencia_mp (CABECERA)
            cur.execute('''
                INSERT INTO orden_transferencia_mp (
                    id_pedido_mp,
                    nro_orden,
                    deposito_origen_id,
                    deposito_destino_id,
                    fecha_orden,
                    estado_id,
                    usuario_creador_id,
                    activo
                )
                VALUES (
                    %s, %s, %s, %s, CURRENT_DATE,
                    (SELECT id FROM estados WHERE descripcion ILIKE '%pendiente%' LIMIT 1),
                    %s, TRUE
                )
                RETURNING id_orden_transferencia
            ''', (id_pedido, nro_orden, deposito_origen_id, deposito_destino_id, id_usuario))
            
            id_orden = cur.fetchone()[0]
            
            # 4. Insertar orden_transferencia_mp_detalle (DETALLE)
            cur.execute('''
                INSERT INTO orden_transferencia_mp_detalle (
                    id_orden_transferencia,
                    id_detalle_insumo,
                    item_id,
                    cantidad_solicitada,
                    cantidad_transferida,
                    activo
                )
                SELECT 
                    %s,
                    pdi.id_detalle_insumo,
                    pdi.item_id,
                    pdi.cantidad_solicitar,
                    0,
                    TRUE
                FROM pedido_materia_prima_detalle_insumos pdi
                WHERE pdi.id_pedido_mp = %s
                AND pdi.activo = TRUE
            ''', (id_orden, id_pedido))
            
            con.commit()
            
            return {
                'success': True,
                'id_orden': id_orden,
                'nro_orden': nro_orden,
                'message': 'Pedido aprobado y orden de transferencia creada'
            }
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en aprobar_pedido_con_orden_transferencia: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al aprobar: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def listar_ordenes_transferencia(self, filtro_estado=None):
        """
        Lista todas las órdenes de transferencia
        """
        query = '''
            SELECT 
                ot.id_orden_transferencia,
                ot.nro_orden,
                ot.fecha_orden,
                ot.fecha_transferencia,
                pmc.nro_pedido,
                d_origen.nombre AS deposito_origen,
                d_destino.nombre AS deposito_destino,
                e.descripcion AS estado,
                u.username AS usuario_creador
            FROM orden_transferencia_mp ot
            INNER JOIN pedido_materia_prima_cabecera pmc ON ot.id_pedido_mp = pmc.id_pedido_mp
            INNER JOIN depositos d_origen ON ot.deposito_origen_id = d_origen.id
            INNER JOIN depositos d_destino ON ot.deposito_destino_id = d_destino.id
            INNER JOIN estados e ON ot.estado_id = e.id
            INNER JOIN usuarios u ON ot.usuario_creador_id = u.id_usuario
            WHERE ot.activo = TRUE
        '''
        
        if filtro_estado:
            query += ' AND e.descripcion ILIKE %s'
        
        query += ' ORDER BY ot.fecha_creacion DESC'
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            if filtro_estado:
                cur.execute(query, (f'%{filtro_estado}%',))
            else:
                cur.execute(query)
            
            rows = cur.fetchall()
            
            ordenes = []
            for row in rows:
                ordenes.append({
                    'id': row[0],
                    'nro_orden': row[1],
                    'fecha_orden': to_iso_date(row[2]) if row[2] else None,
                    'fecha_transferencia': to_iso_date(row[3]) if row[3] else None,
                    'nro_pedido': row[4],
                    'deposito_origen': row[5],
                    'deposito_destino': row[6],
                    'estado': row[7],
                    'usuario_creador': row[8]
                })
            
            return ordenes
        except Exception as e:
            print(f"Error en listar_ordenes_transferencia: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def obtener_detalle_orden(self, id_orden):
        """
        Obtiene el detalle de una orden de transferencia con sus items
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener cabecera de la orden
            query_cabecera = '''
                SELECT 
                    ot.id_orden_transferencia,
                    ot.nro_orden,
                    ot.id_pedido_mp,
                    pmc.nro_pedido,
                    ot.deposito_origen_id,
                    d_origen.nombre AS deposito_origen,
                    ot.deposito_destino_id,
                    d_destino.nombre AS deposito_destino,
                    ot.fecha_orden,
                    ot.fecha_transferencia,
                    ot.estado_id,
                    e.descripcion AS estado,
                    ot.observaciones
                FROM orden_transferencia_mp ot
                INNER JOIN pedido_materia_prima_cabecera pmc ON ot.id_pedido_mp = pmc.id_pedido_mp
                INNER JOIN depositos d_origen ON ot.deposito_origen_id = d_origen.id
                INNER JOIN depositos d_destino ON ot.deposito_destino_id = d_destino.id
                INNER JOIN estados e ON ot.estado_id = e.id
                WHERE ot.id_orden_transferencia = %s
            '''
            
            cur.execute(query_cabecera, (id_orden,))
            cab = cur.fetchone()
            
            if not cab:
                return {'success': False, 'message': 'Orden no encontrada'}
            
            cabecera = {
                'id': cab[0],
                'nro_orden': cab[1],
                'id_pedido_mp': cab[2],
                'nro_pedido': cab[3],
                'deposito_origen_id': cab[4],
                'deposito_origen': cab[5],
                'deposito_destino_id': cab[6],
                'deposito_destino': cab[7],
                'fecha_orden': to_iso_date(cab[8]) if cab[8] else None,
                'fecha_transferencia': to_iso_date(cab[9]) if cab[9] else None,
                'estado_id': cab[10],
                'estado': cab[11],
                'observaciones': cab[12]
            }
            
            # Obtener detalle de items
            query_detalle = '''
                SELECT 
                    otd.id_detalle_transferencia,
                    otd.item_id,
                    i.descripcion AS item_descripcion,
                    otd.cantidad_solicitada,
                    otd.cantidad_transferida,
                    otd.lote,
                    otd.fecha_vencimiento,
                    otd.stock_lote_deposito_id,
                    um.simbolo AS unidad_medida
                FROM orden_transferencia_mp_detalle otd
                INNER JOIN items i ON otd.item_id = i.codigo_item
                INNER JOIN pedido_materia_prima_detalle_insumos pdi ON otd.id_detalle_insumo = pdi.id_detalle_insumo
                INNER JOIN unidad_medida um ON pdi.id_unidad_conversion = um.id
                WHERE otd.id_orden_transferencia = %s
                AND otd.activo = TRUE
                ORDER BY i.descripcion
            '''
            
            cur.execute(query_detalle, (id_orden,))
            rows_detalle = cur.fetchall()
            
            detalle = []
            for row in rows_detalle:
                detalle.append({
                    'id': row[0],
                    'item_id': row[1],
                    'item_descripcion': row[2],
                    'cantidad_solicitada': float(row[3]),
                    'cantidad_transferida': float(row[4]),
                    'lote': row[5],
                    'fecha_vencimiento': to_iso_date(row[6]) if row[6] else None,
                    'stock_lote_deposito_id': row[7],
                    'unidad_medida': row[8]
                })
            
            return {
                'success': True,
                'cabecera': cabecera,
                'detalle': detalle
            }
            
        except Exception as e:
            print(f"Error en obtener_detalle_orden: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al obtener detalle: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def obtener_lotes_disponibles(self, item_id, deposito_id):
        """
        Obtiene los lotes disponibles de un item en un depósito específico
        """
        query = '''
            SELECT 
                sld.id_stock_lote_deposito,
                sld.lote,
                sld.fecha_vencimiento,
                sld.cantidad_actual,
                sld.precio_compra
            FROM stock_lote_deposito sld
            WHERE sld.item_id = %s
            AND sld.deposito_id = %s
            AND sld.cantidad_actual > 0
            ORDER BY sld.fecha_vencimiento ASC NULLS LAST
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query, (item_id, deposito_id))
            rows = cur.fetchall()
            
            lotes = []
            for row in rows:
                lotes.append({
                    'id_stock_lote_deposito': row[0],
                    'lote': row[1],
                    'fecha_vencimiento': to_iso_date(row[2]) if row[2] else None,
                    'cantidad_actual': float(row[3]),
                    'precio_compra': float(row[4]) if row[4] else 0
                })
            
            return lotes
        except Exception as e:
            print(f"Error en obtener_lotes_disponibles: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def asignar_lotes_transferencia(self, id_orden, detalles, id_usuario):
        """
        Asigna lotes específicos a los items de la orden de transferencia
        detalles = [
            {
                'id_detalle_transferencia': 1,
                'cantidad_transferida': 100,
                'lote': 'L001',
                'fecha_vencimiento': '2025-12-31',
                'stock_lote_deposito_id': 5
            }
        ]
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            for detalle in detalles:
                query = '''
                    UPDATE orden_transferencia_mp_detalle
                    SET cantidad_transferida = %s,
                        lote = %s,
                        fecha_vencimiento = %s,
                        stock_lote_deposito_id = %s
                    WHERE id_detalle_transferencia = %s
                '''
                
                cur.execute(query, (
                    detalle.get('cantidad_transferida'),
                    detalle.get('lote'),
                    detalle.get('fecha_vencimiento'),
                    detalle.get('stock_lote_deposito_id'),
                    detalle.get('id_detalle_transferencia')
                ))
            
            # Actualizar usuario modificador de la orden
            cur.execute('''
                UPDATE orden_transferencia_mp
                SET usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP
                WHERE id_orden_transferencia = %s
            ''', (id_usuario, id_orden))
            
            con.commit()
            
            return {
                'success': True,
                'message': 'Lotes asignados correctamente'
            }
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en asignar_lotes_transferencia: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al asignar lotes: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def ejecutar_transferencia(self, id_orden, id_usuario):
        """
        Ejecuta la transferencia llamando a la función de PostgreSQL
        que actualiza el stock
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Llamar a la función de PostgreSQL que procesa la transferencia
            cur.execute('SELECT procesar_transferencia_mp(%s, %s)', (id_orden, id_usuario))
            resultado = cur.fetchone()[0]
            
            con.commit()
            
            return resultado
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en ejecutar_transferencia: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al ejecutar transferencia: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    def anular_orden_transferencia(self, id_orden, id_usuario):
        """
        Anula una orden de transferencia
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener ID del estado "Anulado"
            cur.execute("SELECT id FROM estados WHERE descripcion ILIKE '%anulad%' LIMIT 1")
            estado_anulado = cur.fetchone()
            
            if not estado_anulado:
                return {'success': False, 'message': 'Estado Anulado no encontrado'}
            
            query = '''
                UPDATE orden_transferencia_mp
                SET estado_id = %s,
                    usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP
                WHERE id_orden_transferencia = %s
            '''
            
            cur.execute(query, (estado_anulado[0], id_usuario, id_orden))
            con.commit()
            
            return {'success': True, 'message': 'Orden anulada correctamente'}
            
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en anular_orden_transferencia: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error al anular: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def obtener_producto_por_programa_produccion(self, id_programa):
            sql = """
                SELECT ab.id_detalle,ab.codigo_item,concat(ab.codigo_item, ' - ',i.descripcion ) as descripcion_pt,
                ab.cantidad
                FROM programa_produccion a
                join programa_produccion_detalle ab on ab.id_programa = a.id_programa 
                join items i on i.codigo_item = ab.codigo_item 
                where a.id_estado in(5,18) and ab.id_programa = %s and estado_op != 'FINALIZADO'
            """
            #obtener conexion
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            # diccionario
            dicc = []
            try:
                cur.execute(sql, (id_programa,))
                resul = cur.fetchall()
                for item in resul:
                    dicc.append({
                        'id_detalle': item[0],
                        'codigo_item': item[1],
                        'descripcion_pt': item[2],
                        'cantidad': item[3]
                    })
                return dicc
            except Exception as e:
                print(f"Error en obtener_programa_producto: {str(e)}")
                return
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()

    def obtener_versiones_formula(self, codigo_item, programa_id):
        """
        Obtiene las versiones de una fórmula específica y las cantidades del programa.
        """
        query_versiones = '''
            SELECT a.id_formula, concat(a.nombre_formula,' - ', vf.descripcion) AS version_for
            FROM cab_formula a
            JOIN versiones_formula vf ON vf.id_version = a.id_version 
            WHERE a.id_estado = 1 AND a.id_producto_final = %s
        '''
        query_cantidad_progra = '''
            SELECT deta.id_detalle, deta.id_programa, deta.codigo_item, deta.cantidad
            FROM programa_produccion_detalle deta
            WHERE deta.codigo_item = %s AND deta.id_programa = %s
        '''

        conexion = Conexion()
        con = None
        cur = None

        resultado = {
            'success': True,
            'versiones': [],
            'detalle_cantidad': []
        }

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # 🔹 Obtener versiones de la fórmula
            cur.execute(query_versiones, (codigo_item,))
            rows = cur.fetchall()
            for row in rows:
                resultado['versiones'].append({
                    'id_formula': row[0],
                    'version_for': row[1],
                })

            # 🔹 Obtener cantidades del programa
            cur.execute(query_cantidad_progra, (codigo_item, programa_id))
            rows = cur.fetchall()
            for row in rows:
                resultado['detalle_cantidad'].append({
                    'id_detalle': row[0],
                    'id_programa': row[1],
                    'codigo_item': row[2],
                    'cantidad': float(row[3])
                })

            return resultado

        except Exception as e:
            print(f"Error en obtener_versiones_formula: {e}")
            return {'success': False, 'message': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

  


    def guardar_pedido_mp(self, datos, id_usuario):
        """
        Guarda o actualiza un pedido de materia prima.
        Incluye validación para evitar registrar dos veces el mismo producto
        en el mismo programa de producción (si no está anulado).
        """
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            print("Creando nuevo pedido...")

            # ============================================================
            # 🚨 VALIDAR DUPLICADOS
            # ============================================================
            programa_id = datos.get('programa_produccion_id')
            productos = datos.get('productos', [])
            programa_id = datos.get('programa_produccion_id')

            ESTADO_ANULADO_ID = 14  # 🔹 Usamos directamente el ID conocido

            for producto in productos:
                codigo_prod = producto.get('producto_producir_id')

                if programa_id is None or codigo_prod is None:
                    raise Exception(
                        f"Error: parámetros inválidos. programa_id={programa_id}, producto_id={codigo_prod}"
                    )

                query_verificar = '''
                    SELECT COUNT(*)
                    FROM pedido_materia_prima_cabecera cab
                    JOIN pedido_materia_prima_detalle_productos det 
                        ON det.id_pedido_mp = cab.id_pedido_mp
                    WHERE cab.programa_produccion_id = %s
                    AND det.producto_producir_id = %s
                    AND cab.estado_id <> %s
                '''
                print(f"📊 Ejecutando consulta con params: (programa={programa_id}, producto={codigo_prod}, excluye_estado={ESTADO_ANULADO_ID})")

                cur.execute(query_verificar, (programa_id, codigo_prod, ESTADO_ANULADO_ID))
                row = cur.fetchone()
                existe = row[0] if row else 0

                print(f"Resultado duplicado: {existe}")

                if existe > 0:
                    raise Exception(
                        f"⚠️ Ya existe un pedido registrado para el producto {codigo_prod} en el mismo programa de producción."
                    )

            # ============================================================
            # GENERAR NRO DE PEDIDO
            # ============================================================
            sqldocu = '''SELECT nro_actual FROM tipo_documento WHERE id_tipo_documento = %s'''
            cur.execute(sqldocu, (datos.get('tipo_documento'),))
            nro_actual = cur.fetchone()[0]
            nro_pedido = int(nro_actual) + 1
            print(f"Número de pedido generado: {nro_pedido}")

            # ============================================================
            # INSERTAR CABECERA
            # ============================================================
            query_insert_cabecera = '''
                INSERT INTO pedido_materia_prima_cabecera (
                    establecimiento_id,
                    nro_pedido,
                    tipo_documento_id,
                    fecha_pedido,
                    deposito_destino_id,
                    estado_id,
                    programa_produccion_id,
                    observaciones,
                    usuario_creador_id,
                    activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                RETURNING id_pedido_mp
            '''

            cur.execute(query_insert_cabecera, (
                datos.get('establecimiento_id'),
                nro_pedido,
                datos.get('tipo_documento'),
                datos.get('fecha_pedido'),
                datos.get('deposito_destino_id'),
                datos.get('estado'),
                datos.get('programa_produccion_id'),
                datos.get('observaciones'),
                id_usuario
            ))

            id_pedido = cur.fetchone()[0]
            print(f"🆔 ID pedido creado: {id_pedido}")

            # ============================================================
            # INSERTAR PRODUCTOS
            # ============================================================
            programa_produccion_id = datos.get('programa_produccion_id')
            print(f"Insertando {len(productos)} productos...")

            for idx, producto in enumerate(productos):
                print(f"  Producto {idx + 1}: {producto}")

                query_insert_producto = '''
                    INSERT INTO pedido_materia_prima_detalle_productos (
                        id_pedido_mp,
                        programa_produccion_id,
                        producto_producir_id,
                        formula_id,
                        cantidad_producir,
                        activo
                    )
                    VALUES (%s, %s, %s, %s, %s, TRUE)
                    RETURNING id_detalle_producto
                '''

                cur.execute(query_insert_producto, (
                    id_pedido,
                    programa_produccion_id,
                    producto.get('producto_producir_id'),
                    producto.get('formula_id'),
                    producto.get('cantidadProducir')
                ))

                id_detalle_producto = cur.fetchone()[0]
                print(f"    → ID detalle producto creado: {id_detalle_producto}")

                # ============================================================
                # INSERTAR INSUMOS DEL PRODUCTO
                # ============================================================
                insumos = datos.get('detalles', [])
                insumos_producto = [i for i in insumos if i.get('productoId') == producto.get('id')]

                print(f"    → Insertando {len(insumos_producto)} insumos...")

                for insumo in insumos_producto:
                    query_insert_insumo = '''
                        INSERT INTO pedido_materia_prima_detalle_insumos (
                            id_detalle_producto,
                            id_pedido_mp,
                            id_detalle_formula,
                            item_id,
                            id_unidad_conversion,
                            cantidad_solicitar,
                            total_equivalente,
                            activo
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)
                    '''

                    total_equiv = insumo.get('totalEquivalente') or insumo.get('cantidadCalculada')

                    cur.execute(query_insert_insumo, (
                        id_detalle_producto,
                        id_pedido,
                        insumo.get('id_detalle'),
                        insumo.get('itemId'),
                        insumo.get('unidad_medida_conversion_id'),
                        insumo.get('cantidadCalculada'),
                        total_equiv
                    ))

                    print(f"      → Insumo: {insumo.get('itemDescripcion')}")
                    print(f"         Cantidad solicitada: {insumo.get('cantidadCalculada')} {insumo.get('unidad_medida_conversion')}")
                    print(f"         Total equivalente: {total_equiv}")

            # ============================================================
            # ACTUALIZAR NRO DE DOCUMENTO
            # ============================================================
            sqldocup = '''UPDATE tipo_documento SET nro_actual = %s WHERE id_tipo_documento = %s'''
            cur.execute(sqldocup, (nro_pedido, datos.get('tipo_documento')))

            con.commit()
            print("✅ Pedido guardado exitosamente")

            return {
                'success': True,
                'id_pedido': id_pedido,
                'nro_pedido': str(nro_pedido),
                'message': 'Pedido guardado correctamente'
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"❌ Error en guardar_pedido_mp: {e}")
            import traceback
            traceback.print_exc()

            # ✅ Si el mensaje ya es claro (por ejemplo, empieza con ⚠️ o Error:), lo enviamos tal cual
            mensaje_error = str(e)
            if not mensaje_error.startswith(("⚠️", "Error")):
                mensaje_error = f"Error al guardar: {mensaje_error}"

            return {
                'success': False,
                'message': mensaje_error
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()


    def listar_pedidos_pendientes(self):
        """
        Lista todos los pedidos en estado Pendiente para procesar transferencias
        """
        query = '''
            SELECT 
                pmc.id_pedido_mp,
                pmc.nro_pedido,
                pmc.fecha_pedido,
                pp.nombre_produccion as programa_produccion,
                d.descripcion as deposito_destino,
                est.descripcion as estado
            FROM pedido_materia_prima_cabecera pmc
            INNER JOIN programa_produccion pp ON pmc.programa_produccion_id = pp.id_programa
            INNER JOIN depositos d ON pmc.deposito_destino_id = d.id
            INNER JOIN estados est ON pmc.estado_id = est.id
            WHERE est.descripcion = 'Pendiente'
            AND pmc.activo = TRUE
            ORDER BY pmc.fecha_pedido DESC, pmc.nro_pedido DESC
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            
            pedidos = []
            for row in rows:
                pedidos.append({
                    'id': row[0],
                    'nro_pedido': row[1],
                    'fecha_pedido': to_iso_date(row[2]) if row[2] else str(row[2]),
                    'programa_produccion': row[3],
                    'deposito_destino': row[4],
                    'estado': row[5]
                })
            
            print(f"✅ Encontrados {len(pedidos)} pedidos pendientes")
            return pedidos
            
        except Exception as e:
            print(f"❌ Error en listar_pedidos_pendientes: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()


# ============================================
    # ACTUALIZAR MÉTODO EXISTENTE
    # ============================================
    
    def listar_pedidos_pendientes(self):
        """
        REEMPLAZAR EL MÉTODO EXISTENTE CON ESTE
        Lista todos los pedidos en estado Pendiente para procesar transferencias
        """
        query = '''
            SELECT 
                pmc.id_pedido_mp,
                pmc.nro_pedido,
                pmc.fecha_pedido,
                pp.nombre_produccion as programa_produccion,
                d.descripcion as deposito_destino,
                est.descripcion as estado
            FROM pedido_materia_prima_cabecera pmc
            INNER JOIN programa_produccion pp ON pmc.programa_produccion_id = pp.id_programa
            INNER JOIN depositos d ON pmc.deposito_destino_id = d.id
            INNER JOIN estados est ON pmc.estado_id = est.id
            WHERE est.descripcion = 'Pendiente'
            AND pmc.activo = TRUE
            ORDER BY pmc.fecha_pedido DESC, pmc.nro_pedido DESC
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            
            pedidos = []
            for row in rows:
                pedidos.append({
                    'id': row[0],
                    'nro_pedido': row[1],
                    'fecha_pedido': to_iso_date(row[2]) if row[2] else str(row[2]),
                    'programa_produccion': row[3],
                    'deposito_destino': row[4],
                    'estado': row[5]
                })
            
            print(f"✅ Encontrados {len(pedidos)} pedidos pendientes")
            # ✅ CAMBIO PRINCIPAL: Retornar diccionario con success
            return {
                'success': True,
                'data': pedidos
            }
            
        except Exception as e:
            print(f"❌ Error en listar_pedidos_pendientes: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al listar pedidos: {str(e)}',
                'data': []
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()


    # ============================================
    # MÉTODOS NUEVOS PARA FIFO
    # ============================================
    
    
    def obtener_lotes_disponibles_fifo(self, item_id, deposito_id):
        """
        Obtiene los lotes disponibles de un item en un depósito específico
        ORDENADOS POR FIFO (First In, First Out):
        1. Primero por fecha de vencimiento más próxima
        2. Luego por fecha de COMPRA más antigua (CORREGIDO: era fecha_creacion)
        """
        query = '''
            SELECT 
                sld.id,
                sld.lote,
                sld.cantidad AS cantidad_disponible,
                sld.fecha_vencimiento,
                um.abreviatura as unidad,
                sld.fecha_compra
            FROM stock_lote_deposito sld
            INNER JOIN items i ON sld.items_codigo = i.codigo_item
            INNER JOIN unidad_medida um ON i.id_unidad_medida = um.id
            WHERE sld.items_codigo = %s
            AND sld.deposito_id = %s
            AND sld.cantidad > 0
            ORDER BY 
                CASE 
                    WHEN sld.fecha_vencimiento IS NULL THEN 1
                    ELSE 0
                END,
                sld.fecha_vencimiento ASC NULLS LAST,
                sld.fecha_compra ASC NULLS LAST
        '''
        
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            cur.execute(query, (item_id, deposito_id))
            rows = cur.fetchall()
            
            lotes = []
            for row in rows:
                lotes.append({
                    'id': row[0],
                    'lote': row[1],
                    'cantidad_disponible': float(row[2]),
                    'fecha_vencimiento': to_iso_date(row[3]) if row[3] else None,
                    'unidad': row[4]
                })
            
            print(f"✅ Encontrados {len(lotes)} lotes (FIFO) para item {item_id} en depósito {deposito_id}")
            return lotes
            
        except Exception as e:
            print(f"❌ Error en obtener_lotes_disponibles_fifo: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    
    def calcular_asignacion_lotes_fifo(self, item_id, deposito_id, cantidad_necesaria):
        """
        MÉTODO NUEVO
        Calcula automáticamente qué lotes usar para cubrir una cantidad necesaria
        usando la estrategia FIFO (First In, First Out)
        """
        try:
            # Obtener lotes ordenados por FIFO
            lotes_disponibles = self.obtener_lotes_disponibles_fifo(item_id, deposito_id)
            
            if not lotes_disponibles:
                return {
                    'success': False,
                    'message': f'No hay lotes disponibles para el item {item_id} en el depósito {deposito_id}',
                    'lotes_asignados': [],
                    'cantidad_cubierta': 0.0,
                    'cantidad_faltante': cantidad_necesaria
                }
            
            lotes_asignados = []
            cantidad_restante = float(cantidad_necesaria)
            
            # Recorrer lotes en orden FIFO y asignar cantidades
            for lote in lotes_disponibles:
                if cantidad_restante <= 0:
                    break
                
                stock_disponible = float(lote['cantidad_disponible'])
                cantidad_a_tomar = min(cantidad_restante, stock_disponible)
                
                lotes_asignados.append({
                    'id_registro_stock': lote['id'],
                    'lote': lote['lote'],
                    'cantidad_a_transferir': cantidad_a_tomar,
                    'stock_disponible': stock_disponible,
                    'fecha_vencimiento': lote['fecha_vencimiento'],
                    'unidad': lote['unidad']
                })
                
                cantidad_restante -= cantidad_a_tomar
                
                print(f"  📦 Lote {lote['lote']}: Tomando {cantidad_a_tomar} de {stock_disponible} disponibles")
            
            cantidad_cubierta = float(cantidad_necesaria) - cantidad_restante
            
            resultado = {
                'success': True,
                'lotes_asignados': lotes_asignados,
                'cantidad_cubierta': cantidad_cubierta,
                'cantidad_faltante': max(0, cantidad_restante)
            }
            
            if cantidad_restante > 0:
                resultado['success'] = False
                resultado['message'] = f'Stock insuficiente. Disponible: {cantidad_cubierta}, Requerido: {cantidad_necesaria}'
            
            return resultado
            
        except Exception as e:
            print(f"❌ Error en calcular_asignacion_lotes_fifo: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al calcular asignación de lotes: {str(e)}',
                'lotes_asignados': [],
                'cantidad_cubierta': 0.0,
                'cantidad_faltante': cantidad_necesaria
            }
    
    
    def validar_stock_deposito(self, id_pedido, deposito_id):
        """
        MÉTODO NUEVO
        Valida si un depósito tiene suficiente stock para un pedido
        usando asignación FIFO
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            print(f"\n🔍 Validando stock en depósito {deposito_id} para pedido {id_pedido}")
            
            # Obtener nombre del depósito
            query_deposito = '''
                SELECT descripcion FROM depositos WHERE id = %s
            '''
            cur.execute(query_deposito, (deposito_id,))
            deposito_info = cur.fetchone()
            
            if not deposito_info:
                return {
                    'success': False,
                    'message': f'Depósito {deposito_id} no encontrado'
                }
            
            deposito_nombre = deposito_info[0]
            
            # Obtener insumos del pedido
            query_insumos = '''
                SELECT 
                    pdi.item_id,
                    i.descripcion AS item_descripcion,
                    pdi.total_equivalente
                FROM pedido_materia_prima_detalle_insumos pdi
                INNER JOIN items i ON pdi.item_id = i.codigo_item
                WHERE pdi.id_pedido_mp = %s
                AND pdi.activo = TRUE
            '''
            
            cur.execute(query_insumos, (id_pedido,))
            rows_insumos = cur.fetchall()
            
            insumos_validados = []
            todo_cubierto = True
            
            # Validar cada insumo con FIFO
            for row in rows_insumos:
                item_id = row[0]
                item_descripcion = row[1]
                cantidad_necesaria = float(row[2])
                
                print(f"   📦 Validando item {item_id}: {cantidad_necesaria} unidades")
                
                # Calcular asignación FIFO para este depósito
                resultado_fifo = self.calcular_asignacion_lotes_fifo(
                    item_id=item_id,
                    deposito_id=deposito_id,
                    cantidad_necesaria=cantidad_necesaria
                )
                
                cantidad_cubierta = resultado_fifo.get('cantidad_cubierta', 0)
                cantidad_faltante = resultado_fifo.get('cantidad_faltante', 0)
                
                if cantidad_faltante > 0:
                    todo_cubierto = False
                    print(f"      ⚠️ Stock insuficiente. Cubierto: {cantidad_cubierta}, Falta: {cantidad_faltante}")
                else:
                    print(f"      ✅ Stock suficiente. Cubierto: {cantidad_cubierta}")
                
                insumos_validados.append({
                    'item_id': item_id,
                    'item_descripcion': item_descripcion,
                    'cantidad_necesaria': cantidad_necesaria,
                    'cantidad_cubierta': cantidad_cubierta,
                    'cantidad_faltante': cantidad_faltante,
                    'lotes_asignados': resultado_fifo.get('lotes_asignados', [])
                })
            
            return {
                'success': True,
                'deposito_id': deposito_id,
                'deposito_nombre': deposito_nombre,
                'insumos': insumos_validados,
                'todo_cubierto': todo_cubierto
            }
            
        except Exception as e:
            print(f"❌ Error en validar_stock_deposito: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al validar stock: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    

    def procesar_transferencia_mp_multiple_depositos(self, id_pedido, depositos_origen, id_usuario, datos_transferencia):
        """
        MÉTODO CORREGIDO
        Procesa transferencia desde MÚLTIPLES depósitos origen con FIFO automático
        """
        conexion = Conexion()
        con = None
        cur = None
        
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            print(f"\n🔄 Procesando transferencia desde {len(depositos_origen)} depósito(s)")
            
            # ============================================
            # 1. VALIDAR PEDIDO
            # ============================================
            query_validar = '''
                SELECT 
                    pmc.id_pedido_mp,
                    pmc.deposito_destino_id,
                    est.descripcion as estado
                FROM pedido_materia_prima_cabecera pmc
                INNER JOIN estados est ON pmc.estado_id = est.id
                WHERE pmc.id_pedido_mp = %s
                AND pmc.activo = TRUE
            '''
            
            cur.execute(query_validar, (id_pedido,))
            pedido = cur.fetchone()
            
            if not pedido:
                raise Exception(f"No se encontró el pedido con ID: {id_pedido}")
            
            deposito_destino_id = pedido[1]
            estado_actual = pedido[2]
            
            if estado_actual != 'Pendiente':
                raise Exception(f"El pedido debe estar en estado 'Pendiente'. Estado actual: {estado_actual}")
            
            print(f"   ✓ Pedido validado")
            print(f"   → Depósito destino: {deposito_destino_id}")
            
            # ============================================
            # 2. PROCESAR CADA DEPÓSITO ORIGEN
            # ============================================
            for deposito_info in depositos_origen:
                deposito_origen_id = deposito_info['deposito_id']
                asignaciones = deposito_info['asignaciones']
                
                print(f"\n   📦 Procesando depósito origen: {deposito_origen_id}")
                
                for asignacion in asignaciones:
                    item_id = asignacion['item_id']
                    lotes_asignados = asignacion.get('lotes_asignados', [])
                    
                    if asignacion.get('cantidad_cubierta', 0) == 0:
                        print(f"      ⏭️ Saltando item {item_id} (sin stock en este depósito)")
                        continue
                    
                    print(f"      [{item_id}] {asignacion['item_descripcion']}")
                    print(f"         Lotes a transferir: {len(lotes_asignados)}")
                    
                    # ============================================
                    # 2.1. PROCESAR CADA LOTE
                    # ============================================
                    for idx, lote in enumerate(lotes_asignados, 1):
                        id_registro_stock = lote['id_registro_stock']
                        cantidad_transferir = lote['cantidad_a_transferir']
                        numero_lote = lote['lote']
                        fecha_vencimiento = lote.get('fecha_vencimiento')
                        
                        print(f"         [{idx}] Lote {numero_lote}: {cantidad_transferir} unidades")
                        
                        # ============================================
                        # VALIDAR STOCK DISPONIBLE Y OBTENER DATOS DEL ORIGEN
                        # ============================================
                        query_stock = '''
                            SELECT 
                                cantidad,
                                compra_fac_id,
                                proveedor_id,
                                precio_compra,
                                fecha_compra
                            FROM stock_lote_deposito
                            WHERE id = %s
                            AND deposito_id = %s
                        '''
                        
                        cur.execute(query_stock, (id_registro_stock, deposito_origen_id))
                        stock_info = cur.fetchone()
                        
                        if not stock_info:
                            raise Exception(f"No se encontró stock para el lote {numero_lote}")
                        
                        cantidad_disponible = float(stock_info[0])
                        compra_fac_id = stock_info[1]
                        proveedor_id = stock_info[2]
                        precio_compra = stock_info[3]
                        fecha_compra = stock_info[4]
                        
                        if cantidad_disponible < cantidad_transferir:
                            raise Exception(
                                f"Stock insuficiente para item {item_id}, lote {numero_lote}. "
                                f"Disponible: {cantidad_disponible}, Solicitado: {cantidad_transferir}"
                            )
                        
                        # ============================================
                        # DESCONTAR DEL ORIGEN
                        # ============================================
                        query_descontar = '''
                            UPDATE stock_lote_deposito
                            SET cantidad = cantidad - %s
                            WHERE id = %s
                        '''
                        
                        cur.execute(query_descontar, (cantidad_transferir, id_registro_stock))
                        print(f"            ✓ Descontado del depósito {deposito_origen_id}")
                        
                        # ============================================
                        # AGREGAR AL DESTINO
                        # ============================================
                        query_buscar_lote_destino = '''
                            SELECT id, cantidad
                            FROM stock_lote_deposito
                            WHERE deposito_id = %s
                            AND lote = %s
                            AND items_codigo = %s
                        '''
                        
                        cur.execute(query_buscar_lote_destino, (deposito_destino_id, numero_lote, item_id))
                        lote_destino = cur.fetchone()
                        
                        if lote_destino:
                            # ============================================
                            # ACTUALIZAR LOTE EXISTENTE EN DESTINO
                            # ============================================
                            query_actualizar_destino = '''
                                UPDATE stock_lote_deposito
                                SET cantidad = cantidad + %s
                                WHERE id = %s
                            '''
                            
                            cur.execute(query_actualizar_destino, (cantidad_transferir, lote_destino[0]))
                            print(f"            ✓ Agregado al lote existente en destino")
                        else:
                            # ============================================
                            # CREAR NUEVO LOTE EN DESTINO
                            # ============================================
                            query_insert_destino = '''
                                INSERT INTO stock_lote_deposito (
                                    items_codigo,
                                    lote,
                                    deposito_id,
                                    cantidad,
                                    fecha_vencimiento,
                                    compra_fac_id,
                                    proveedor_id,
                                    precio_compra,
                                    fecha_compra
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            '''
                            
                            cur.execute(query_insert_destino, (
                                item_id,
                                numero_lote,
                                deposito_destino_id,
                                cantidad_transferir,
                                fecha_vencimiento if fecha_vencimiento else None,
                                compra_fac_id,
                                proveedor_id,
                                precio_compra,
                                fecha_compra
                            ))
                            print(f"            ✓ Creado nuevo lote en destino")
            
            # ============================================
            # 3. ACTUALIZAR ESTADO DEL PEDIDO
            # ============================================
            query_actualizar_pedido = '''
                UPDATE pedido_materia_prima_cabecera
                SET estado_id = (SELECT id FROM estados WHERE descripcion = 'Completado' LIMIT 1),
                    usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP
                WHERE id_pedido_mp = %s
            '''
            
            cur.execute(query_actualizar_pedido, (id_usuario, id_pedido))
            print(f"\n   ✓ Estado del pedido actualizado a 'Completado'")
            
            # ============================================
            # 4. COMMIT
            # ============================================
            con.commit()
            print("\n✅ Transferencia completada exitosamente")
            
            return {
                'success': True,
                'message': f'Transferencia completada desde {len(depositos_origen)} depósito(s)',
                'nro_orden': f"TRF-{id_pedido}"
            }
            
        except Exception as e:
            if con:
                con.rollback()
                print("\n❌ Se hizo ROLLBACK de la transacción")
            
            print(f"❌ Error en procesar_transferencia_mp_multiple_depositos: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'success': False,
                'message': f'Error al procesar: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
        
    def anular_pedido_mp(self, id_pedido, motivo_anulacion, id_usuario):
        """
        MÉTODO COMPLETO:
        Anula un pedido de materia prima, actualizando estado, motivo y usuario.
        """
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            # Constantes de estado
            ESTADO_PENDIENTE = 5
            ESTADO_ANULADO = 14

            # Actualizar estado, motivo y fecha
            query = '''
                UPDATE pedido_materia_prima_cabecera
                SET estado_id = %s,
                    motivo_anulacion = %s,
                    usuario_modificador_id = %s,
                    fecha_modificacion = CURRENT_TIMESTAMP,
                    fecha_anulacion = CURRENT_TIMESTAMP
                WHERE id_pedido_mp = %s
                AND estado_id = %s
            '''

            cur.execute(query, (
                ESTADO_ANULADO,
                motivo_anulacion,
                id_usuario,
                id_pedido,
                ESTADO_PENDIENTE
            ))

            if cur.rowcount == 0:
                raise Exception("No se pudo anular el pedido. Verifique que esté en estado 'Pendiente'.")

            con.commit()

            return {
                'success': True,
                'message': '✅ Pedido anulado exitosamente.'
            }

        except Exception as e:
            if con:
                con.rollback()

            print(f"Error en anular_pedido_mp: {e}")
            import traceback
            traceback.print_exc()

            return {
                'success': False,
                'message': f'❌ Error al anular pedido: {str(e)}'
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()


    def getNecesidadesPorProgramaYProducto(self, programa_id, producto_id):
        """
        Retorna la lista de materias primas necesarias
        para producir un producto ESPECÍFICO dentro de un programa.
        También retorna la cantidad del producto a producir.
        
        CORREGIDO: Ahora busca el pedido que contenga específicamente 
        el producto solicitado, no solo el último pedido del programa.
        """
        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            # 🔧 SOLUCIÓN: Buscar pedido que tenga ESPECÍFICAMENTE este producto
            print(f"🔍 Buscando pedido para programa {programa_id} y producto {producto_id}")
            
            cur.execute("""
                SELECT DISTINCT pmc.id_pedido_mp, pmc.nro_pedido, pmc.fecha_pedido
                FROM pedido_materia_prima_cabecera pmc
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmc.id_pedido_mp = pmdp.id_pedido_mp
                WHERE pmc.programa_produccion_id = %s 
                AND pmdp.producto_producir_id = %s
                AND pmc.activo = TRUE 
                AND pmdp.activo = TRUE
                AND pmc.estado_id <> 5
                ORDER BY pmc.fecha_pedido DESC
                LIMIT 1;
            """, (programa_id, producto_id))
            
            pedido = cur.fetchone()

            if not pedido:
                print(f"❌ No se encontró pedido para programa {programa_id} y producto {producto_id}")
                return {
                    'success': False,
                    'message': f'No se encontró pedido de materia prima para el producto {producto_id} en el programa {programa_id}.'
                }

            id_pedido_mp = pedido[0]
            nro_pedido = pedido[1] 
            fecha_pedido = pedido[2]
            
            print(f"✅ Encontrado pedido MP {id_pedido_mp} (Nro: {nro_pedido}) del {fecha_pedido}")

            # 2️⃣ Buscar el detalle del producto y su cantidad a producir
            cur.execute("""
                SELECT id_detalle_producto, cantidad_producir,formula_id
                FROM pedido_materia_prima_detalle_productos
                WHERE id_pedido_mp = %s AND producto_producir_id = %s AND activo = TRUE
                LIMIT 1;
            """, (id_pedido_mp, producto_id))
            detalle_prod = cur.fetchone()

            if not detalle_prod:
                print(f"❌ Producto {producto_id} no encontrado en pedido {id_pedido_mp}")
                return {
                    'success': False,
                    'message': f'El producto {producto_id} no está asociado al pedido de materia prima {id_pedido_mp}.'
                }

            id_detalle_producto = detalle_prod[0]
            cantidad_producir = float(detalle_prod[1])  # Cantidad del producto a producir
            formula_id = detalle_prod[2]
            
            print(f"📦 Detalle producto ID: {id_detalle_producto}, Cantidad: {cantidad_producir}")

            # 3️⃣ Traer los insumos y cantidades necesarias
            cur.execute("""
                SELECT 
                    i.codigo_item,
                    i.descripcion,
                    pdi.cantidad_solicitar,
                    COALESCE(um.abreviatura, '-') AS unidad_medida,
                    COALESCE(pdi.total_equivalente, 0)
                FROM pedido_materia_prima_detalle_insumos pdi
                INNER JOIN items i ON pdi.item_id = i.codigo_item
                LEFT JOIN unidad_medida um ON pdi.id_unidad_conversion = um.id
                WHERE pdi.id_detalle_producto = %s
                AND pdi.id_pedido_mp = %s
                AND pdi.activo = TRUE
                ORDER BY i.descripcion;
            """, (id_detalle_producto, id_pedido_mp))

            rows = cur.fetchall()

            if not rows:
                print(f"❌ No hay insumos para detalle producto {id_detalle_producto}")
                return {
                    'success': False,
                    'message': f'No hay insumos cargados para el producto {producto_id} en el pedido {id_pedido_mp}.'
                }

            necesidades = [
                {
                    'codigo_item': r[0],
                    'descripcion': r[1],
                    'cantidad_solicitar': float(r[2]),
                    'unidad_medida': r[3],
                    'total_equivalente': float(r[4])
                } for r in rows
            ]

            print(f"✅ RESULTADO:")
            print(f"   Producto {producto_id}: {cantidad_producir} unidades a producir")
            print(f"   Pedido MP: {id_pedido_mp} (Nro: {nro_pedido})")
            print(f"   Necesidades: {len(necesidades)} insumos")
            for n in necesidades:
                print(f"     - {n['codigo_item']}: {n['cantidad_solicitar']} {n['unidad_medida']}")

            return {
                'success': True,
                'necesidades': necesidades,
                'cantidad_producir': cantidad_producir,  
                'formula_id': formula_id,
                'id_pedido_mp': id_pedido_mp,
                'id_detalle_producto': id_detalle_producto,
                'nro_pedido': nro_pedido,  # Info adicional para debug
                'fecha_pedido': str(fecha_pedido)  # Info adicional para debug
            }

        except Exception as e:
            print(f"❌ Error en getNecesidadesPorProgramaYProducto: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()
                
    def get_consumos_por_periodo(self, fecha_desde, fecha_hasta):
            """
            Obtiene consumos de materia prima por período para reportes
            Basado en la tabla prod_consumos_detalle_mp
            """
            conexion = Conexion()
            con = None
            cur = None
            
            try:
                con = conexion.getConexion()
                cur = con.cursor()
                
                query = """
                    SELECT 
                        opc.nro_orden,
                        cmd.fecha_creacion as fecha_consumo,
                        cmd.items_codigo,
                        i.descripcion as descripcion_materia_prima,
                        cmd.lote_consumido as nro_lote,
                        cmd.cantidad_consumida,
                        cmd.unidad_medida,
                        cmd.precio_compra,
                        (cmd.cantidad_consumida * COALESCE(cmd.precio_compra, 0)) as costo_total,
                        prod.descripcion as producto_final,
                        opc.producto_id
                    FROM prod_consumos_detalle_mp cmd
                    INNER JOIN orden_produccion_cabecera opc ON opc.id = cmd.orden_produccion_id
                    LEFT JOIN items i ON i.codigo_item = cmd.items_codigo
                    LEFT JOIN items prod ON prod.codigo_item = opc.producto_id
                    WHERE cmd.activo = TRUE
                """
                
                params = []
                
                if fecha_desde:
                    query += " AND DATE(cmd.fecha_creacion) >= %s"
                    params.append(fecha_desde)
                
                if fecha_hasta:
                    query += " AND DATE(cmd.fecha_creacion) <= %s"
                    params.append(fecha_hasta)
                
                query += " ORDER BY cmd.fecha_creacion DESC"
                
                cur.execute(query, tuple(params) if params else None)
                rows = cur.fetchall()
                
                consumos = []
                for row in rows:
                    consumos.append({
                        'nro_orden_produccion': row[0],
                        'fecha_consumo': str(row[1]).split()[0] if row[1] else '',
                        'codigo_materia_prima': row[2],
                        'descripcion_materia_prima': row[3] if row[3] else '',
                        'nro_lote': row[4] if row[4] else '',
                        'cantidad_consumida': float(row[5]) if row[5] else 0,
                        'unidad_medida': row[6] if row[6] else '',
                        'precio_unitario': float(row[7]) if row[7] else 0,
                        'costo_total': float(row[8]) if row[8] else 0,
                        'producto_final': row[9] if row[9] else '',
                        'codigo_producto_final': row[10]
                    })
                
                print(f"✅ Encontrados {len(consumos)} consumos de materia prima")
                return consumos
                
            except Exception as e:
                print(f"❌ Error en get_consumos_por_periodo: {e}")
                import traceback
                traceback.print_exc()
                return []
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()