from app.conexion.Conexion import Conexion


class ProveedorDao:
    def getProveedor(self):
            sqlProveedor = '''SELECT id_proveedor, ruc, 
            ruc_nro_identificador, razon_social, apellido,
            direccion, email, telefono, id_ciudad, 
            creacion_usuario, creacion_fecha, creacion_hora,
                modificacion_usuario, modificacion_fecha, 
                modificacion_hora, id_pais, id_departamento, 
                id_barrio, tipo_persona FROM public.proveedores;'''
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try: 
                cur.execute(sqlProveedor)
                rows = cur.fetchall()
                proveedores = [
                {
                    'id_proveedor':          row[0],
                    'ruc':                   row[1],
                    'ruc_nro_identificador': row[2],
                    'razon_social':          row[3],
                    'apellido':              row[4],
                    'direccion':             row[5],
                    'email':                 row[6],
                    'telefono':              row[7],
                    'id_ciudad':             row[8],
                    'creacion_usuario':      row[9],
                    'creacion_fecha':        row[10],
                    'creacion_hora':         row[11],
                    'modificacion_usuario':  row[12],
                    'modificacion_fecha':    row[13],
                    'modificacion_hora':     row[14],
                    'id_pais':               row[15],
                    'id_departamento':       row[16],
                    'id_barrio':             row[17],
                    'tipo_persona':          row[18],
                }
                for row in rows
            ]
                
                return proveedores
            except Exception as e:
                print(f"Error al obtener los proveedores: {e}")
                return[]
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()


    def getProveedor_by_id(self):
        pass

