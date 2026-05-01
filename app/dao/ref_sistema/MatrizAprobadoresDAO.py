from app.conexion.Conexion import Conexion

class MatrizAprobadoresDAO:
    """
    DAO para acceder a la tabla matriz_aprobadores.
    Provee métodos para verificar permisos y gestionar registros.
    """
    def get_approvers(self, id_solicitante, tipo_proceso):
        """
        Devuelve la lista de aprobadores válidos para un solicitante y proceso dado.
        Cada elemento es el id del funcionario aprobador.
        """
        sql = """
            SELECT id_funcionario_aprobador
              FROM public.matriz_aprobadores
             WHERE activo = TRUE
               AND id_funcionario_solicitante = %s
               AND tipo_proceso               = %s
             ORDER BY monto_min ASC;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_solicitante, tipo_proceso))
            rows = cur.fetchall()
            # Extrae solo el primer campo de cada tupla
            return [row[0] for row in rows]
        except Exception as e:
            print(f"Error en get_approvers: {e}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def get_presupuesto_aprobador(self, tipo_proceso):
            """
            Devuelve la lista de IDs de funcionarios aprobadores para un proceso específico,
            sin importar quién sea el solicitante.
            """
            sql = """
                SELECT DISTINCT id_funcionario_aprobador
                FROM public.matriz_aprobadores
                WHERE activo = TRUE
                AND tipo_proceso = %s;
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(sql, (tipo_proceso,))
                rows = cur.fetchall()
                # Retorna una lista de IDs [10, ...]
                return [row[0] for row in rows]
            except Exception as e:
                print(f"Error en get_approvers_por_proceso: {e}")
                return []
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()



    # ================================================================ #
    #  ABM                                                               #
    # ================================================================ #

    def getMatrizAprobadores(self):
        sql = """
            SELECT
                ma.id,
                ma.tipo_proceso,
                g.id_gerencia,
                g.gerencia              AS nombre_gerencia,
                d.id_departamento,
                d.nombre                AS nombre_departamento,
                fs.id                   AS id_solicitante,
                ps.nombres              AS nombres_solicitante,
                ps.apellidos            AS apellidos_solicitante,
                fa.id                   AS id_aprobador,
                pa.nombres              AS nombres_aprobador,
                pa.apellidos            AS apellidos_aprobador,
                ma.activo
            FROM matriz_aprobadores ma
            LEFT JOIN gerencias     g   ON g.id_gerencia     = ma.id_gerencia
            LEFT JOIN departamentos d   ON d.id_departamento = ma.id_departamento
            LEFT JOIN funcionarios  fs  ON fs.id             = ma.id_funcionario_solicitante
            LEFT JOIN personas      ps  ON ps.id_persona     = fs.persona_id
            LEFT JOIN funcionarios  fa  ON fa.id             = ma.id_funcionario_aprobador
            LEFT JOIN personas      pa  ON pa.id_persona     = fa.persona_id
            ORDER BY ma.tipo_proceso, g.gerencia, ps.apellidos
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en getMatrizAprobadores: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def insertMatrizAprobador(self, tipo_proceso, id_gerencia, id_departamento,
                            id_funcionario_solicitante, id_funcionario_aprobador):
        sql = """
            INSERT INTO matriz_aprobadores
                (tipo_proceso, id_gerencia, id_departamento,
                id_funcionario_solicitante, id_funcionario_aprobador, activo)
            VALUES (%s, %s, %s, %s, %s, TRUE)
            RETURNING id
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (
                tipo_proceso.lower(),
                id_gerencia or None,
                id_departamento or None,
                id_funcionario_solicitante or None,
                id_funcionario_aprobador,
            ))
            new_id = cur.fetchone()[0]
            con.commit()
            return {'success': True, 'id': new_id}
        except Exception as e:
            con.rollback()
            return {'error': str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    def updateMatrizAprobador(self, id, tipo_proceso, id_gerencia, id_departamento,
                            id_funcionario_solicitante, id_funcionario_aprobador, activo):
        sql = """
            UPDATE matriz_aprobadores SET
                tipo_proceso               = %s,
                id_gerencia                = %s,
                id_departamento            = %s,
                id_funcionario_solicitante = %s,
                id_funcionario_aprobador   = %s,
                activo                     = %s
            WHERE id = %s
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (
                tipo_proceso.lower(),
                id_gerencia or None,
                id_departamento or None,
                id_funcionario_solicitante or None,
                id_funcionario_aprobador,
                activo,
                id,
            ))
            con.commit()
            return {'success': True}
        except Exception as e:
            con.rollback()
            return {'error': str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    def deleteMatrizAprobador(self, id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("DELETE FROM matriz_aprobadores WHERE id = %s", (id,))
            con.commit()
            return {'success': True}
        except Exception as e:
            con.rollback()
            return {'error': str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ── Combos para el formulario ─────────────────────────────────── #

    def getFuncionariosActivos(self):
        sql = """
              SELECT
                f.id,
                 nro_legajo || ' - ' ||  p.nombres || ' ' || p.apellidos AS nombre_completo
            FROM funcionarios f
            JOIN personas p ON p.id_persona = f.persona_id
            WHERE f.estado = 'activo'
    		 ORDER BY nro_legajo;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error en getFuncionariosActivos: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def getGerencias(self):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("SELECT id_gerencia, gerencia FROM gerencias ORDER BY gerencia")
            return cur.fetchall()
        except Exception as e:
            print(f"Error en getGerencias: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def getDepartamentosPorGerencia(self, id_gerencia):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id_departamento, nombre
                FROM departamentos
                WHERE gerencia_id = %s
                ORDER BY nombre
            """, (id_gerencia,))
            return cur.fetchall()
        except Exception as e:
            print(f"Error en getDepartamentosPorGerencia: {e}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()