from app.conexion.Conexion import Conexion

class ProdCausasParadaDao:
    """
    DAO para manejar las causas de paradas de producción.
    """

    def getCausasParada(self):
        """
        Retorna todas las causas de parada activas.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, codigo, descripcion, tipo, activo
                FROM prod_causas_parada
                WHERE activo = TRUE
                ORDER BY codigo;
            """)
            rows = cur.fetchall()
            return [
                {
                    'id': row[0],
                    'codigo': row[1],
                    'descripcion': row[2],
                    'tipo': row[3],
                    'activo': row[4]
                }
                for row in rows
            ]
        except Exception as e:
            print(f"Error en getCausasParada: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def getCausaParadaById(self, id_causa):
        """
        Retorna una causa de parada por su ID.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, codigo, descripcion, tipo, activo
                FROM prod_causas_parada
                WHERE id = %s;
            """, (id_causa,))
            row = cur.fetchone()
            if not row:
                return None
            return {
                'id': row[0],
                'codigo': row[1],
                'descripcion': row[2],
                'tipo': row[3],
                'activo': row[4]
            }
        except Exception as e:
            print(f"Error en getCausaParadaById: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def insertarCausaParada(self, data):
        """
        Inserta una nueva causa de parada.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO prod_causas_parada (codigo, descripcion, tipo, activo)
                VALUES (%s, %s, %s, TRUE)
                RETURNING id;
            """, (
                data.get('codigo'),
                data.get('descripcion'),
                data.get('tipo')
            ))
            new_id = cur.fetchone()[0]
            con.commit()
            return new_id
        except Exception as e:
            con.rollback()
            print(f"Error en insertarCausaParada: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizarCausaParada(self, id_causa, data):
        """
        Actualiza los datos de una causa de parada existente.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_causas_parada
                SET codigo = %s,
                    descripcion = %s,
                    tipo = %s,
                    activo = %s
                WHERE id = %s;
            """, (
                data.get('codigo'),
                data.get('descripcion'),
                data.get('tipo'),
                data.get('activo', True),
                id_causa
            ))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en actualizarCausaParada: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def eliminarCausaParada(self, id_causa):
        """
        Elimina lógicamente una causa de parada (activo = FALSE).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_causas_parada
                SET activo = FALSE
                WHERE id = %s;
            """, (id_causa,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en eliminarCausaParada: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
