from fastapi import FastAPI
import psycopg
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field
from typing import Literal

app = FastAPI()

database = "resort"
admin = "alejandro"
pswrd = "password"


class DatosReserva(BaseModel):
    id_huesped: int
    id_habitacion: int
    fecha_checkin: date
    fecha_checkout: date
    estado_reserva: str = Field(default="F", min_length=1, max_length=1)
    monto: Decimal
    metodo_pago: str
    estado_pago: Literal["P", "C", "A"] = "C"
    tipo_comprobante: Literal["B", "F"]
    nro_serie: str
    subtotal: Decimal
    impuestos: Decimal

@app.post("/reserva")
def reserva(datos: DatosReserva):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute("""
                WITH reserva AS (
                    INSERT INTO reserva
                        (id_huesped, id_habitacion, fecha_checkin,
                         fecha_checkout, estado)
                    VALUES
                        (%s, %s, %s, %s, %s)
                    RETURNING id_reserva
                ),
                pago AS (
                    INSERT INTO pago (id_reserva, monto, metodo_pago, estado)
                    SELECT id_reserva, %s, %s, %s
                    FROM reserva
                    RETURNING id_pago
                )
                INSERT INTO comprobante_pago
                    (tipo_comprobante, nro_serie, subtotal, impuestos, id_pago)
                SELECT %s, %s, %s, %s, id_pago
                FROM pago
                RETURNING id_comprobante
            """, (
                datos.id_huesped,
                datos.id_habitacion,
                datos.fecha_checkin,
                datos.fecha_checkout,
                datos.estado_reserva,
                datos.monto,
                datos.metodo_pago,
                datos.estado_pago,
                datos.tipo_comprobante,
                datos.nro_serie,
                datos.subtotal,
                datos.impuestos,
            ))
            comprobante = sql.fetchone()[0]

    return {"comprobante": comprobante}
