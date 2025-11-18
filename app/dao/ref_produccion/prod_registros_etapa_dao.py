from app.conexion.Conexion import Conexion

class ProdRegistrosEtapaDao:
    """
    DAO para manejar los registros diarios de avance de producción por etapa.
    Incluye inserción, consulta, edición y eliminación.
    """

    # =========================================================
    # =============== REGISTRAR AVANCE DIARIO =================
    # =========================================================
    def registrarAvance(self, etapa_id, data):
        """
        Registra un avance diario de producción para una etapa.
        Actualiza también los totales acumulados en la etapa.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("""
                INSERT INTO prod_registros_etapa (
                    etapa_id, fecha_registro, hora_inicio, hora_fin,
                    cantidad_producida, cantidad_merma, cantidad_perdida,
                    cantidad_rechazada, observaciones, usuario_registro_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                etapa_id,
                data.get('fecha_registro'),
                data.get('hora_inicio'),
                data.get('hora_fin'),
                data.get('cantidad_producida', 0),
                data.get('cantidad_merma', 0),
                data.get('cantidad_perdida', 0),
                data.get('cantidad_rechazada', 0),
                data.get('observaciones'),
                data.get('usuario_registro_id')
            ))

            registro_id = cur.fetchone()[0]

            # Actualiza totales acumulados en la etapa
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET total_producido = total_producido + %s,
                    total_merma = total_merma + %s,
                    total_perdida = total_perdida + %s,
                    total_rechazado = total_rechazado + %s
                WHERE id = %s;
            """, (
                data.get('cantidad_producida', 0),
                data.get('cantidad_merma', 0),
                data.get('cantidad_perdida', 0),
                data.get('cantidad_rechazada', 0),
                etapa_id
            ))

            con.commit()
            return {"success": True, "registro_id": registro_id}

        except Exception as e:
            con.rollback()
            print(f"❌ Error en registrarAvance: {e}")
            return {"error": str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # =========================================================
    # =============== LISTAR AVANCES POR ETAPA ================
    # =========================================================
    def listarAvancesPorEtapa(self, etapa_id):
        """
        Retorna todos los registros diarios de una etapa.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("""
                SELECT 
                    id, etapa_id, fecha_registro, hora_inicio, hora_fin,
                    cantidad_producida, cantidad_merma, cantidad_perdida,
                    cantidad_rechazada, observaciones, usuario_registro_id,
                    fecha_creacion
                FROM prod_registros_etapa
                WHERE etapa_id = %s
                ORDER BY fecha_registro, hora_inicio;
            """, (etapa_id,))

            rows = cur.fetchall()
            return [
                {
                    'id': r[0],
                    'etapa_id': r[1],
                    'fecha_registro': r[2],
                    'hora_inicio': r[3],
                    'hora_fin': r[4],
                    'cantidad_producida': r[5],
                    'cantidad_merma': r[6],
                    'cantidad_perdida': r[7],
                    'cantidad_rechazada': r[8],
                    'observaciones': r[9],
                    'usuario_registro_id': r[10],
                    'fecha_creacion': r[11]
                } for r in rows
            ]

        except Exception as e:
            print(f"❌ Error en listarAvancesPorEtapa: {e}")
            return []

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # =========================================================
    # =============== OBTENER AVANCE POR ID ===================
    # =========================================================
    def obtenerAvancePorId(self, id_registro):
        """
        Devuelve los datos de un registro de avance específico.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("""
                SELECT 
                    id, etapa_id, fecha_registro, hora_inicio, hora_fin,
                    cantidad_producida, cantidad_merma, cantidad_perdida,
                    cantidad_rechazada, observaciones, usuario_registro_id,
                    fecha_creacion
                FROM prod_registros_etapa
                WHERE id = %s;
            """, (id_registro,))
            r = cur.fetchone()
            if not r:
                return None
            return {
                'id': r[0],
                'etapa_id': r[1],
                'fecha_registro': r[2],
                'hora_inicio': r[3],
                'hora_fin': r[4],
                'cantidad_producida': r[5],
                'cantidad_merma': r[6],
                'cantidad_perdida': r[7],
                'cantidad_rechazada': r[8],
                'observaciones': r[9],
                'usuario_registro_id': r[10],
                'fecha_creacion': r[11]
            }

        except Exception as e:
            print(f"❌ Error en obtenerAvancePorId: {e}")
            return None

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # =========================================================
    # =============== ACTUALIZAR REGISTRO =====================
    # =========================================================
    def actualizarAvance(self, id_registro, data):
        """
        Actualiza los datos de un registro diario.
        No modifica los totales acumulados automáticamente.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("""
                UPDATE prod_registros_etapa
                SET hora_inicio = %s,
                    hora_fin = %s,
                    cantidad_producida = %s,
                    cantidad_merma = %s,
                    cantidad_perdida = %s,
                    cantidad_rechazada = %s,
                    observaciones = %s
                WHERE id = %s;
            """, (
                data.get('hora_inicio'),
                data.get('hora_fin'),
                data.get('cantidad_producida', 0),
                data.get('cantidad_merma', 0),
                data.get('cantidad_perdida', 0),
                data.get('cantidad_rechazada', 0),
                data.get('observaciones'),
                id_registro
            ))

            con.commit()
            return {"success": True, "mensaje": "Registro actualizado correctamente."}

        except Exception as e:
            con.rollback()
            print(f"❌ Error en actualizarAvance: {e}")
            return {"error": str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    # =========================================================
    # =============== ELIMINAR REGISTRO =======================
    # =========================================================
    def eliminarAvance(self, id_registro):
        """
        Elimina un registro de avance (borrado físico).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute("DELETE FROM prod_registros_etapa WHERE id = %s;", (id_registro,))
            con.commit()
            return {"success": True, "mensaje": "Registro eliminado correctamente."}

        except Exception as e:
            con.rollback()
            print(f"❌ Error en eliminarAvance: {e}")
            return {"error": str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()
