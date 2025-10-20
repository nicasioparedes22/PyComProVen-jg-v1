from app.conexion.Conexion import Conexion

class VersionesDao:
    """
    DAO para manejar el catálogo de versiones de fórmulas productivas.
    """

    def getVersionesFormula(self):
        """
        Retorna todas las versiones activas de fórmulas productivas.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id_version, descripcion
                FROM versiones_formula
                WHERE activo = TRUE
                ORDER BY id_version;
            """)
            data = cur.fetchall()

            versiones = [
                {'id_version': row[0], 'descripcion': row[1]} for row in data
            ]

            return versiones

        except Exception as e:
            print(f"Error en getVersionesFormula: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
