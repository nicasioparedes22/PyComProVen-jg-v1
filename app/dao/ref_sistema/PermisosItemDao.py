from app.conexion.Conexion import Conexion

class PermisosItemDao:
    def getItemsConPermisosPorRol(self, id_rol=None):
        if id_rol:
            sql = """
                SELECT i.id_item, i.nombre, i.url,
                    COALESCE(p.puede_ver, false),
                    COALESCE(p.puede_crear, false),
                    COALESCE(p.puede_editar, false),
                    COALESCE(p.puede_eliminar, false)
                FROM items_modulo i
                LEFT JOIN permisos_item p
                ON i.id_item = p.id_item AND p.id_rol = %s
                ORDER BY i.nombre;
            """
            params = (id_rol,)
        else:
            sql = """
                SELECT i.id_item, i.nombre, i.url,
                    false AS puede_ver,
                    false AS puede_crear,
                    false AS puede_editar,
                    false AS puede_eliminar
                FROM items_modulo i
                ORDER BY i.nombre;
            """
            params = ()

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, params)
            return cur.fetchall()
        except Exception as e:
            print(" Error al obtener items:", e)
            return []
        finally:
            cur.close()
            con.close()

    def getItemsSinPermisos(self):
        sql = "SELECT id_item, nombre, url FROM items_modulo ORDER BY nombre;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(" Error al obtener ítems:", e)
            return []
        finally:
            cur.close()
            con.close()

    def guardarPermisosPorRol(self, id_rol, permisos_dict):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Eliminar anteriores
            cur.execute("DELETE FROM permisos_item WHERE id_rol = %s;", (id_rol,))

            for id_item, permisos in permisos_dict.items():
                cur.execute("""
                    INSERT INTO permisos_item (
                        id_rol, id_item,
                        puede_ver, puede_crear, puede_editar, puede_eliminar
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    id_rol,
                    id_item,
                    permisos.get('ver', False),
                    permisos.get('crear', False),
                    permisos.get('editar', False),
                    permisos.get('eliminar', False)
                ))

            con.commit()
            return {'success': True}
        except Exception as e:
            con.rollback()
            return {'error': str(e)}
        finally:
            cur.close()
            con.close()

    def get_matriz_permisos(self):
        sql = """
            SELECT 
                r.id_rol, r.nombre AS nombre_rol,
                i.id_item, i.nombre AS nombre_item, i.url,
                COALESCE(p.puede_ver, false) AS puede_ver,
                COALESCE(p.puede_crear, false) AS puede_crear,
                COALESCE(p.puede_editar, false) AS puede_editar,
                COALESCE(p.puede_eliminar, false) AS puede_eliminar
            FROM roles r
            CROSS JOIN items_modulo i
            LEFT JOIN permisos_item p ON p.id_rol = r.id_rol AND p.id_item = i.id_item
            ORDER BY r.nombre, i.nombre;
        """
        con = Conexion().getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(" Error al obtener matriz de permisos:", e)
            return []
        finally:
            cur.close()
            con.close()


    def obtener_menu_usuario(self, id_usuario=1):
        sql = """
            SELECT 
                m.id_modulo,
                m.nombre AS nombre_modulo,
                m.descripcion AS descripcion_modulo,
                i.id_item,
                i.nombre AS nombre_item,
                i.url AS url_item,
                m.icono
            FROM usuarios u
            JOIN usuario_roles ur ON ur.id_usuario = u.id_usuario
            JOIN permisos_item pi ON pi.id_rol = ur.id_rol
            JOIN items_modulo i ON i.id_item = pi.id_item
            JOIN modulos m ON m.id_modulo = i.id_modulo
            WHERE u.id_usuario = %s
            AND pi.puede_ver = TRUE
            ORDER BY id_modulo,pi.id_item ;
        """


        params = (id_usuario,)

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, params)
            return cur.fetchall()
        except Exception as e:
            print("Error al obtener menú de usuario:", e)
            return []
        finally:
            cur.close()
            con.close()
