BEGIN;

INSERT INTO reserva (
    id_huesped,
    id_habitacion,
    fecha_checkin,
    fecha_checkout,
    estado
)
VALUES (
    3,
    3,
    DATE '2027-04-10',
    DATE '2027-04-12',
    'F'
);

INSERT INTO pago (
    id_reserva,
    monto,
    metodo_pago,
    estado
)
VALUES (
    currval('reserva_id_reserva_seq'),
    300.00, -- -300 para un caso de error
    'YAPE',
    'C'
);

INSERT INTO comprobante_pago (
    tipo_comprobante,
    nro_serie,
    subtotal,
    impuestos,
    id_pago
)
VALUES (
    'B',
    'TX-0000001',
    254.24,
    45.76,
    currval('pago_id_pago_seq')
);

COMMIT;
--ROLLBACK; -- en caso de querer deshacer los cambios. 