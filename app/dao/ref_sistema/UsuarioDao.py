from app.conexion.Conexion import Conexion

class UsuarioDao:
    def getUsuarios(self):
        query = """
                SELECT u.id_usuario, u.username, u.funcionario_id,
                   CONCAT('(', f.nro_legajo, ') ', p.nombres, ' - ', p.apellidos) AS nombre_funcionario, c.nombre as nombre_cargo
            FROM usuarios u
            LEFT JOIN funcionarios f ON u.funcionario_id = f.id
            LEFT JOIN personas p ON f.persona_id = p.id_persona 
            left join cargos c on c.id_cargo = f.cargo_id 
            ORDER BY u.id_usuario;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            rows = cur.fetchall()
            return [
                {
                    'id_usuario': row[0],
                    'username': row[1],
                    'funcionario_id': row[2],
                    'nombre_funcionario': row[3],
                    'nombre_cargo': row[4]
                } for row in rows
            ]
        except Exception as e:
            print(f"Error al obtener usuarios: {e}")
            return []
        finally:
            cur.close()
            con.close()

    def insertUsuario(self, username, funcionario_id):
        query_check = "SELECT COUNT(*) FROM usuarios WHERE LOWER(username) = LOWER(%s);"
        query_insert = """
            INSERT INTO usuarios (username, funcionario_id)
            VALUES (%s, %s)
            RETURNING id_usuario;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query_check, (username,))
            if cur.fetchone()[0] > 0:
                return None  # Usuario ya existe
            cur.execute(query_insert, (username, funcionario_id))
            new_id = cur.fetchone()[0]
            con.commit()
            return new_id
        except Exception as e:
            con.rollback()
            print(f"Error al insertar usuario: {e}")
            return None
        finally:
            cur.close()
            con.close()

    def updateUsuario(self, id_usuario, username, funcionario_id):
        query_check = """
            SELECT COUNT(*) FROM usuarios 
            WHERE LOWER(username) = LOWER(%s) AND id_usuario <> %s;
        """
        query_update = """
            UPDATE usuarios
            SET username = %s, funcionario_id = %s
            WHERE id_usuario = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query_check, (username, id_usuario))
            if cur.fetchone()[0] > 0:
                return False  # Ya existe otro usuario con ese username
            cur.execute(query_update, (username, funcionario_id, id_usuario))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar usuario: {e}")
            return False
        finally:
            cur.close()
            con.close()

    def deleteUsuario(self, id_usuario):
        query = "DELETE FROM usuarios WHERE id_usuario = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (id_usuario,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar usuario: {e}")
            return False
        finally:
            cur.close()
            con.close()

    def getFuncionariosParaCombo(self):
        query = """
             SELECT f.id, CONCAT('(', f.nro_legajo, ') ', p.nombres, ' - ', p.apellidos, ' - ', f2.nombre ) AS nombre
            FROM funcionarios f
            JOIN personas p ON f.persona_id = p.id_persona 
            join cargos  f2 on f2.id_cargo = f.cargo_id;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            return [{'id': row[0], 'nombre': row[1]} for row in cur.fetchall()]
        except Exception as e:
            print("Error al obtener funcionarios para combo:", e)
            return []
        finally:
            cur.close()
            con.close()

    @staticmethod
    def obtener_por_username(username):
        query = ''' SELECT us.id_usuario, us.username, us.funcionario_id, concat(p.nombres, ' ',p.apellidos) as nombre,
          f.sucursal_id,us.password
        FROM usuarios us join funcionarios f on f.id = us.funcionario_id  join personas p on p.id_persona = f.persona_id 
        WHERE LOWER(username) = LOWER(%s);'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (username,))
            row = cur.fetchone()
            if row:
                return {
                    'id_usuario': row[0],
                    'username': row[1],
                    'funcionario_id': row[2],
                    'nombre_funcionario': row[3],  # Asumiendo que el nombre del funcionario se obtiene de otra manera   
                    'sucursal_id': row[4],
                    'password': row[5]
                }
            return None
        except Exception as e:
            print(f"Error al obtener usuario por username: {e}")
            return None
        finally:
            cur.close()
            con.close()
