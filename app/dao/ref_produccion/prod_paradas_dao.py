from app.conexion.Conexion import Conexion

class ProdParadasDao:
    """
    DAO para manejar las paradas de producción.
    """

    def getParadas(self):
        """
        Retorna todas las paradas registradas (sin filtro).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    p.id,
                    p.etapa_id,
                    p.tipo_parada,
                    p.causa_id,
                    c.descripcion AS causa_descripcion,
                    p.descripcion,
                    p.hora_inicio,
                    p.hora_fin,
                    p.duracion_min,
                    p.observaciones
                FROM prod_paradas p
                LEFT JOIN prod_causas_parada c ON p.causa_id = c.id
                ORDER BY p.id DESC;
            """)
            rows = cur.fetchall()
            return [
                {
                    'id': row[0],
                    'etapa_id': row[1],
                    'tipo_parada': row[2],
                    'causa_id': row[3],
                    'causa_descripcion': row[4],
                    'descripcion': row[5],
                    'hora_inicio': row[6],
                    'hora_fin': row[7],
                    'duracion_min': row[8],
                    'observaciones': row[9]
                }
                for row in rows
            ]
        except Exception as e:
            print(f"Error en getParadas: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def getParadasPorEtapa(self, etapa_id):
        """
        Retorna todas las paradas registradas para una etapa específica.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    p.id,
                    p.etapa_id,
                    p.tipo_parada,
                    p.causa_id,
                    c.descripcion AS causa_descripcion,
                    p.descripcion,
                    p.hora_inicio,
                    p.hora_fin,
                    p.duracion_min,
                    p.observaciones
                FROM prod_paradas p
                LEFT JOIN prod_causas_parada c ON p.causa_id = c.id
                WHERE p.etapa_id = %s
                ORDER BY p.hora_inicio DESC;
            """, (etapa_id,))
            rows = cur.fetchall()
            return [
                {
                    'id': row[0],
                    'etapa_id': row[1],
                    'tipo_parada': row[2],
                    'causa_id': row[3],
                    'causa_descripcion': row[4],
                    'descripcion': row[5],
                    'hora_inicio': row[6],
                    'hora_fin': row[7],
                    'duracion_min': row[8],
                    'observaciones': row[9]
                }
                for row in rows
            ]
        except Exception as e:
            print(f"Error en getParadasPorEtapa: {str(e)}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def getParadaById(self, id_parada):
        """
        Retorna una parada específica por su ID.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    p.id,
                    p.etapa_id,
                    p.tipo_parada,
                    p.causa_id,
                    c.descripcion AS causa_descripcion,
                    p.descripcion,
                    p.hora_inicio,
                    p.hora_fin,
                    p.duracion_min,
                    p.observaciones
                FROM prod_paradas p
                LEFT JOIN prod_causas_parada c ON p.causa_id = c.id
                WHERE p.id = %s;
            """, (id_parada,))
            row = cur.fetchone()
            if not row:
                return None
            return {
                'id': row[0],
                'etapa_id': row[1],
                'tipo_parada': row[2],
                'causa_id': row[3],
                'causa_descripcion': row[4],
                'descripcion': row[5],
                'hora_inicio': row[6],
                'hora_fin': row[7],
                'duracion_min': row[8],
                'observaciones': row[9]
            }
        except Exception as e:
            print(f"Error en getParadaById: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def insertarParada(self, data):
        """
        Inserta una nueva parada de producción.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO prod_paradas (
                    etapa_id, tipo_parada, causa_id, descripcion,
                    hora_inicio, hora_fin, duracion_min, observaciones
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                data.get('etapa_id'),
                data.get('tipo_parada'),
                data.get('causa_id'),
                data.get('descripcion'),
                data.get('hora_inicio'),
                data.get('hora_fin'),
                data.get('duracion_min'),
                data.get('observaciones')
            ))
            new_id = cur.fetchone()[0]
            con.commit()
            return new_id
        except Exception as e:
            con.rollback()
            print(f"Error en insertarParada: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizarParada(self, id_parada, data):
        """
        Actualiza los datos de una parada existente.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_paradas
                SET tipo_parada = %s,
                    causa_id = %s,
                    descripcion = %s,
                    hora_inicio = %s,
                    hora_fin = %s,
                    duracion_min = %s,
                    observaciones = %s
                WHERE id = %s;
            """, (
                data.get('tipo_parada'),
                data.get('causa_id'),
                data.get('descripcion'),
                data.get('hora_inicio'),
                data.get('hora_fin'),
                data.get('duracion_min'),
                data.get('observaciones'),
                id_parada
            ))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en actualizarParada: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def eliminarParada(self, id_parada):
        """
        Elimina físicamente una parada (opcionalmente podrías hacer baja lógica si agregás campo 'activo').
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("DELETE FROM prod_paradas WHERE id = %s;", (id_parada,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en eliminarParada: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
