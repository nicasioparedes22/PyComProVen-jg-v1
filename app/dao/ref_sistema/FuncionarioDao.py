from app.conexion.Conexion import Conexion

class FuncionarioDao:
    def getFuncionarios(self):
        sql = """ SELECT 
                    f.id AS funcionario_id,
                    p.id_persona,
                    p.nombres,
                    p.apellidos,
                    f.nro_legajo,
                    f.fecha_ingreso,
                    f.fecha_egreso,
                    f.estado,
                    c.es_jefe,
                    c.es_gerente,
                    g.id_gerencia ,
                    g.gerencia AS nombre_gerencia,
                    d.id_departamento ,
                    d.nombre AS nombre_departamento,
                    c.id_cargo ,
                    c.nombre AS nombre_cargo,
                    c.es_gerente_general,
                    p.ci AS cedula,
                    s.id_sucursal,
                    s.nombre_sucursal 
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
                join sucursales s on s.id_sucursal = f.sucursal_id 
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


    # Método para actualizar un funcionario
    def updateFuncionario(self, id_funcionario, persona_id, gerencia_id, departamento_id, cargo_id, nro_legajo, fecha_ingreso_id, estado, sucursal_id):
        sql_update = """
            UPDATE public.funcionarios
            SET persona_id = %s,
                departamento_id = %s,
                cargo_id = %s,
                nro_legajo = %s,
                fecha_ingreso = %s,
                estado = %s,
                sucursal_id = %s
            WHERE id = %s
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # 🔍 1. Verificar si cargo existe
            cur.execute("""
                SELECT es_jefe, es_gerente, es_gerente_general
                FROM cargos
                WHERE id_cargo = %s
            """, (cargo_id,))
            cargo = cur.fetchone()

            if not cargo:
                raise Exception("El cargo especificado no existe.")

            es_jefe, es_gerente, es_gerente_general = cargo

            # 🚨 2. Validar Gerente General único
            if es_gerente_general:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios f
                    JOIN cargos c ON f.cargo_id = c.id_cargo
                    WHERE c.es_gerente_general = TRUE AND f.id != %s
                """, (id_funcionario,))
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe otro Gerente General registrado.")

            # 🚨 3. Validar Gerente por Gerencia
            if es_gerente:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios f
                    JOIN departamentos d ON f.departamento_id = d.id_departamento
                    JOIN cargos c ON f.cargo_id = c.id_cargo
                    WHERE c.es_gerente = TRUE AND d.gerencia_id = %s AND f.id != %s
                """, (gerencia_id, id_funcionario))
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe otro Gerente en esta gerencia.")

            # 🚨 4. Validar Jefe por Departamento
            if es_jefe:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios f
                    JOIN cargos c ON f.cargo_id = c.id_cargo
                    WHERE c.es_jefe = TRUE AND f.departamento_id = %s AND f.id != %s
                """, (departamento_id, id_funcionario))
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe otro Jefe en este departamento.")

            # 🧠 5. Validar persona sin otra alta activa (excepto el actual)
            cur.execute("""
                SELECT COUNT(*) FROM funcionarios
                WHERE persona_id = %s AND estado = 'activo' AND fecha_egreso IS NULL AND id != %s
            """, (persona_id, id_funcionario))
            if cur.fetchone()[0] > 0:
                raise Exception("La persona ya tiene otro funcionario activo sin fecha de egreso.")

            # 🧠 6. Validar legajo único (excepto el actual)
            cur.execute("SELECT nro_legajo FROM funcionarios WHERE id = %s", (id_funcionario,))
            original_legajo = cur.fetchone()[0]
            print(f"Actualizando funcionario ID={id_funcionario} con legajo={nro_legajo}")

            # Validamos solo si el legajo fue modificado
            if nro_legajo != original_legajo:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios
                    WHERE nro_legajo = %s AND estado = 'activo' AND id != %s
                """, (nro_legajo, id_funcionario))
                if cur.fetchone()[0] > 0:
                    raise Exception("El número de legajo ya está en uso por otro funcionario activo.")

            # ✅ 7. Ejecutar UPDATE
            cur.execute(sql_update, (
                persona_id,
                departamento_id,
                cargo_id,
                nro_legajo,
                fecha_ingreso_id,
                estado,
                sucursal_id,
                id_funcionario
            ))

            con.commit()
            return {"success": True, "id": id_funcionario}

        except Exception as e:
            con.rollback()
            return {"error": str(e)}

        finally:
            if cur:
                cur.close()
            if con:
                con.close()


    def insertFuncionario(self, persona_id, gerencia_id, departamento_id, cargo_id, nro_legajo, fecha_ingreso_id, estado,sucursal_id):
        sql_insert = """
            INSERT INTO public.funcionarios (
                persona_id, departamento_id, cargo_id, nro_legajo,
                fecha_ingreso, fecha_egreso, estado, sucursal_id
            )
            VALUES (%s, %s, %s, %s, %s, NULL, %s, %s)
            RETURNING id;
        """
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        
        try:
            # 1️⃣ Obtener datos del cargo
            cur.execute("""
                SELECT es_jefe, es_gerente, es_gerente_general
                FROM cargos
                WHERE id_cargo = %s
            """, (cargo_id,))
            cargo = cur.fetchone()
            
            if not cargo:
                raise Exception("El cargo especificado no existe.")
            
            es_jefe, es_gerente, es_gerente_general = cargo

            # 2️⃣ Validar Gerente General
            if es_gerente_general:
                cur.execute("""
                     SELECT COUNT(*) FROM funcionarios f
                    JOIN cargos c ON f.cargo_id = c.id_cargo 
                    WHERE c.es_gerente_general = true
                """)
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe un Gerente General registrado.")
            
            # 3️⃣ Validar Gerente por Gerencia
            if es_gerente:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios f
                    JOIN departamentos d ON f.departamento_id = d.id_departamento
                    JOIN cargos c ON f.cargo_id = c.id_cargo
                    WHERE c.es_gerente = TRUE AND d.gerencia_id = %s
                """, (gerencia_id,))
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe un Gerente en esta gerencia.")
            
            # 4️⃣ Validar Jefe por Departamento
            if es_jefe:
                cur.execute("""
                    SELECT COUNT(*) FROM funcionarios f
                    JOIN cargos c ON f.cargo_id = c.id_cargo
                    WHERE c.es_jefe = TRUE AND f.departamento_id = %s
                """, (departamento_id,))
                if cur.fetchone()[0] > 0:
                    raise Exception("Ya existe un Jefe en este departamento.")
            
            # 5️⃣ Validar que persona no tenga otro activo sin egreso
            cur.execute("""
                SELECT COUNT(*) FROM funcionarios
                WHERE persona_id = %s AND estado = 'activo' AND fecha_egreso IS NULL
            """, (persona_id,))
            if cur.fetchone()[0] > 0:
                raise Exception("La persona ya tiene un funcionario activo sin fecha de egreso.")
            # 6️⃣ Validar que el número de legajo sea único
            cur.execute("""
                SELECT COUNT(*) FROM funcionarios
                WHERE nro_legajo = %s AND estado = 'activo'
            """, (nro_legajo,))
            if cur.fetchone()[0] > 0:
                raise Exception("El número de legajo ya está en uso por otro funcionario activo.")

            # ✅ Inserción final
            cur.execute(sql_insert, (
                persona_id, departamento_id, cargo_id,
                nro_legajo, fecha_ingreso_id, estado,sucursal_id,
            ))
            
            id_funcionario = cur.fetchone()[0]
            con.commit()
            return {"success": True, "id": id_funcionario}
        
        except Exception as e:
            con.rollback()
            return {"error": str(e)}
        
        finally:
            if cur:
                cur.close()
            if con:
                con.close()


# En app/dao/ref_sistema/FuncionarioDao.py

    def getFuncionariosActivos(self):
        """
        Retorna todos los funcionarios activos con sus cargos para asignación en producción.
        """    
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    f.id,
                    p.nombres,
                    p.apellidos,
                    c.nombre as cargo_nombre,
                    d.nombre as departamento_nombre,
                    f.estado
                FROM funcionarios f
                INNER JOIN personas p ON f.persona_id = p.id_persona
                LEFT JOIN cargos c ON f.cargo_id = c.id_cargo
                LEFT JOIN departamentos d ON c.departamento_id = d.id_departamento
                WHERE f.estado = 'activo'
                ORDER BY p.nombres, p.apellidos;
            """)
            rows = cur.fetchall()
            
            resultado = []
            for r in rows:
                resultado.append({
                    'id': r[0],
                    'nombres': r[1] if r[1] else '',
                    'apellidos': r[2] if r[2] else '',
                    'nombre_completo': f"{r[1] or ''} {r[2] or ''}".strip(),
                    'cargo': r[3] if r[3] else 'Sin cargo',
                    'departamento': r[4] if r[4] else 'Sin departamento',
                    'estado': r[5]
                })
            
            print(f"✅ Funcionarios activos cargados: {len(resultado)}")
            return resultado
            
        except Exception as e:
            print(f"❌ Error en getFuncionariosActivos: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def getFuncionariosActivosOperarios(self):
            """
            Retorna todos los funcionarios activos con sus cargos para asignación en producción.
            """    
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute("""
                    SELECT 
                        f.id,
                        p.nombres,
                        p.apellidos,
                        c.nombre as cargo_nombre,
                        d.nombre as departamento_nombre,
                        f.estado
                    FROM funcionarios f
                    INNER JOIN personas p ON f.persona_id = p.id_persona
                    LEFT JOIN cargos c ON f.cargo_id = c.id_cargo
                    LEFT JOIN departamentos d ON c.departamento_id = d.id_departamento
                    WHERE f.estado = 'activo' and c.id_cargo =  11
                    ORDER BY p.nombres, p.apellidos;
                """)
                rows = cur.fetchall()
                
                resultado = []
                for r in rows:
                    resultado.append({
                        'id': r[0],
                        'nombres': r[1] if r[1] else '',
                        'apellidos': r[2] if r[2] else '',
                        'nombre_completo': f"{r[1] or ''} {r[2] or ''}".strip(),
                        'cargo': r[3] if r[3] else 'Sin cargo',
                        'departamento': r[4] if r[4] else 'Sin departamento',
                        'estado': r[5]
                    })
                
                print(f"✅ Funcionarios activos cargados: {len(resultado)}")
                return resultado
                
            except Exception as e:
                print(f"❌ Error en getFuncionariosActivos: {str(e)}")
                import traceback
                traceback.print_exc()
                return []
            finally:
                if cur: cur.close()
                if con: con.close()