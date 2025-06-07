from app.conexion.Conexion import Conexion

class UsuarioRolDao:

    def get_roles_by_usuario(self, id_usuario):
        """Devuelve una lista de ID de roles asignados a un usuario"""
        query = "SELECT a.id_rol,r.nombre FROM usuario_roles a join roles r on r.id_rol = a.id_rol  WHERE id_usuario = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (id_usuario,))
            rows = cur.fetchall()
            return [{'id_rol': row[0], 'nombre': row[1]} for row in rows]
        except Exception as e:
            print(f"Error al obtener roles del usuario: {e}")
            return []
        finally:
            cur.close()
            con.close()

    def delete_roles_usuario(self, id_usuario):
        """Elimina todos los roles asignados a un usuario"""
        query = "DELETE FROM usuario_roles WHERE id_usuario = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (id_usuario,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar roles del usuario: {e}")
            return False
        finally:
            cur.close()
            con.close()

    def insert_roles_usuario(self, id_usuario, lista_roles):
        """Asigna múltiples roles al usuario"""
        query = "INSERT INTO usuario_roles (id_usuario, id_rol) VALUES (%s, %s);"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            values = [(id_usuario, id_rol) for id_rol in lista_roles]
            cur.executemany(query, values)
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al insertar roles del usuario: {e}")
            return False
        finally:
            cur.close()
            con.close()
