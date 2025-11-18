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