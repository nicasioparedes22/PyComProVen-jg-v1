from app.conexion.Conexion import Conexion
import psycopg2

class MotivoAjusteDao:
    def get_all_motivos_ajuste(self):
        """
        Obtiene todos los motivos de ajuste.
        """
        query = """
            SELECT id_motivo, descripcion
            FROM motivo_ajuste
            ORDER BY descripcion;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query)
            rows = cur.fetchall()

            motivos = []
            for row in rows:
                motivos.append({
                    'id_motivo': row[0],
                    'descripcion': row[1]
                })

            return motivos

        except Exception as e:
            print(f"Error en get_all_motivos_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_motivo_by_id(self, id_motivo):
        """
        Obtiene un motivo de ajuste específico por su ID.
        """
        query = """
            SELECT id_motivo, descripcion
            FROM motivo_ajuste
            WHERE id_motivo = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query, (id_motivo,))
            row = cur.fetchone()

            if row:
                motivo = {
                    'id_motivo': row[0],
                    'descripcion': row[1]
                }
                return motivo
            else:
                return None

        except Exception as e:
            print(f"Error en get_motivo_by_id: {e}")
            import traceback
            traceback.print_exc()
            return None

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def insertar_motivo_ajuste(self, descripcion):
        """
        Inserta un nuevo motivo de ajuste.
        """
        query = """
            INSERT INTO motivo_ajuste (descripcion)
            VALUES (%s)
            RETURNING id_motivo;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            cur.execute(query, (descripcion,))
            id_motivo = cur.fetchone()[0]
            
            con.commit()
            return {'success': True, 'id_motivo': id_motivo}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en insertar_motivo_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizar_motivo_ajuste(self, id_motivo, descripcion):
        """
        Actualiza un motivo de ajuste existente.
        """
        query = """
            UPDATE motivo_ajuste
            SET descripcion = %s
            WHERE id_motivo = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            cur.execute(query, (descripcion, id_motivo))
            filas_afectadas = cur.rowcount
            
            con.commit()
            return {'success': True if filas_afectadas > 0 else False}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en actualizar_motivo_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def eliminar_motivo_ajuste(self, id_motivo):
        """
        Elimina un motivo de ajuste existente.
        """
        # Primero verificar si el motivo está en uso
        query_verificar = """
            SELECT COUNT(*) FROM ajuste_stock
            WHERE motivo_id = %s;
        """
        
        query_eliminar = """
            DELETE FROM motivo_ajuste
            WHERE id_motivo = %s;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            con.autocommit = False
            cur = con.cursor()

            # Verificar si está en uso
            cur.execute(query_verificar, (id_motivo,))
            cantidad = cur.fetchone()[0]
            
            if cantidad > 0:
                return {'success': False, 'error': 'No se puede eliminar el motivo porque está siendo utilizado en ajustes'}
            
            # Eliminar el motivo
            cur.execute(query_eliminar, (id_motivo,))
            filas_afectadas = cur.rowcount
            
            con.commit()
            return {'success': True if filas_afectadas > 0 else False}

        except Exception as e:
            if con:
                con.rollback()
            print(f"Error en eliminar_motivo_ajuste: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_motivos_for_select(self):
        """
        Obtiene los motivos de ajuste en formato para select/combo.
        """
        query = """
            SELECT id_motivo, descripcion
            FROM motivo_ajuste
            ORDER BY descripcion;
        """

        conexion = Conexion()
        con = None
        cur = None

        try:
            con = conexion.getConexion()
            cur = con.cursor()

            cur.execute(query)
            rows = cur.fetchall()

            # Formato para select: [{'value': id, 'label': descripcion}]
            motivos_select = []
            for row in rows:
                motivos_select.append({
                    'value': row[0],
                    'label': row[1]
                })

            return motivos_select

        except Exception as e:
            print(f"Error en get_motivos_for_select: {e}")
            import traceback
            traceback.print_exc()
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()