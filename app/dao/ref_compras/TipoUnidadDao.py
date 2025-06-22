from app.conexion.Conexion import Conexion

class TipoUnidadDao:
    def getTipoInsumos(self):
        sqlTipoInsumo = "SELECT id, descripcion, descrip_corta FROM public.tipo_insumo;"
        
        