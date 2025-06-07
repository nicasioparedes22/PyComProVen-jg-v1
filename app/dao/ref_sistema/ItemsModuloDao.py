from app.conexion.Conexion import Conexion

class ItemsModuloDao:

    def getItems(self):
        sql = """
            SELECT 
                i.id_item, 
                i.nombre, 
                i.descripcion, 
                i.url,
                i.id_modulo,
                m.nombre AS nombre_modulo
            FROM 
                items_modulo i
            JOIN 
                modulos m ON i.id_modulo = m.id_modulo
            ORDER BY 
                m.nombre, i.nombre;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"❌ Error al obtener items del módulo: {e}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def insertItem(self, id_modulo, nombre, descripcion, url):
        sql = """
            INSERT INTO items_modulo (
                nombre, descripcion, url, id_modulo
            ) VALUES (%s, %s, %s, %s)
            RETURNING id_item;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (nombre, descripcion, url, id_modulo))
            new_id = cur.fetchone()[0]
            con.commit()
            return {"success": True, "id": new_id}
        except Exception as e:
            con.rollback()
            return {"error": str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def updateItem(self, id_item, id_modulo, nombre, descripcion, url):
        sql = """
            UPDATE items_modulo
            SET nombre = %s,
                descripcion = %s,
                url = %s,
                id_modulo = %s
            WHERE id_item = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (nombre, descripcion, url, id_modulo, id_item))
            con.commit()
            return {"success": True, "id": id_item}
        except Exception as e:
            con.rollback()
            return {"error": str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def deleteItem(self, id_item):
        sql = "DELETE FROM items_modulo WHERE id_item = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (id_item,))
            con.commit()
            return {"success": True}
        except Exception as e:
            con.rollback()
            return {"error": str(e)}
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
