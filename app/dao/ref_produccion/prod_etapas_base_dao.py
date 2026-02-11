from app.conexion.Conexion import Conexion

class ProEtapasBaseDao:
    """
    DAO para manejar las etapas base del proceso productivo - VERSIÓN SIMPLIFICADA
    """

    def getEtapaById(self, etapa_id):
        """
        Obtiene una etapa por su ID - VERSIÓN SIMPLIFICADA SIN ORDEN
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            print(f"🔍 Consultando etapa ID: {etapa_id}")
            
            cur.execute("""
                SELECT 
                    id, 
                    codigo, 
                    nombre, 
                    descripcion, 
                    maquina_sugerida_id, 
                    activo
                FROM prod_etapas_base 
                WHERE id = %s AND activo = true
            """, (etapa_id,))
            
            result = cur.fetchone()
            print(f"🔍 Resultado query: {result}")
            
            if result:
                etapa_data = {
                    'id': result[0],
                    'codigo': result[1],
                    'nombre': result[2],
                    'descripcion': result[3],
                    'orden': result[0],  # Usar ID como orden temporal
                    'maquina_sugerida_id': result[4],
                    'activo': result[5]
                }
                print(f"✅ Etapa encontrada: {etapa_data}")
                return etapa_data
            
            print(f"❌ No se encontró etapa con ID: {etapa_id}")
            return None
            
        except Exception as e:
            print(f"❌ Error en getEtapaById: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if cur: cur.close()
            if con: con.close()

    def getEtapasConMaquinasParaProducto(self):
        """
        Obtiene todas las etapas activas con información de máquinas sugeridas - SIMPLIFICADO
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            print(f"🔍 Consultando etapas con máquinas...")
            
            cur.execute("""
                SELECT 
                    e.id,
                    e.codigo,
                    e.nombre,
                    e.descripcion,
                    e.maquina_sugerida_id,
                    m.nombre as maquina_nombre,
                    m.codigo as maquina_codigo,
                    e.activo
                FROM prod_etapas_base e
                LEFT JOIN prod_maquinas m ON e.maquina_sugerida_id = m.id
                WHERE e.activo = true
                ORDER BY e.id ASC
            """)
            
            results = cur.fetchall()
            print(f"🔍 Resultados query: {len(results)} filas")
            
            etapas = []
            for row in results:
                etapa_data = {
                    'id': row[0],
                    'codigo': row[1],
                    'nombre': row[2],
                    'descripcion': row[3],
                    'orden': row[0],  # Usar ID como orden temporal
                    'maquina_sugerida_id': row[4],
                    'maquina_nombre': row[5] if row[5] else 'Sin máquina sugerida',
                    'maquina_codigo': row[6] if row[6] else '',
                    'activo': row[7]
                }
                etapas.append(etapa_data)
                print(f"  - Etapa: {etapa_data['codigo']} - {etapa_data['nombre']}")
            
            print(f"✅ Total etapas procesadas: {len(etapas)}")
            return etapas
            
        except Exception as e:
            print(f"❌ Error en getEtapasConMaquinasParaProducto: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    # Mantener otros métodos existentes pero simplificados...
    def getEtapasBase(self):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, codigo, nombre, descripcion, maquina_sugerida_id, activo
                FROM prod_etapas_base
                WHERE activo = TRUE
                ORDER BY id;
            """)
            rows = cur.fetchall()
            return [
                {
                    'id': r[0],
                    'codigo': r[1],
                    'nombre': r[2],
                    'descripcion': r[3],
                    'orden': r[0],  # Usar ID como orden temporal
                    'maquina_sugerida_id': r[4],
                    'activo': r[5]
                } for r in rows
            ]
        except Exception as e:
            print(f"Error en getEtapasBase: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()


            # ========================================
    # ✅ MÉTODOS NUEVOS PARA EL ABM
    # ========================================

    def getAllEtapas(self):
        """
        Obtiene TODAS las etapas (activas e inactivas) para el ABM
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT 
                    e.id, 
                    e.codigo, 
                    e.nombre, 
                    e.descripcion,
                    e.maquina_sugerida_id,
                    m.nombre as maquina_nombre,
                    m.codigo as maquina_codigo,
                    e.activo
                FROM prod_etapas_base e
                LEFT JOIN prod_maquinas m ON e.maquina_sugerida_id = m.id
                ORDER BY e.id
            """)
            
            results = cur.fetchall()
            
            etapas = []
            for row in results:
                etapas.append({
                    'id': row[0],
                    'codigo': row[1],
                    'nombre': row[2],
                    'descripcion': row[3],
                    'maquina_sugerida_id': row[4],
                    'maquina_nombre': row[5] if row[5] else 'Sin máquina',
                    'maquina_codigo': row[6] if row[6] else '',
                    'activo': row[7]
                })
            
            return etapas
            
        except Exception as e:
            print(f"Error en getAllEtapas: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()

    def insertarEtapa(self, data):
        """
        Inserta una nueva etapa y retorna su ID generado.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO prod_etapas_base (
                    codigo, nombre, descripcion, maquina_sugerida_id, activo
                )
                VALUES (%s, %s, %s, %s, TRUE)
                RETURNING id;
            """, (
                data.get('codigo'),
                data.get('nombre'),
                data.get('descripcion'),
                data.get('maquina_sugerida_id') if data.get('maquina_sugerida_id') else None
            ))
            new_id = cur.fetchone()[0]
            con.commit()
            print(f"✅ Etapa insertada con ID: {new_id}")
            return new_id
        except Exception as e:
            con.rollback()
            print(f"Error en insertarEtapa: {str(e)}")
            return None
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def actualizarEtapa(self, id_etapa, data):
        """
        Actualiza los datos de una etapa existente.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_etapas_base
                SET codigo = %s,
                    nombre = %s,
                    descripcion = %s,
                    maquina_sugerida_id = %s
                WHERE id = %s;
            """, (
                data.get('codigo'),
                data.get('nombre'),
                data.get('descripcion'),
                data.get('maquina_sugerida_id') if data.get('maquina_sugerida_id') else None,
                id_etapa
            ))
            con.commit()
            print(f"✅ Etapa {id_etapa} actualizada correctamente")
            return True
        except Exception as e:
            con.rollback()
            print(f"Error en actualizarEtapa: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if con:
                con.close()

    def cambiarEstado(self, id_etapa, nuevo_estado):
        """
        Cambia el estado activo/inactivo de una etapa (soft delete)
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                UPDATE prod_etapas_base
                SET activo = %s
                WHERE id = %s
            """, (nuevo_estado, id_etapa))
            con.commit()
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
                    SELECT COUNT(*) FROM prod_etapas_base 
                    WHERE LOWER(codigo) = LOWER(%s) AND id != %s
                """, (codigo, id_excluir))
            else:
                cur.execute("""
                    SELECT COUNT(*) FROM prod_etapas_base 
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

    def getEtapasForSelect(self):
        """
        Obtiene etapas activas en formato para Select2
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id, codigo, nombre
                FROM prod_etapas_base
                WHERE activo = true
                ORDER BY id
            """)
            
            results = cur.fetchall()
            
            etapas = []
            for row in results:
                etapas.append({
                    'id': row[0],
                    'text': f"{row[1]} - {row[2]}"  # "E001 - Mezclado"
                })
            
            return etapas
            
        except Exception as e:
            print(f"Error en getEtapasForSelect: {str(e)}")
            return []
        finally:
            if cur: cur.close()
            if con: con.close()