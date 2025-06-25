from app.conexion.Conexion import Conexion

class TipoInsumoDao:
    def getTipoInsumos(self):
        sqlTipoInsumo = '''SELECT id, descripcion, descrip_corta FROM public.tipo_insumo;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlTipoInsumo)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las unidades de medida: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


        
        