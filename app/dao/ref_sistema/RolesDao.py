from app.conexion.Conexion import Conexion

class RolesDao:
    def getRoles(self):
        sql = "SELECT id_rol, nombre, descripcion FROM roles ORDER BY id_rol;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener roles: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def insertRol(self, nombre, descripcion):
        sql_check = "SELECT id_rol FROM roles WHERE LOWER(nombre) = LOWER(%s);"
        sql_insert = "INSERT INTO roles (nombre, descripcion) VALUES (%s, %s) RETURNING id_rol;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre,))
            if cur.fetchone():
                return None  # Ya existe
            cur.execute(sql_insert, (nombre, descripcion))
            id_rol = cur.fetchone()[0]
            con.commit()
            return id_rol
        except Exception as e:
            con.rollback()
            print(f"Error al insertar rol: {e}")
            return None
        finally:
            if cur: cur.close()
            if con: con.close()

    def updateRol(self, id_rol, nombre, descripcion):
        sql_check = "SELECT COUNT(*) FROM roles WHERE LOWER(nombre) = LOWER(%s) AND id_rol <> %s;"
        sql_update = "UPDATE roles SET nombre = %s, descripcion = %s WHERE id_rol = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, id_rol))
            if cur.fetchone()[0] > 0:
                print(f"Ya existe otro rol con el nombre '{nombre}'")
                return False
            cur.execute(sql_update, (nombre, descripcion, id_rol))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar rol: {e}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()

    def deleteRol(self, id_rol):
        sql_delete = "DELETE FROM roles WHERE id_rol = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_delete, (id_rol,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar rol: {e}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()
