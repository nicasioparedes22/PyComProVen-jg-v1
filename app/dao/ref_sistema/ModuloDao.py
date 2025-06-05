from app.conexion.Conexion import Conexion

class ModulosDao:
    def getModulos(self):
        query = """
            SELECT id_modulo, nombre, descripcion FROM public.modulos ORDER BY id_modulo;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los módulos: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def insertModulo(self, nombre, descripcion):
        check_query = """
            SELECT id_modulo FROM public.modulos WHERE LOWER(nombre) = LOWER(%s);
        """
        insert_query = """
            INSERT INTO public.modulos (nombre, descripcion)
            VALUES (%s, %s)
            RETURNING id_modulo;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(check_query, (nombre,))
            if cur.fetchone():
                return None  # Ya existe

            cur.execute(insert_query, (nombre, descripcion))
            id_modulo = cur.fetchone()[0]
            con.commit()
            return id_modulo
        except Exception as e:
            con.rollback()
            print(f"Error al insertar módulo: {e}")
            return None
        finally:
            if cur: cur.close()
            if con: con.close()

    def updateModulo(self, id_modulo, nombre, descripcion):
        check_query = """
            SELECT COUNT(*) FROM public.modulos
            WHERE LOWER(nombre) = LOWER(%s) AND id_modulo <> %s;
        """
        update_query = """
            UPDATE public.modulos
            SET nombre = %s, descripcion = %s
            WHERE id_modulo = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(check_query, (nombre, id_modulo))
            if cur.fetchone()[0] > 0:
                print(f"Ya existe otro módulo con el nombre '{nombre}'.")
                return False

            cur.execute(update_query, (nombre, descripcion, id_modulo))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar módulo: {e}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()

    def deleteModulo(self, id_modulo):
        delete_query = """
            DELETE FROM public.modulos WHERE id_modulo = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(delete_query, (id_modulo,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar módulo: {e}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()
