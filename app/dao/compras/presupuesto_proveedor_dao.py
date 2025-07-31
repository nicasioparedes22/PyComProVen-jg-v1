from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date

class PresupuestoProveedorDAO:
    def obtener_presupuesto_proveedor(self, id_presupuesto_proveedor):
        conexion = Conexion()
        cursor = conexion.cursor()
        sql = """
            SELECT pp.id_presupuesto_proveedor, pp.fecha, pp.monto_total, pp.estado, 
                   td.nombre AS tipo_documento
            FROM presupuesto_proveedor pp
            JOIN tipo_documento td ON pp.tipo_documento_id = td.id_tipo_documento
            WHERE pp.id_presupuesto_proveedor = %s;
        """
        cursor.execute(sql, (id_presupuesto_proveedor,))
        resultado = cursor.fetchone()
        conexion.close()
        
        if resultado:
            return {
                'id_presupuesto_proveedor': resultado[0],
                'fecha': to_iso_date(resultado[1]),
                'monto_total': resultado[2],
                'estado': resultado[3],
                'tipo_documento': resultado[4]
            }
        return None


