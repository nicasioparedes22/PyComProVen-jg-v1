from app.conexion.Conexion import Conexion
import psycopg2
from psycopg2.extras import execute_batch
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, fecha_hora_actual_gmt, from_iso_date,to_iso_date_comparar
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, calcular_impuesto_item
from datetime import datetime, timedelta
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO

class ProgramaProduccionDao:
    def registrar_programa_produccion(self, datos):
        try:
            # 🔹 Crear conexión
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # consultar
            validacion = self.validar_programa_pendiente_existente(
                datos['establecimiento_id'],
                datos['periodo_producir']
                )
            
            if validacion['existe']:
                if validacion['tipo'] == 'periodo_duplicado':
                    return {
                        'success': False,
                        'message': f"Ya existe un programa para el periodo {validacion['periodo_producir']}: '{validacion['nombre_produccion']}' (ID: {validacion['id_programa']}). No puede crear otro programa para el mismo periodo en estado Pendiente."
                    }
                else:  # estado_pendiente
                    return {
                        'success': False,
                        'message': f"Ya existe un programa pendiente: '{validacion['nombre_produccion']}' (ID: {validacion['id_programa']}). Debe finalizarlo o anularlo antes de crear uno nuevo."
                    }
            

            # 🔹 Insertar cabecera
            insert_cabecera = """
                INSERT INTO programa_produccion (
                    nombre_produccion,
                    periodo_producir,
                    fecha_programa,
                    id_estado,
                    total_producir,
                    usuario_creador_id,
                    username_creador,
                    establecimiento_id,
                    fecha_creacion
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                RETURNING id_programa;
            """

            valores_cabecera = (
                datos['nombre_produccion'],
                datos['periodo_producir'],
                to_iso_date_comparar(datos['fecha_programa']),
                datos['id_estado'],
                datos['total_producir'],
                datos['usuario_creador'],
                datos['username_creador'],
                datos['establecimiento_id']
            )

            cur.execute(insert_cabecera, valores_cabecera)
            id_programa = cur.fetchone()[0]

            # 🔹 Insertar detalle(s)
            insert_detalle = """
                INSERT INTO programa_produccion_detalle (
                    id_programa,
                    codigo_item,
                    cantidad,
                    fecha_creacion
                ) VALUES (%s, %s, %s, NOW());
            """

            for item in datos['detalle']:
                cur.execute(insert_detalle, (
                    id_programa,
                    item['codigo_item'],
                    item['cantidad']
                ))

            # 🔹 Confirmar cambios
            con.commit()

            return {
                'success': True,
                'message': 'Programa guardado correctamente',
                'id_programa': id_programa
            }

        except Exception as e:
            # Si algo falla, revertir transacción
            con.rollback()
            return {
                'success': False,
                'message': f'Error al guardar el programa: {str(e)}'
            }

        finally:
            # Cerrar cursores y conexión
            if cur:
                cur.close()
            if con:
                con.close()
     

    def listar_programas_pro(self, establecimiento_id, nombre, periodo, id_estado):
        programas_dict = []
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            query = """
                SELECT 
                    p.id_programa,
                    p.nombre_produccion,
                    p.periodo_producir,
                    p.fecha_programa,
                    p.id_estado,
                    p.total_producir,
                    p.usuario_creador_id,
                    p.username_creador,
                    p.establecimiento_id,
                    p.fecha_creacion,
                    p.fecha_modificacion,
                    p.observaciones,
                    e.descripcion as estado,
                    COUNT(d.codigo_item) as total_items
                FROM programa_produccion p
                LEFT JOIN estados e ON p.id_estado = e.id
                LEFT JOIN programa_produccion_detalle d ON p.id_programa = d.id_programa
                WHERE p.establecimiento_id = %s
            """
            params = [establecimiento_id]
            
            if nombre:
                query += " AND p.nombre_produccion ILIKE %s"
                params.append(f'%{nombre}%')
            
            if periodo:
                query += " AND p.periodo_producir = %s"
                params.append(periodo)
            
            if id_estado:
                query += " AND p.id_estado = %s"
                params.append(id_estado)
            
            query += """ 
                GROUP BY 
                    p.id_programa,
                    p.nombre_produccion,
                    p.periodo_producir,
                    p.fecha_programa,
                    p.id_estado,
                    p.total_producir,
                    p.usuario_creador_id,
                    p.username_creador,
                    p.establecimiento_id,
                    p.fecha_creacion,
                    p.fecha_modificacion,
                    p.observaciones,
                    e.descripcion
                ORDER BY p.id_programa DESC
            """
            
            cur.execute(query, params)
            programas = cur.fetchall()
            
            # Convertir a diccionario
            for programa in programas:
                programas_dict.append({
                    'id_programa': programa[0],
                    'nombre_produccion': programa[1],
                    'periodo_producir': programa[2],
                    'fecha_programa': programa[3].strftime('%Y-%m-%d') if programa[3] else '',
                    'id_estado': programa[4],
                    'total_producir': programa[5],
                    'usuario_creador_id': programa[6],
                    'username_creador': programa[7],
                    'establecimiento_id': programa[8],
                    'fecha_creacion': programa[9].strftime('%Y-%m-%d %H:%M:%S') if programa[9] else '',
                    'fecha_modificacion': programa[10].strftime('%Y-%m-%d %H:%M:%S') if programa[10] else '',
                    'observaciones': programa[11] or '',
                    'estado': programa[12] or 'Sin estado',
                    'total_items': programa[13] or 0
                })
            
            cur.close()
            con.close()
            
            return {
                'success': True,
                'programas': programas_dict
            }
            
        except Exception as e:
            print(f"Error en listar_programas_pro: {str(e)}")
            return {
                'success': False,
                'message': str(e)
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def obtener_programa_completo(self, id_programa):
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener datos del programa
            query_programa = """
                SELECT 
                    p.id_programa,
                    p.nombre_produccion,
                    p.periodo_producir,
                    p.fecha_programa,
                    p.id_estado,
                    p.total_producir,
                    p.usuario_creador_id,
                    p.username_creador,
                    p.establecimiento_id,
                    p.fecha_creacion,
                    p.fecha_modificacion,
                    p.observaciones,
                    e.descripcion as estado
                FROM programa_produccion p
                LEFT JOIN estados e ON p.id_estado = e.id
                WHERE p.id_programa = %s
            """
            cur.execute(query_programa, [id_programa])
            programa_data = cur.fetchone()
            
            if not programa_data:
                cur.close()
                con.close()
                return {
                    'success': False,
                    'message': 'Programa no encontrado'
                }
            
            programa = {
                'id_programa': programa_data[0],
                'nombre_produccion': programa_data[1],
                'periodo_producir': programa_data[2],
                'fecha_programa': programa_data[3].strftime('%Y-%m-%d') if programa_data[3] else '',
                'id_estado': programa_data[4],
                'total_producir': programa_data[5],
                'usuario_creador_id': programa_data[6],
                'username_creador': programa_data[7],
                'establecimiento_id': programa_data[8],
                'fecha_creacion': programa_data[9].strftime('%Y-%m-%d %H:%M:%S') if programa_data[9] else '',
                'fecha_modificacion': programa_data[10].strftime('%Y-%m-%d %H:%M:%S') if programa_data[10] else '',
                'observaciones': programa_data[11] or '',
                'estado': programa_data[12] or 'Sin estado'
            }
            
            # Obtener detalle
            query_detalle = """
                SELECT 
                    0 as id_detalle,
                    d.id_programa,
                    d.codigo_item,
                    d.cantidad,
                    d.observaciones_detalle,
                    d.fecha_creacion,
                    d.fecha_modificacion,
                    i.descripcion,
                    COALESCE(d.estado_op, 'PENDIENTE') as estado_op
                FROM programa_produccion_detalle d
                LEFT JOIN items i ON d.codigo_item = i.codigo_item
                WHERE d.id_programa = %s
                ORDER BY d.fecha_creacion
            """
            cur.execute(query_detalle, [id_programa])
            detalle_data = cur.fetchall()
            
            detalle = []
            for det in detalle_data:
                detalle.append({
                    'id_detalle': det[0],
                    'id_programa': det[1],
                    'codigo_item': det[2],
                    'cantidad': det[3],
                    'observaciones_detalle': det[4] or '',
                    'fecha_creacion': det[5].strftime('%Y-%m-%d %H:%M:%S') if det[5] else '',
                    'fecha_modificacion': det[6].strftime('%Y-%m-%d %H:%M:%S') if det[6] else '',
                    'descripcion': det[7] or '',
                    'estado_op': det[8]
                })

                    # Calcular estado operativo general del programa
            estados_prioridad = {'PENDIENTE': 0, 'VINCULADO': 1, 'EN_PROCESO': 2, 'FINALIZADO': 3}
            estado_ops = [d['estado_op'] for d in detalle]
            estado_max = max(estado_ops, key=lambda x: estados_prioridad.get(x, 0)) if estado_ops else 'PENDIENTE'
            programa['estado_operacion'] = estado_max

            
            cur.close()
            con.close()
            
            return {
                'success': True,
                'programa': programa,
                'detalle': detalle
            }
            
        except Exception as e:
            print(f"Error en obtener_programa_completo: {str(e)}")
            return {
                'success': False,
                'message': str(e)
            }

    def actualizar_programa_produccion(self, datos):
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # 🔹 PASO 1: Verificar que el programa exista y esté en estado Pendiente
            verificar_estado = """
                SELECT p.id_estado, e.descripcion as estado, p.periodo_producir
                FROM programa_produccion p
                LEFT JOIN estados e ON p.id_estado = e.id
                WHERE p.id_programa = %s
            """
            cur.execute(verificar_estado, (datos['id_programa'],))
            resultado = cur.fetchone()

            if not resultado:
                cur.close()
                con.close()
                return {
                    'success': False,
                    'message': 'El programa de producción no existe'
                }

            estado_actual_id = resultado[0]
            estado_actual_nombre = resultado[1]
            periodo_actual = resultado[2]

            # Validar que esté en estado Pendiente
            if estado_actual_id != 5:
                cur.close()
                con.close()
                return {
                    'success': False,
                    'message': f'No se puede actualizar. El programa está en estado "{estado_actual_nombre}". Solo se pueden actualizar programas en estado "Pendiente".'
                }

            # 🔹 NUEVO: Verificar si algún detalle ya está vinculado a producción
            cur.execute("""
                SELECT COUNT(*) FROM programa_produccion_detalle
                WHERE id_programa = %s 
                AND estado_op IN ('VINCULADO', 'EN_PROCESO', 'FINALIZADO')
            """, (datos['id_programa'],))
            if cur.fetchone()[0] > 0:
                cur.close()
                con.close()
                return {
                    'success': False,
                    'message': 'No se puede modificar el programa porque ya está vinculado a producción (estado_op = VINCULADO, EN_PROCESO o FINALIZADO).'
                }

            # 🔹 OPCIONAL: Verificar si existen órdenes de producción asociadas (por seguridad)
            cur.execute("""
                SELECT COUNT(*) FROM orden_produccion_cabecera
                WHERE programa_produccion_id = %s AND activo = true
            """, (datos['id_programa'],))
            if cur.fetchone()[0] > 0:
                cur.close()
                con.close()
                return {
                    'success': False,
                    'message': 'El programa ya tiene órdenes de producción generadas. No se puede modificar.'
                }

            # 🔹 PASO 2: Cerrar conexión temporal para validación
            cur.close()
            con.close()

            # 🔹 PASO 3: Validar duplicados con el NUEVO periodo
            periodo_nuevo = datos['periodo_producir']
            if periodo_nuevo != periodo_actual:
                validacion = self.validar_programa_pendiente_existente(
                    datos['establecimiento_id'],
                    periodo_nuevo,
                    datos['id_programa']
                )
                if validacion['existe'] and validacion['tipo'] == 'periodo_duplicado':
                    return {
                        'success': False,
                        'message': f"Ya existe otro programa para el periodo {validacion['periodo_producir']}: '{validacion['nombre_produccion']}' (ID: {validacion['id_programa']}). No puede tener dos programas para el mismo periodo en estado Pendiente."
                    }

            # 🔹 PASO 4: Proceder con la actualización
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # Actualizar cabecera
            update_cabecera = """
                UPDATE programa_produccion SET
                    nombre_produccion = %s,
                    periodo_producir = %s,
                    fecha_programa = %s,
                    id_estado = %s,
                    total_producir = %s,
                    fecha_modificacion = NOW()
                WHERE id_programa = %s
            """
            valores_cabecera = (
                datos['nombre_produccion'],
                datos['periodo_producir'],
                to_iso_date_comparar(datos['fecha_programa']),
                datos['id_estado'],
                datos['total_producir'],
                datos['id_programa']
            )
            cur.execute(update_cabecera, valores_cabecera)

            # Eliminar detalle anterior
            delete_detalle = "DELETE FROM programa_produccion_detalle WHERE id_programa = %s"
            cur.execute(delete_detalle, (datos['id_programa'],))

            # Insertar nuevo detalle
            insert_detalle = """
                INSERT INTO programa_produccion_detalle (
                    id_programa,
                    codigo_item,
                    cantidad,
                    fecha_creacion,
                    fecha_modificacion
                ) VALUES (%s, %s, %s, NOW(), NOW());
            """
            for item in datos['detalle']:
                cur.execute(insert_detalle, (
                    datos['id_programa'],
                    item['codigo_item'],
                    item['cantidad']
                ))

            con.commit()
            return {
                'success': True,
                'message': 'Programa actualizado correctamente',
                'id_programa': datos['id_programa']
            }

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en actualizar_programa_produccion: {str(e)}")
            return {
                'success': False,
                'message': f'Error al actualizar el programa: {str(e)}'
            }
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    

    def validar_programa_pendiente_existente(self, establecimiento_id, periodo_producir=None, id_programa_excluir=0):
        """
        Valida si ya existe un programa PENDIENTE (id_estado = 5) 
        en el mismo establecimiento y periodo. 
        Si existe, bloquea; si no, permite crear uno nuevo.
        """
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # 🔹 Solo validar duplicado en el mismo periodo y pendiente
            query_periodo_pendiente = """
                SELECT 
                    id_programa, 
                    nombre_produccion, 
                    periodo_producir,
                    fecha_programa
                FROM programa_produccion
                WHERE establecimiento_id = %s 
                AND periodo_producir = %s
                AND id_estado = 5  -- Solo pendientes
                AND id_programa != %s
                LIMIT 1
            """
            
            cur.execute(query_periodo_pendiente, (establecimiento_id, periodo_producir, id_programa_excluir))
            resultado = cur.fetchone()

            cur.close()
            con.close()

            # 🔹 Si hay pendiente en el mismo periodo → bloquear
            if resultado:
                return {
                    'existe': True,
                    'tipo': 'periodo_duplicado',
                    'id_programa': resultado[0],
                    'nombre_produccion': resultado[1],
                    'periodo_producir': resultado[2],
                    'fecha_programa': resultado[3]
                }

            # 🔹 Si no hay pendiente en el mismo periodo → permitir
            return {'existe': False}

        except Exception as e:
            print(f"Error en validar_programa_pendiente_existente: {str(e)}")
            return {'existe': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

        

 #anular programa produccion para eso el que se va anula debe estar estado_id = 5
 # 
    def anular_programa(self, id_programa):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # 1. Verificar que el programa exista y esté en estado Pendiente
            query_estado = """
                SELECT id_estado
                FROM programa_produccion
                WHERE id_programa = %s
            """
            cur.execute(query_estado, (id_programa,))
            resultado_estado = cur.fetchone()

            if not resultado_estado:
                return {'success': False, 'message': 'Programa no encontrado'}

            id_estado_actual = resultado_estado[0]
            if id_estado_actual != 5:
                return {'success': False, 'message': 'Solo se pueden anular programas en estado "Pendiente"'}

            # 2. Verificar si algún detalle ya está vinculado a producción
            cur.execute("""
                SELECT COUNT(*) FROM programa_produccion_detalle
                WHERE id_programa = %s 
                AND estado_op IN ('VINCULADO', 'EN_PROCESO', 'FINALIZADO')
            """, (id_programa,))
            if cur.fetchone()[0] > 0:
                return {
                    'success': False,
                    'message': 'No se puede anular el programa porque ya está vinculado a producción (estado_op = VINCULADO, EN_PROCESO o FINALIZADO).'
                }

            # 3. Verificar si existen órdenes de producción asociadas (por seguridad)
            cur.execute("""
                SELECT COUNT(*) FROM orden_produccion_cabecera
                WHERE programa_produccion_id = %s AND activo = true
            """, (id_programa,))
            if cur.fetchone()[0] > 0:
                return {
                    'success': False,
                    'message': 'El programa ya tiene órdenes de producción generadas. No se puede anular.'
                }

            # 4. Proceder a anular
            update_estado = """
                UPDATE programa_produccion
                SET id_estado = 14
                WHERE id_programa = %s
            """
            cur.execute(update_estado, (id_programa,))
            con.commit()

            return {'success': True, 'message': 'Programa anulado correctamente'}

        except Exception as e:
            con.rollback()
            return {'success': False, 'message': f'Error al anular el programa: {str(e)}'}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

## obtener programa producto activos

    def listar_programa_produccion_activos(self):
        programas_dict = []
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            query = """
                SELECT 
                    p.id_programa,
                    p.nombre_produccion,
                    p.periodo_producir,
                    p.fecha_programa,
                    p.id_estado,
                    p.total_producir,
                    p.usuario_creador_id,
                    p.username_creador,
                    p.establecimiento_id,
                    p.fecha_creacion,
                    p.fecha_modificacion,
                    p.observaciones,
                    e.descripcion as estado
                FROM programa_produccion p 
                LEFT JOIN estados e ON p.id_estado = e.id
                WHERE p.id_estado in(5,18)  
                ORDER BY p.id_programa DESC
            """
            
            cur.execute(query)
            programas = cur.fetchall()
            
            # Convertir a diccionario
            for programa in programas:
                programas_dict.append({
                    'id_programa': programa[0],
                    'nombre_produccion': programa[1],
                    'periodo_producir': programa[2],
                    'fecha_programa': programa[3].strftime('%Y-%m-%d') if programa[3] else '',
                    'id_estado': programa[4],
                    'total_producir': programa[5],
                    'usuario_creador_id': programa[6],
                    'username_creador': programa[7],
                    'establecimiento_id': programa[8],
                    'fecha_creacion': programa[9].strftime('%Y-%m-%d %H:%M:%S') if programa[9] else '',
                    'fecha_modificacion': programa[10].strftime('%Y-%m-%d %H:%M:%S') if programa[10] else '',
                    'observaciones': programa[11] or '',
                    'estado': programa[12] or 'Sin estado',
                    'nombre_produccion_periodo': programa[1]+ ' - '+ str(programa[2]),

                })
            
            cur.close()
            con.close()
            
            return programas_dict
            
        except Exception as e:
            print(f"Error en listar_programa_produccion_activos: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def listar_programa_produccion_activos_reporte(self):
            programas_dict = []
            try:
                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()

                query = """
                    SELECT 
                        p.id_programa,
                        p.nombre_produccion,
                        p.periodo_producir,
                        p.fecha_programa,
                        p.id_estado,
                        p.total_producir,
                        p.usuario_creador_id,
                        p.username_creador,
                        p.establecimiento_id,
                        p.fecha_creacion,
                        p.fecha_modificacion,
                        p.observaciones,
                        e.descripcion as estado
                    FROM programa_produccion p 
                    LEFT JOIN estados e ON p.id_estado = e.id
                    WHERE p.id_estado in(5,17,18)  
                    ORDER BY p.id_programa DESC
                """
                
                cur.execute(query)
                programas = cur.fetchall()
                
                # Convertir a diccionario
                for programa in programas:
                    programas_dict.append({
                        'id_programa': programa[0],
                        'nombre_produccion': programa[1],
                        'periodo_producir': programa[2],
                        'fecha_programa': programa[3].strftime('%Y-%m-%d') if programa[3] else '',
                        'id_estado': programa[4],
                        'total_producir': programa[5],
                        'usuario_creador_id': programa[6],
                        'username_creador': programa[7],
                        'establecimiento_id': programa[8],
                        'fecha_creacion': programa[9].strftime('%Y-%m-%d %H:%M:%S') if programa[9] else '',
                        'fecha_modificacion': programa[10].strftime('%Y-%m-%d %H:%M:%S') if programa[10] else '',
                        'observaciones': programa[11] or '',
                        'estado': programa[12] or 'Sin estado',
                        'nombre_produccion_periodo': programa[1]+ ' - '+ str(programa[2]),

                    })
                
                cur.close()
                con.close()
                
                return programas_dict
                
            except Exception as e:
                print(f"Error en listar_programa_produccion_activos: {str(e)}")
                return []
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()

#obtener produtos por programa
    def obtener_productos_por_programa(self, programa_id):
        sql = """
            SELECT distinct d.codigo_item, concat('( ',d.codigo_item,' ) ',i.descripcion) as descripcion_p, cantidad
            FROM programa_produccion_detalle d
             JOIN items i ON d.codigo_item = i.codigo_item and d.estado_op = 'PENDIENTE'
            WHERE d.id_programa = %s
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc_productos = []
        try:
            cur.execute(sql, (programa_id,))
            productos = cur.fetchall()
            if productos:
                for p in productos:
                    dicc_productos.append({
                        'codigo_item': p[0],
                        'descripcion_p': p[1],
                        'cantidad': p[2]
                    })
            return dicc_productos
        except Exception as e:
            print(f"Error en obtener_productos_por_programa: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()


##nuevo metodo para reportes 

    def obtener_reporte_programa_produccion(self, programa_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:


            sql = '''
            SELECT 
                p.id_programa,
                p.nombre_produccion,
                p.periodo_producir,
                p.fecha_programa,
                p.total_producir,
                p.username_creador,
                p.observaciones,
                e.descripcion AS estadoCabecera,
                CONCAT('( ', ppd.codigo_item, ' ) ', i.descripcion) AS producto,
                ppd.estado_op as estado_item_pro,
                COALESCE(op.cantidad_planificada, 0) AS cantidad_planificada,
                COALESCE(cc.cantidad_total, 0) AS cantidad_producida,
                COALESCE(cc.cantidad_aprobada, 0) AS cantidad_aprobada,
                COALESCE(cc.cantidad_rechazada, 0) AS cantidad_rechazada,
                COALESCE(det.costo_total, 0) AS costo_total,
                COALESCE(det.costo_unitario, 0) AS costo_unitario
                FROM programa_produccion p
                JOIN programa_produccion_detalle ppd 
                    ON ppd.id_programa = p.id_programa
                JOIN items i 
                    ON i.codigo_item = ppd.codigo_item
                LEFT JOIN orden_produccion_cabecera op 
                    ON op.programa_produccion_id = p.id_programa
                AND op.producto_id = ppd.codigo_item
                AND op.activo = TRUE
                LEFT JOIN prod_cc_cabecera cc 
                    ON cc.orden_produccion_id = op.id
                AND cc.activo = TRUE
                LEFT JOIN prod_costos_op c 
                    ON c.orden_produccion_id = op.id
                AND c.activo = TRUE
                LEFT JOIN prod_costos_op_detalle det 
                    ON det.prod_costos_op_id = c.id
                AND det.activo = TRUE
                LEFT JOIN estados e 
                    ON p.id_estado = e.id
                where  p.id_programa = %s
                ORDER BY ppd.codigo_item
                '''
            cur.execute(sql, (programa_id,))
            rows = cur.fetchall()

            if not rows:
                return None
            
            cabecera = {
            'id_programa': rows[0][0],
            'nombre_produccion': rows[0][1],
            'periodo_producir': rows[0][2],
            'fecha_programa': rows[0][3].strftime('%Y-%m-%d') if rows[0][3] else '',
            'total_producir': float(rows[0][4] or 0),
            'username_creador': rows[0][5] or '',
            'observaciones': rows[0][6] or '',
            'estado': rows[0][7] or ''
           }
            detalle = []
            for row in rows:
                detalle.append({
                        'producto': row[8],
                        'estado_item_pro': row[9],
                        'cantidad_planificada': float(row[10] or 0),
                        'cantidad_producida': float(row[11] or 0),
                        'cantidad_aprobada': float(row[12] or 0),
                        'cantidad_rechazada': float(row[13] or 0),
                        'costo_total': float(row[14] or 0),
                        'costo_unitario': float(row[15] or 0)
                })
            return {
                'cabecera': cabecera,
                'detalle': detalle
            }
        except Exception as e:
            print(f"Error en reporte:  {str(e)}")
            return None
        
        finally:
            cur.close()
            con.close()

          


    
            


