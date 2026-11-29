/*
  PROYECTO FINAL - BASES DE DATOS
  Entregable: Optimización de consultas mediante índices
  Motor: PostgreSQL

  Script idempotente: crea los índices si todavía no existen.
  Ejecuta ANALYZE y muestra los planes actuales con EXPLAIN ANALYZE.
  Los planes "antes" deben conservarse como evidencia histórica en el informe.
*/

-- 1. Consultas analizadas
EXPLAIN ANALYZE
SELECT * FROM reserva WHERE id_huesped = 3;

EXPLAIN ANALYZE
SELECT * FROM solicitud_mantenimiento
WHERE id_habitacion = 3 AND estado = 'P';

EXPLAIN ANALYZE
SELECT * FROM pago WHERE metodo_pago = 'YAPE';

-- 2. Índices seleccionados
CREATE INDEX IF NOT EXISTS idx_reserva_id_huesped
ON reserva (id_huesped);

CREATE INDEX IF NOT EXISTS idx_mantenimiento_habitacion_estado
ON solicitud_mantenimiento (id_habitacion, estado);

-- No se crea índice para pago.metodo_pago:
-- los datos de prueba son escasos y no justifican mantener otro índice.

-- 3. Actualizar estadísticas
ANALYZE reserva;
ANALYZE solicitud_mantenimiento;
ANALYZE pago;

-- 4. Evaluación después de crear los índices
EXPLAIN ANALYZE
SELECT * FROM reserva WHERE id_huesped = 3;

EXPLAIN ANALYZE
SELECT * FROM solicitud_mantenimiento
WHERE id_habitacion = 3 AND estado = 'P';

EXPLAIN ANALYZE
SELECT * FROM pago WHERE metodo_pago = 'YAPE';

-- 5. Verificar los índices
SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE indexname IN (
    'idx_reserva_id_huesped',
    'idx_mantenimiento_habitacion_estado'
)
ORDER BY tablename, indexname;
