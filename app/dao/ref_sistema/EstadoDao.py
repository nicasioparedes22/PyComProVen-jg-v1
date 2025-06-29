from app.conexion.Conexion import Conexion

class EstadoDao():
    def getEstado(self):
        conexion = Conexion()
        con = None
        cur = None
        try:
            con = conexion.getConexion()
            cur = con.cursor()
            sqlEstado = '''SELECT id, descripcion FROM public.estados;'''
            cur.execute(sqlEstado)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener estados: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
            
