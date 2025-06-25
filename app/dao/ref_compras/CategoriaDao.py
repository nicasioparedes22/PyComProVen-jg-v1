from app.conexion.Conexion import Conexion

class CategoriaDao:
    def getCategorias(self):
        sqlCategoria = '''SELECT id, descripcion, abreviatura FROM public.categorias;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlCategoria)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las categorias: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
