from app.conexion.Conexion import Conexion

class VersionesDao:
    """
    DAO para manejar el catálogo de versiones de fórmulas productivas.
    """

    def getVersionesFormula(self):
        """
        Retorna todas las versiones de fórmulas productivas con estado.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id_version, descripcion, COALESCE(activo, true) as activo
                FROM versiones_formula
                ORDER BY id_version;
            """)
            data = cur.fetchall()

            versiones = [
                {
                    'id_version': row[0], 
                    'descripcion': row[1],
                    'activo': row[2] if len(row) > 2 else True
                } for row in data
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
    
    @classmethod
    def getVersionById(cls, id_version):
        """Obtener versión por ID"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id_version, descripcion, COALESCE(activo, true) as activo
                FROM versiones_formula 
                WHERE id_version = %s;
            """, (id_version,))
            return cur.fetchone()
        except Exception as e:
            print(f"Error al obtener versión: {e}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    @classmethod
    def existeDescripcion(cls, descripcion, id_excluir=None):
        """Verificar si ya existe una descripción (para evitar duplicados)"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            if id_excluir:
                cur.execute("""
                    SELECT COUNT(*) FROM versiones_formula 
                    WHERE UPPER(descripcion) = UPPER(%s) AND id_version != %s;
                """, (descripcion, id_excluir))
            else:
                cur.execute("""
                    SELECT COUNT(*) FROM versiones_formula 
                    WHERE UPPER(descripcion) = UPPER(%s);
                """, (descripcion,))
            
            resultado = cur.fetchone()
            return resultado[0] > 0
        except Exception as e:
            print(f"Error al verificar descripción: {e}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    @classmethod
    def insertVersion(cls, descripcion):
        """Insertar nueva versión"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO versiones_formula (descripcion, activo) 
                VALUES (%s, true) RETURNING id_version;
            """, (descripcion.strip(),))
            id_insertado = cur.fetchone()[0]
            con.commit()
            return id_insertado
        except Exception as e:
            con.rollback()
            print(f"Error al insertar versión: {e}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    @classmethod
    def updateVersion(cls, id_version, descripcion):
        """Actualizar versión existente"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE versiones_formula 
                SET descripcion = %s 
                WHERE id_version = %s;
            """, (descripcion.strip(), id_version))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar versión: {e}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_version, nuevo_estado):
        """Cambiar estado (activar/inactivar) de la versión"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE versiones_formula 
                SET activo = %s 
                WHERE id_version = %s;
            """, (nuevo_estado, id_version))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al cambiar estado de versión: {e}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()