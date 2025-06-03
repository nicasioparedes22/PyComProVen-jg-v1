from app.conexion.Conexion import Conexion

class DepartamentoDao:
    def getDepartamentos(self):
        sql = """
            SELECT id_departamento, nombre, gerencia_id FROM public.departamentos ORDER BY id_departamento;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los departamentos: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getDepartamentosPorGerencia(self, id_gerencia):
        sql = """
            SELECT id_departamento, nombre FROM public.departamentos 
            WHERE gerencia_id = %s ORDER BY nombre;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_gerencia,))
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los departamentos por gerencia: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def insertDepartamento(self, nombre, gerencia_id):
        sql_check = """
            SELECT id_departamento FROM public.departamentos 
            WHERE LOWER(nombre) = LOWER(%s) AND gerencia_id = %s;
        """
        sql_insert = """
            INSERT INTO public.departamentos (nombre, gerencia_id)
            VALUES (%s, %s) RETURNING id_departamento;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, gerencia_id))
            if cur.fetchone():
                return None
            cur.execute(sql_insert, (nombre, gerencia_id))
            id_departamento = cur.fetchone()[0]
            con.commit()
            return id_departamento
        except Exception as e:
            con.rollback()
            print(f"Error al insertar el departamento: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def updateDepartamento(self, id_departamento, nombre, gerencia_id):
        sql_check = """
            SELECT COUNT(*) FROM public.departamentos
            WHERE LOWER(nombre) = LOWER(%s) AND gerencia_id = %s AND id_departamento <> %s;
        """
        sql_update = """
            UPDATE public.departamentos
            SET nombre = %s, gerencia_id = %s
            WHERE id_departamento = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, gerencia_id, id_departamento))
            if cur.fetchone()[0] > 0:
                print(f"Ya existe un departamento con el nombre '{nombre}' en esa gerencia.")
                return False
            cur.execute(sql_update, (nombre, gerencia_id, id_departamento))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar el departamento: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def deleteDepartamento(self, id_departamento):
        sql = "DELETE FROM public.departamentos WHERE id_departamento = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_departamento,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar el departamento: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    