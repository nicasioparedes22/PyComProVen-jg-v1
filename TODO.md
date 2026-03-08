# TODO - Anulación de Nota de Crédito de Compra

## Pasos completados:

- [x] 1. `compra_nota_credito_dao.py` — Agregar método `get_notas_credito()` (listado con filtros)
- [x] 2. `compra_nota_credito_dao.py` — Agregar método `get_detalle_nc()` (detalle para modal)
- [x] 3. `compra_nota_credito_dao.py` — Agregar método `get_proveedores_nc()` (filtro de proveedores)
- [x] 4. `compra_nota_credito_dao.py` — Agregar método `anular_nota_credito()` (transacción completa de reversión)
- [x] 5. `compra_nc_rutas.py` — Agregar ruta `GET /consultar-notas-credito` (página listado)
- [x] 6. `compra_nc_rutas.py` — Agregar ruta `GET /get-notas-credito` (API JSON para DataTable)
- [x] 7. `compra_nc_rutas.py` — Agregar ruta `GET /ver-detalle-nc/<id>` (API JSON detalle modal)
- [x] 8. `compra_nc_rutas.py` — Agregar ruta `GET /get-proveedores-nc` (API JSON filtro)
- [x] 9. `compra_nc_rutas.py` — Agregar ruta `POST /anular-nota-credito/<id>` (ejecutar anulación)
- [x] 10. Crear `templates/index-consultar-nc.html` (misma estructura que consultar-facturas)

## Lógica de anulación implementada (SET Paraguay):
- La Factura Original NO se modifica
- Se revierte el stock (suma de vuelta las cantidades descontadas)
- Se anula el registro en cuentas_a_pagar (estado = 'ANULADO')
- Se anula el registro en libro_compras (estado = 'ANULADO')
- Se cambia estado_id = 14 en compra_nota_credito

## URLs disponibles:
- `/compras/consultar-notas-credito`  → Página de listado
- `/compras/get-notas-credito`        → API DataTable (GET)
- `/compras/ver-detalle-nc/<id>`      → API detalle modal (GET)
- `/compras/get-proveedores-nc`       → API filtro proveedores (GET)
- `/compras/anular-nota-credito/<id>` → Anular NC (POST)
