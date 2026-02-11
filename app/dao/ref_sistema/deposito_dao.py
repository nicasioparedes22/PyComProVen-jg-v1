from app.conexion.Conexion import Conexion
import psycopg2

class DepositoDao:
    def get_all_depositos(self):
        """
        Obtiene todos los depósitos.
        """
        query = """
            SELECT 
                d.id, 
                d.descripcion, 
                d.sucursal_id,
                s.nombre_sucursal
            FROM 
                depositos d
            LEFT JOIN 
                sucursales s ON d.sucursal_id = s.id_sucursal
            ORDER BY 
                s.nombre_sucursal, d.descripcion;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query)
            rows = cur.fetchall()

            depositos = []
            for row in rows:
                depositos.append({
                    'id_deposito': row[0],
                    'descripcion': row[1],
                    'sucursal_id': row[2],
                    'nombre_sucursal': row[3]
                })

            return depositos

        except Exception as e:
            print(f"Error en get_all_depositos: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_depositos_by_sucursal(self, sucursal_id):
        """
        Obtiene los depósitos de una sucursal específica.
        """
        query = """
            SELECT 
                d.id, 
                d.descripcion, 
                d.limite_fisico_insumo, 
                d.sucursal_id,
                s.nombre_sucursal
            FROM 
                depositos d
            LEFT JOIN 
                sucursales s ON d.sucursal_id = s.id_sucursal
            WHERE 
                d.sucursal_id = %s
            ORDER BY 
                d.descripcion;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query, (sucursal_id,))
            rows = cur.fetchall()

            depositos = []
            for row in rows:
                depositos.append({
                    'id_deposito': row[0],
                    'descripcion': row[1],
                    'limite_fisico_insumo': float(row[2]) if row[2] else 0,
                    'sucursal_id': row[3],
                    'nombre_sucursal': row[4]
                })

            return depositos

        except Exception as e:
            print(f"Error en get_depositos_by_sucursal: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_deposito_by_id(self, id_deposito):
        """
        Obtiene un depósito específico por su ID.
        """
        query = """
            SELECT 
                d.id, 
                d.descripcion, 
                d.limite_fisico_insumo, 
                d.sucursal_id,
                s.nombre_sucursal
            FROM 
                depositos d
            LEFT JOIN 
                sucursales s ON d.sucursal_id = s.id_sucursal
            WHERE 
                d.id = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query, (id_deposito,))
            row = cur.fetchone()

            if row:
                deposito = {
                    'id_deposito': row[0],
                    'descripcion': row[1],
                    'limite_fisico_insumo': float(row[2]) if row[2] else 0,
                    'sucursal_id': row[3],
                    'nombre_sucursal': row[4]
                }
                return deposito
            else:
                return None

        except Exception as e:
            print(f"Error en get_deposito_by_id: {e}")
            import traceback
            traceback.print_exc()
            return None

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def insertar_deposito(self, descripcion, limite_fisico_insumo, sucursal_id):
        """
        Inserta un nuevo depósito.
        """
        query = """
            INSERT INTO depositos (descripcion, limite_fisico_insumo, sucursal_id)
            VALUES (%s, %s, %s)
            RETURNING id;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            cur.execute(query, (descripcion, limite_fisico_insumo, sucursal_id))
            id_deposito = cur.fetchone()[0]
            
            con.commit()
            return {'success': True, 'id_deposito': id_deposito}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en insertar_deposito: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizar_deposito(self, id_deposito, descripcion, limite_fisico_insumo, sucursal_id):
        """
        Actualiza un depósito existente.
        """
        query = """
            UPDATE depositos
            SET descripcion = %s,
                limite_fisico_insumo = %s,
                sucursal_id = %s
            WHERE id = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            cur.execute(query, (descripcion, limite_fisico_insumo, sucursal_id, id_deposito))
            filas_afectadas = cur.rowcount
            
            con.commit()
            return {'success': True if filas_afectadas > 0 else False}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en actualizar_deposito: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def eliminar_deposito(self, id_deposito):
        """
        Elimina un depósito existente.
        """
        # Primero verificar si el depósito está en uso en stock
        query_verificar_stock = """
            SELECT COUNT(*) FROM stock_lote_deposito
            WHERE deposito_id = %s;
        """

        # Verificar si está en uso en notas de remisión
        query_verificar_remision = """
            SELECT COUNT(*) FROM compra_nota_remision
            WHERE id_deposito_origen = %s OR id_deposito_destino = %s;
        """
        
        query_eliminar = """
            DELETE FROM depositos
            WHERE id = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            # Verificar si está en uso en stock
            cur.execute(query_verificar_stock, (id_deposito,))
            cantidad_stock = cur.fetchone()[0]
            
            if cantidad_stock > 0:
                return {'success': False, 'error': 'No se puede eliminar el depósito porque tiene stock asociado'}
            
            # Verificar si está en uso en notas de remisión
            cur.execute(query_verificar_remision, (id_deposito, id_deposito))
            cantidad_remisiones = cur.fetchone()[0]
            
            if cantidad_remisiones > 0:
                return {'success': False, 'error': 'No se puede eliminar el depósito porque está asociado a notas de remisión'}
            
            # Eliminar el depósito
            cur.execute(query_eliminar, (id_deposito,))
            filas_afectadas = cur.rowcount
            
            con.commit()
            return {'success': True if filas_afectadas > 0 else False}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en eliminar_deposito: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_depositos_for_select(self):
        """
        Obtiene los depósitos en formato para select/combo.
        """
        query = """
            SELECT 
                d.id, 
                d.descripcion, 
                s.nombre_sucursal
            FROM 
                depositos d
            LEFT JOIN 
                sucursales s ON d.sucursal_id = s.id_sucursal
            ORDER BY 
                s.nombre_sucursal, d.descripcion;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query)
            rows = cur.fetchall()

            # Formato para select: [{'value': id, 'label': "Sucursal - Depósito"}]
            depositos_select = []
            for row in rows:
                label = f"{row[2]} - {row[1]}" if row[2] else row[1]
                depositos_select.append({
                    'value': row[0],
                    'label': label
                })

            return depositos_select

        except Exception as e:
            print(f"Error en get_depositos_for_select: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()




# ==================== MÉTODOS NUEVOS ====================
    
    @classmethod
    def existeDescripcion(cls, descripcion, id_excluir=None):
        """Verificar si ya existe una descripción (para evitar duplicados)"""
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            
            if id_excluir:
                cur.execute("""
                    SELECT COUNT(*) FROM depositos 
                    WHERE UPPER(descripcion) = UPPER(%s) AND id != %s;
                """, (descripcion, id_excluir))
            else:
                cur.execute("""
                    SELECT COUNT(*) FROM depositos 
                    WHERE UPPER(descripcion) = UPPER(%s);
                """, (descripcion,))
            
            resultado = cur.fetchone()
            return resultado[0] > 0
        except Exception as e:
            print(f"Error al verificar descripción: {e}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_deposito, nuevo_estado):
        """Cambiar estado (activar/inactivar) del depósito"""
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()
            
            cur.execute("""
                UPDATE depositos 
                SET activo = %s 
                WHERE id = %s;
            """, (nuevo_estado, id_deposito))
            
            filas_afectadas = cur.rowcount
            con.commit()
            return filas_afectadas > 0
        except Exception as e:
            if con:
                con.rollback()
            print(f"Error al cambiar estado del depósito: {e}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()