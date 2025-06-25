from app.conexion.Conexion import Conexion

class MarcaDao:
    def getMarcas(self):
        sqlMarca = '''SELECT id, descripcion FROM public.marcas;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlMarca)
            return  cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las marcas: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
                
