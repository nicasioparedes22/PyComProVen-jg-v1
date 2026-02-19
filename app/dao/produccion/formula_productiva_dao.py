from app.conexion.Conexion import Conexion
from datetime import datetime

class FormulaProductivaDao:
    def registrar_formula_productiva(self, datos):
        """
        Inserta una nueva fórmula productiva (cabecera + detalle)
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # necesito hacer valdiacion que no se puede insertar cobinacion de misma formula productiva la misma verion con la condicion 
            # que el estado sea difernete a anulado osea si no esta anulado validar 
            query_validacion = """
            SELECT COUNT(*) 
            FROM cab_formula 
            WHERE id_version = %s
            AND id_producto_final = %s
            AND id_estado != (SELECT id FROM estados WHERE descripcion = 'Anulado' LIMIT 1)
            """

            cur.execute(query_validacion, (
                datos['id_version'],
                datos['id_producto_final']
            ))

            existe_formula = cur.fetchone()[0]

            if existe_formula > 0:
                return {
                    'success': False,
                    'message': f'Ya existe una fórmula para el producto seleccionado con la versión {datos["id_version"]} que no está anulada. No se puede duplicar.'
                }
            
            # 🔹 Insertar cabecera
            query_cab = """
                INSERT INTO cab_formula (
                    nombre_formula,
                    id_producto_final,
                    id_version,
                    establecimiento_id,
                    fecha_formula,
                    id_estado,
                    formula_utilizada,
                    usuario_creador_id,
                    username_creador,
                    fecha_creacion
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                RETURNING id_formula;
            """

            valores_cab = (
                datos['nombre_formula'],
                datos['id_producto_final'],
                datos['id_version'],
                datos['establecimiento_id'],
                datos['fecha_formula'],
                datos['id_estado'],
                datos.get('formula_utilizada', 0),
                datos['usuario_creador_id'],
                datos['username_creador']
            )

            cur.execute(query_cab, valores_cab)
            id_formula = cur.fetchone()[0]

            # 🔹 Insertar detalle
            query_det = """
                INSERT INTO detalle_formula (
                    id_formula,
                    codigo_item,
                    id_unidad_medida,
                    id_unidad_conversion,
                    cantidad_necesaria,
                    fecha_creacion
                )
                VALUES (%s,%s,%s,%s,%s,NOW());
            """

            for item in datos['detalle']:
                cur.execute(query_det, (
                    id_formula,
                    item['codigo_item'],
                    item['id_unidad_medida_pt'],
                    item.get('id_unidad_conversion'),
                    item['cantidad_necesaria']
                ))

            con.commit()

            return {
                'success': True,
                'message': 'Fórmula registrada correctamente',
                'id_formula': id_formula
            }

        except Exception as e:
            con.rollback()
            print(f"Error en registrar_formula_productiva: {str(e)}")
            return {'success': False, 'message': f'Error al registrar: {str(e)}'}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()



    def actualizar_formula_productiva(self, datos):
        """
        Actualiza una fórmula productiva existente
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # 🔹 VALIDACIÓN 1: Verificar que la fórmula no esté anulada
            query_validar_estado = """
                SELECT id_estado, nombre_formula 
                FROM cab_formula 
                WHERE id_formula = %s
            """
            
            cur.execute(query_validar_estado, (datos['id_formula'],))
            resultado = cur.fetchone()
            
            if not resultado:
                return {
                    'success': False, 
                    'message': 'La fórmula no existe.'
                }
            
            estado_actual = resultado[0]
            nombre_formula = resultado[1]
            
            # Obtener ID del estado Anulado
            query_estado_anulado = """
                SELECT id FROM estados WHERE descripcion = 'Anulado' LIMIT 1
            """
            cur.execute(query_estado_anulado)
            estado_anulado = cur.fetchone()
            
            if estado_anulado and estado_actual == estado_anulado[0]:
                return {
                    'success': False, 
                    'message': f'No se puede actualizar la fórmula "{nombre_formula}" porque está anulada.'
                }
            
            # 🔹 VALIDACIÓN 2: Verificar que no exista otra fórmula activa
            #    con el mismo producto + versión (excluyendo la fórmula actual)
            if 'id_version' in datos:
                query_validacion_duplicado = """
                    SELECT COUNT(*) 
                    FROM cab_formula 
                    WHERE id_version = %s
                    AND id_producto_final = %s
                    AND id_formula != %s
                    AND id_estado != %s
                """
                
                cur.execute(query_validacion_duplicado, (
                    datos['id_version'],
                    datos['id_producto_final'],  # ← fix: agrega producto
                    datos['id_formula'],
                    estado_anulado[0] if estado_anulado else None
                ))
                
                existe_duplicado = cur.fetchone()[0]
                
                if existe_duplicado > 0:
                    return {
                        'success': False,
                        'message': f'Ya existe otra fórmula activa para el mismo producto con la versión {datos["id_version"]}. No se puede duplicar.'
                    }
            
            # 🔹 Actualizar cabecera
            query_update = """
                UPDATE cab_formula
                SET nombre_formula = %s,
                    id_producto_final = %s,
                    id_version = %s,
                    establecimiento_id = %s,
                    fecha_formula = %s,
                    id_estado = %s,
                    fecha_modificacion = NOW()
                WHERE id_formula = %s;
            """
            cur.execute(query_update, (
                datos['nombre_formula'],
                datos['id_producto_final'],
                datos['id_version'],
                datos['establecimiento_id'],
                datos['fecha_formula'],
                datos['id_estado'],
                datos['id_formula']
            ))

            # 🔹 Eliminar detalle anterior e insertar nuevo
            cur.execute("DELETE FROM detalle_formula WHERE id_formula = %s;", (datos['id_formula'],))

            query_det = """
                INSERT INTO detalle_formula (
                    id_formula,
                    codigo_item,
                    id_unidad_medida,
                    id_unidad_conversion,
                    cantidad_necesaria,
                    fecha_creacion
                )
                VALUES (%s,%s,%s,%s,%s,NOW());
            """

            for item in datos['detalle']:
                cur.execute(query_det, (
                    datos['id_formula'],
                    item['codigo_item'],
                    item['id_unidad_medida_pt'],
                    item.get('id_unidad_conversion'),
                    item['cantidad_necesaria']
                ))

            con.commit()
            return {'success': True, 'message': 'Fórmula actualizada correctamente'}

        except Exception as e:
            con.rollback()
            print(f"Error en actualizar_formula_productiva: {str(e)}")
            return {'success': False, 'message': f'Error al actualizar: {str(e)}'}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

 
    def listar_formulas(self, establecimiento_id=None, nombre=None, producto=None, version=None, estado=None):
        """
        Lista fórmulas filtradas por parámetros
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            base_query = """
                SELECT f.id_formula, f.nombre_formula, concat('( ',i.codigo_item,' ) ' ,i.descripcion) AS producto_final,
                       v.descripcion AS version, e.nombre_establecimiento, f.fecha_formula,
                       s.descripcion AS estado,f.id_estado
                FROM cab_formula f
                JOIN items i ON f.id_producto_final = i.codigo_item
                JOIN versiones_formula v ON f.id_version = v.id_version
                JOIN establecimiento e ON f.establecimiento_id = e.id_establecimiento
                JOIN estados s ON f.id_estado = s.id
                WHERE 1=1
            """

            filtros = []
            params = []

            if establecimiento_id:
                filtros.append("AND f.establecimiento_id = %s")
                params.append(establecimiento_id)
            if nombre:
                filtros.append("AND f.nombre_formula ILIKE %s")
                params.append(f"%{nombre}%")
            if producto:
                filtros.append("AND f.id_producto_final = %s")
                params.append(producto)
            if version:
                filtros.append("AND f.id_version = %s")
                params.append(version)
            if estado:
                filtros.append("AND f.id_estado = %s")
                params.append(estado)

            query_final = base_query + " ".join(filtros) + " ORDER BY f.id_formula DESC;"
            cur.execute(query_final, tuple(params))
            data = cur.fetchall()

            formulas = []
            for row in data:
                formulas.append({
                    'id_formula': row[0],
                    'nombre_formula': row[1],
                    'producto_final': row[2],
                    'version': row[3],
                    'establecimiento': row[4],
                    'fecha_formula': row[5].strftime('%Y-%m-%d') if row[5] else '',
                    'estado': row[6],
                    'id_estado': row[7]
                })

            return {'success': True, 'formulas': formulas}

        except Exception as e:
            print(f"Error en listar_formulas: {str(e)}")
            return {'success': False, 'message': str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def obtener_formula_completa(self, id_formula):
        """
        Devuelve cabecera + detalle de una fórmula
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # Cabecera
            cur.execute("""
                SELECT f.id_formula, f.nombre_formula, f.id_producto_final,
                       i.descripcion AS producto_final, f.id_version, v.descripcion AS version,
                       f.establecimiento_id, e.nombre_establecimiento, f.fecha_formula,
                       f.id_estado, s.descripcion AS estado, f.formula_utilizada,
                       f.username_creador, f.fecha_creacion, f.fecha_modificacion
                FROM cab_formula f
                JOIN items i ON f.id_producto_final = i.codigo_item
                JOIN versiones_formula v ON f.id_version = v.id_version
                JOIN establecimiento e ON f.establecimiento_id = e.id_establecimiento
                JOIN estados s ON f.id_estado = s.id
                WHERE f.id_formula = %s;
            """, (id_formula,))
            cab = cur.fetchone()

            # Detalle
            cur.execute("""
                SELECT d.id_detalle, 
                        d.codigo_item, 
                        i.descripcion AS insumo,
                       ti.descripcion AS tipo_insumo, 
                        um1.descripcion AS unidad_medida
                      , d.id_unidad_conversion,
                       um2.descripcion AS unidad_conversion,
                       d.cantidad_necesaria,
                        d.id_unidad_medida
                    FROM detalle_formula d
                    JOIN items i ON d.codigo_item = i.codigo_item
                    JOIN tipo_insumo ti ON i.id_tipo_insumo = ti.id
                    JOIN unidad_medida um1 ON d.id_unidad_medida = um1.id
                    join unidad_medida umpt on umpt.id = d.id_unidad_conversion 
                    LEFT JOIN unidad_medida um2 ON d.id_unidad_conversion = um2.id
                WHERE d.id_formula = %s
                ORDER BY d.id_detalle;
            """, (id_formula,))
            detalle = cur.fetchall()

            if not cab:
                return {'success': False, 'message': 'Fórmula no encontrada'}

            cabecera = {
                'id_formula': cab[0],
                'nombre_formula': cab[1],
                'id_producto_final': cab[2],
                'producto_final': cab[3],
                'id_version': cab[4],
                'version': cab[5],
                'establecimiento_id': cab[6],
                'establecimiento': cab[7],
                'fecha_formula': cab[8].strftime('%Y-%m-%d') if cab[8] else '',
                'id_estado': cab[9],
                'estado': cab[10],
                'formula_utilizada': cab[11],
                'username_creador': cab[12],
                'fecha_creacion': cab[13].strftime('%Y-%m-%d %H:%M:%S') if cab[13] else '',
                'fecha_modificacion': cab[14].strftime('%Y-%m-%d %H:%M:%S') if cab[14] else ''
            }


            detalles = []
            for row in detalle:
                detalles.append({
                    'id_detalle': row[0],
                    'codigo_item': row[1],
                    'nombre_item': row[2],
                    'tipo': row[3],
                    'unidad_medida_pt': row[4],
                    'id_unidad_conversion': row[5],
                    'unidad_conversion': row[6],
                    'cantidad': float(row[7]),
                    'id_unidad_medida_pt': row[8]
                })

            return {
                'success': True,
                'programa': cabecera,
                'detalle': detalles
            }

        except Exception as e:
            print(f"Error en obtener_formula_completa: {str(e)}")
            return {'success': False, 'message': str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # ----------------------------------------------------------------------
    # ANULAR FÓRMULA PRODUCTIVA
    # ----------------------------------------------------------------------
    def anular_formula(self, id_formula):
        """
        Cambia el estado de la fórmula a ANULADO
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("""
                UPDATE cab_formula
                SET id_estado = 14, fecha_modificacion = NOW()
                WHERE id_formula = %s;
            """, (id_formula,))

            con.commit()
            return {'success': True, 'message': 'Fórmula anulada correctamente'}

        except Exception as e:
            con.rollback()
            print(f"Error en anular_formula: {str(e)}")
            return {'success': False, 'message': str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

## obtener tipo insumo materia prima

    def getTipoInsumosPorIdProducto(self, id_producto):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc_items = []
        try:
            sql = '''
            select distinct ti.id as tipo_insumo_id, ti.descripcion as tipo_insumo,um.descripcion as unidad_medi,
                 i.id_unidad_medida from items i
                join tipo_insumo ti on ti.id = i.id_tipo_insumo 
                join unidad_medida um on um.id = i.id_unidad_medida 
                where i.codigo_item = %s
	         '''
            cur.execute(sql, (id_producto,))
            row = cur.fetchall()
            if row:
                for item in row:
                    dicc_items.append({
                        'tipo_insumo_id': item[0],
                        'tipo_insumo': item[1],
                        'unidad_medi': item[2],
                        'id_unidad_medida': item[3]
                    })

            return {'success': True, 'tipo_insumos': dicc_items}
        except Exception as e:
            print(f"Error al obtener los items: {e}")
            return {'success': False, 'message': str(e)}
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

