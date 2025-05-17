from app.conexion.Conexion import Conexion

class EstablecimientoDao:

    def getEstablecimiento(self):
        """Obtiene todos los establecimientos ordenados por ID"""
        # Consulta SQL que selecciona todos los campos necesarios
        # y ordena los resultados por id_establecimiento
        establecimientoSQL = """
        SELECT id_establecimiento, nombre_establecimiento, locacion, 
        nombre_propietario, ruc, razon_social, ciudad_establecimiento, 
        rubro, telefono, correo_electronico
        FROM public.establecimiento;
        """
        # Crear instancia de conexión y obtener cursor
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        
        try:
            # Ejecutar la consulta SQL
            cur.execute(establecimientoSQL)
            # Obtener todos los resultados
            listar_establecimiento = cur.fetchall()
            
            # Convertir los resultados a una lista de diccionarios
            # Esto hace que sea más fácil acceder a los datos en las plantillas
            return  listar_establecimiento   # Si no hay resultados, retorna lista vacía

        except con.Error as e:
            # Manejo detallado de errores de PostgreSQL
            # pgcode: código de error específico de PostgreSQL
            # pgerror: mensaje de error detallado
            print(f"Error al obtener establecimiento - Código: {e.pgcode}, Mensaje: {e.pgerror}")
            return []

        finally:
            # Cerrar recursos de manera segura
            # Verificar que existan antes de intentar cerrarlos
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
