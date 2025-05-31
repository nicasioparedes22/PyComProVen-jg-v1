from app.conexion.Conexion import Conexion

class FuncionarioDao:
    def getFuncionarios(self):
        sql = """
                SELECT 
                    f.id AS funcionario_id,
                    p.id_persona,
                    p.nombres,
                    p.apellidos,
                    f.nro_legajo,
                    f.fecha_ingreso,
                    f.fecha_egreso,
                    f.estado,
                    f.es_jefe,
                    f.es_gerente,
                    g.id_gerencia ,
                    g.gerencia AS nombre_gerencia,
                    d.id_departamento ,
                    d.nombre AS nombre_departamento,
                    c.id_cargo ,
                    c.nombre AS nombre_cargo
                FROM 
                    funcionarios f
                JOIN 
                    personas p ON f.persona_id = p.id_persona
                JOIN 
                    departamentos d ON f.departamento_id = d.id_departamento
                JOIN 
                    gerencias g ON d.gerencia_id = g.id_gerencia
                JOIN 
                    cargos c ON f.cargo_id = c.id_cargo
                ORDER BY 
                    g.gerencia, d.nombre, p.apellidos;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los funcionarios: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def insertFuncionario(self, nombre, apellido, cargo_id):
        sql_check = """
            SELECT id_funcionario FROM public.funcionarios 
            WHERE LOWER(nombre) = LOWER(%s) AND LOWER(apellido) = LOWER(%s) AND cargo_id = %s;
        """
        sql_insert = """
            INSERT INTO public.funcionarios (nombre, apellido, cargo_id)
            VALUES (%s, %s, %s) RETURNING id_funcionario;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, apellido, cargo_id))
            if cur.fetchone():
                return None
            cur.execute(sql_insert, (nombre, apellido, cargo_id))
            id_funcionario = cur.fetchone()[0]
            con.commit()
            return id_funcionario
        except Exception as e:
            con.rollback()
            print(f"Error al insertar el funcionario: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()