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

    # ========================================
    # ✅ MÉTODOS NUEVOS PARA EL ABM
    # ========================================

    def getAllCausasParada(self):
        """
        Obtiene TODAS las causas de parada (activas e inactivas) para el ABM
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    id, 
                    codigo, 
                    descripcion, 
                    tipo,
                    activo
                FROM prod_causas_parada
                ORDER BY codigo
            """)
            
            results = cur.fetchall()
            
            causas = []
            for row in results:
                causas.append({
                    'id': row[0],
                    'codigo': row[1],
                    'descripcion': row[2],
                    'tipo': row[3],
                    'activo': row[4]
                })
            
            return causas
            
        except Exception as e:
            print(f"Error en getAllCausasParada: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def cambiarEstado(self, id_causa, nuevo_estado):
        """
        Cambia el estado activo/inactivo de una causa de parada (soft delete)
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_causas_parada
                SET activo = %s
                WHERE id = %s
            """, (nuevo_estado, id_causa))
            con.commit()
            print(f"✅ Causa {id_causa} cambió estado a: {nuevo_estado}")
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en cambiarEstado: {str(e)}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()

    def existeCodigo(self, codigo, id_excluir=None):
        """
        Verifica si el código ya existe (case-insensitive)
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            if id_excluir:
                cur.execute("""
                    SELECT COUNT(*) FROM prod_causas_parada 
                    WHERE LOWER(codigo) = LOWER(%s) AND id != %s
                """, (codigo, id_excluir))
            else:
                cur.execute("""
                    SELECT COUNT(*) FROM prod_causas_parada 
                    WHERE LOWER(codigo) = LOWER(%s)
                """, (codigo,))
            
            count = cur.fetchone()[0]
            return count > 0
            
        except Exception as e:
            print(f"Error en existeCodigo: {str(e)}")
            return False
        finally:
            if cur: cur.close()
            if con: con.close()

    def getCausasParadaForSelect(self):
        """
        Obtiene causas de parada activas en formato para Select2
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, codigo, descripcion, tipo
                FROM prod_causas_parada
                WHERE activo = true
                ORDER BY codigo
            """)
            
            results = cur.fetchall()
            
            causas = []
            for row in results:
                causas.append({
                    'id': row[0],
                    'text': f"{row[1]} - {row[2]} ({row[3]})"  # "CP001 - Falta de materia prima (Planificada)"
                })
            
            return causas
            
        except Exception as e:
            print(f"Error en getCausasParadaForSelect: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()