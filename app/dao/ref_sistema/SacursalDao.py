from app.conexion.Conexion import Conexion
class SacursalDao:
    def get_sucursal_by_id(self, sucursal_id):
        query = "SELECT * FROM sucursales  WHERE id_sucursal = %s"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (sucursal_id,))
            return cur.fetchone()   
        except Exception as e:
            print(f"Error al obtener la sucursales : {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def get_all_sucursales(self):
        query = '''SELECT id_sucursal, id_establecimiento, nombre_sucursal, direccion, ciudad, telefono, correo, activo
            FROM public.sucursales; '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener sucursales: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
