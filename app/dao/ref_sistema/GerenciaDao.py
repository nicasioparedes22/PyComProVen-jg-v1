from app.conexion.Conexion import Conexion

class GerenciaDao:
    def getGerencias(self):
        sql = """
            SELECT id_gerencia, gerencia FROM public.gerencias ORDER BY id_gerencia;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las gerencias: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def insertGerencia(self, gerencia):
        sql_check = "SELECT id_gerencia FROM public.gerencias WHERE LOWER(gerencia) = LOWER(%s);"
        sql_insert = """
            INSERT INTO public.gerencias (gerencia)
            VALUES (%s) RETURNING id_gerencia;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (gerencia,))
            if cur.fetchone():
                return None
            cur.execute(sql_insert, (gerencia,))
            id_gerencia = cur.fetchone()[0]
            con.commit()
            return id_gerencia
        except Exception as e:
            con.rollback()
            print(f"Error al insertar la gerencia: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def updateGerencia(self, id_gerencia, gerencia):
        sql_check = """
            SELECT COUNT(*) FROM public.gerencias
            WHERE LOWER(gerencia) = LOWER(%s) AND id_gerencia <> %s;
        """
        sql_update = """
            UPDATE public.gerencias
            SET gerencia = %s
            WHERE id_gerencia = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (gerencia, id_gerencia))
            if cur.fetchone()[0] > 0:
                print(f"Ya existe una gerencia con el nombre '{gerencia}'.")
                return False
            cur.execute(sql_update, (gerencia, id_gerencia))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar la gerencia: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def deleteGerencia(self, id_gerencia):
        sql = "DELETE FROM public.gerencias WHERE id_gerencia = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_gerencia,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar la gerencia: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()