from app.conexion.Conexion import Conexion

class ProMaquinasDao:
    """
    DAO para manejar el catálogo de máquinas de producción.
    """

    def getMaquinas(self):
        """
        Obtiene todas las máquinas activas
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    id, 
                    codigo, 
                    nombre, 
                    tipo, 
                    capacidad_lote, 
                    unidad_capacidad, 
                    tiempo_por_lote_min, 
                    rendimiento_por_hora, 
                    activo
                FROM prod_maquinas 
                WHERE activo = true
                ORDER BY codigo
            """)
            
            results = cur.fetchall()
            
            maquinas = []
            for row in results:
                maquinas.append({
                    'id': row[0],
                    'codigo': row[1],
                    'nombre': row[2],
                    'tipo': row[3],
                    'capacidad_lote': row[4],
                    'unidad_capacidad': row[5],
                    'tiempo_por_lote_min': row[6],
                    'rendimiento_por_hora': row[7],
                    'activo': row[8]
                })
            
            return maquinas
            
        except Exception as e:
            print(f"Error en getMaquinas: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()








    def getMaquinaById(self, maquina_id):
        """
        Obtiene información de una máquina por su ID - CORREGIDO
        """
        conexion = Conexion()  # Importar: from app.conexion.Conexion import Conexion
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            print(f"🔍 Consultando máquina ID: {maquina_id}")
            
            cur.execute("""
                SELECT 
                    id, 
                    codigo, 
                    nombre, 
                    tipo, 
                    capacidad_lote, 
                    unidad_capacidad, 
                    tiempo_por_lote_min, 
                    rendimiento_por_hora, 
                    consumo_energia_kw, 
                    costo_operativo_hora, 
                    ubicacion, 
                    estado,
                    COALESCE(tiempo_setup_min, 5) as tiempo_setup_min, 
                    activo
                FROM prod_maquinas 
                WHERE id = %s AND activo = true
            """, (maquina_id,))
            
            result = cur.fetchone()
            print(f"🔍 Resultado query máquina: {result}")
            
            if result:
                maquina_data = {
                    'id': result[0],
                    'codigo': result[1],
                    'nombre': result[2],
                    'tipo': result[3],
                    'capacidad_lote': result[4],
                    'unidad_capacidad': result[5],
                    'tiempo_por_lote_min': result[6],
                    'rendimiento_por_hora': result[7],
                    'consumo_energia_kw': result[8],
                    'costo_operativo_hora': result[9],
                    'ubicacion': result[10],
                    'estado': result[11],
                    'tiempo_setup_min': result[12],
                    'activo': result[13]
                }
                print(f"✅ Máquina encontrada: {maquina_data['codigo']} - {maquina_data['nombre']}")
                return maquina_data
            
            print(f"❌ No se encontró máquina con ID: {maquina_id}")
            return None
            
        except Exception as e:
            print(f"❌ Error en getMaquinaById: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur: cur.close()
            if con: con.close()

    def insertarMaquina(self, data):
        """
        Inserta una nueva máquina y retorna su ID generado.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO maquinas (
                    codigo, nombre, tipo, capacidad, unidad_capacidad,
                    tiempo_ciclo_min, ubicacion, estado, activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                RETURNING id;
            """, (
                data.get('codigo'),
                data.get('nombre'),
                data.get('tipo'),
                data.get('capacidad'),
                data.get('unidad_capacidad'),
                data.get('tiempo_ciclo_min'),
                data.get('ubicacion'),
                data.get('estado', 'Operativa')
            ))
            new_id = cur.fetchone()[0]
            con.commit()
            return new_id
        except Exception as e:
            con.rollback()
            print(f"Error en insertarMaquina: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizarMaquina(self, id_maquina, data):
        """
        Actualiza los datos de una máquina existente.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE maquinas
                SET codigo = %s,
                    nombre = %s,
                    tipo = %s,
                    capacidad = %s,
                    unidad_capacidad = %s,
                    tiempo_ciclo_min = %s,
                    ubicacion = %s,
                    estado = %s,
                    activo = %s
                WHERE id = %s;
            """, (
                data.get('codigo'),
                data.get('nombre'),
                data.get('tipo'),
                data.get('capacidad'),
                data.get('unidad_capacidad'),
                data.get('tiempo_ciclo_min'),
                data.get('ubicacion'),
                data.get('estado'),
                data.get('activo', True),
                id_maquina
            ))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en actualizarMaquina: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def eliminarMaquina(self, id_maquina):
        """
        Elimina lógicamente una máquina (activo = FALSE).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE maquinas
                SET activo = FALSE
                WHERE id = %s;
            """, (id_maquina,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en eliminarMaquina: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()
