# Trendify — Same-Day Change Request: Gift Orders

## Change Request y alcance
Durante checkout web, permitir marcar una compra como regalo y agregar un mensaje opcional de hasta 200 caracteres. Guardar ambos campos en SQLite, mostrar su información en confirmación e historial, y conservar las compras regulares y el comportamiento del marketplace sin cambiar su JSON.

## Cambio de diseño
El sistema de M3 conserva dos adaptadores de entrada (web y marketplace) que llaman a `ordering.place_order()` para validar inventario, fulfillment y persistir órdenes. Se añadieron dos propiedades **opcionales** al `OrderRequest` compartido, ambas con valores por defecto de orden regular. El adaptador web recoge esos campos. El marketplace no se modificó: llama al servicio con los defaults y sigue generando órdenes regulares.

```
CHECKOUT HTML  -- is_gift / gift_message --> checkout.py ----+
                                                           |
MARKETPLACE JSON ----------------------> marketplace.py ----+--> ordering.py
                                                                |  valida límite de 200
                                                                |  y orden/inventario
                                                                v
                                                         Order + OrderItem
                                                                |
                                                       SQLite (migración)
                                                                |
                                                        confirmación / historial
```

### Componentes afectados
- `src/store/models.py`: `is_gift BOOLEAN NOT NULL DEFAULT 0` y `gift_message VARCHAR(200) NOT NULL DEFAULT ''`.
- `src/store/migrations.py` y `src/store/db.py`: migración incremental repetible, ejecutada al inicializar; datos históricos preservados como órdenes regulares.
- `src/store/ordering.py`: valida tipos y longitud, normaliza mensajes y persiste los dos campos dentro del flujo compartido.
- `src/store/routes/checkout.py` y `templates/checkout.html`: casilla de regalo y mensaje opcional; no cambia el cobro ni el stock.
- `templates/order_confirmation.html` y `templates/orders.html`: muestran marcador de regalo y mensaje si existe (Jinja autoescapa contenido).
- `routes/marketplace.py`: **sin cambios**.

### Dirección de dependencias
Los adaptadores dependen del servicio compartido; el servicio depende de las entidades y de fulfillment; las vistas leen la orden persistida. La selección de regalo no altera la lógica de pago, inventario ni idempotencia.

## Decisión y trade-off
Se añadieron dos columnas a la tabla `orders` existente, en lugar de crear una tabla/entidad `Gift` o una jerarquía de pedidos. **Ventaja:** implementación pequeña, migración simple, consultas y presentación directas. **Costo:** el modelo `Order` almacena campos que no se usan en las compras regulares y el límite de 200 se valida en la capa de aplicación (SQLite no lo garantiza por el tipo `VARCHAR(200)`). Para el alcance académico y el cambio urgente, ese costo es aceptable.

## Verificaciones requeridas
- Checkout con regalo y mensaje: confirmación, historial, base de datos.
- Checkout con regalo sin mensaje.
- Checkout regular: `is_gift=False` y mensaje vacío.
- Límite: 200 caracteres aceptados, 201 rechazados antes del cobro.
- Migración desde base M3 antigua: se conservan las órdenes y se asignan defaults regulares; arranque repetible.
- Marketplace: mismo JSON, mismo comportamiento de cobro externo, reintentos idempotentes, datos de regalo desactivados.
- Suite completa de pytest y GitHub Actions **después de integrar todos los PR**.

## Uso de IA
Se utilizaron herramientas de IA como apoyo para generar propuestas de cambios, tests y organización del trabajo; el equipo debe revisar los archivos y validar su integración mediante las pruebas locales y GitHub Actions.

## Evidencias a reunir antes de entregar
Captura de checkout regalo + mensaje; confirmación de regalo; historial mostrando regalo y mensaje; compra regular; persistencia tras reinicio; tests focalizados y suite completa; workflow verde en `main`; PR/merge de contribuciones. El PDF es `same-day-change-evidence.pdf` y se presenta **idéntico** por los cinco integrantes de forma individual en Canvas.
