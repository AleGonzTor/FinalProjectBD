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

class DatosHuesped(BaseModel):
    nombre: str = Field(min_length=1, max_length=20)
    apellido: str = Field(min_length=1, max_length=20)
    tpo_documento: Literal["D", "P", "E"]
    nro_documento: str = Field(min_length=1, max_length=10)
    telefono: str = Field(min_length=1, max_length=20)
    email: str = Field(min_length=1, max_length=50)

class DatosEmpleado(BaseModel):
    nombre: str = Field(min_length=1, max_length=20)
    apellido: str = Field(min_length=1, max_length=20)
    email: str = Field(min_length=1, max_length=50)
    telefono: str = Field(min_length=1, max_length=20)
    telefono_trabajo: str | None = Field(default=None, max_length=20)
    fecha_nacimiento: date
    id_departamento: int

@app.post("/huesped")
def crear_huesped(datos: DatosHuesped):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute(
                """INSERT INTO huesped
                   (nombre, apellido, tpo_documento, nro_documento, telefono, email)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   RETURNING id_huesped""",
                (datos.nombre, datos.apellido, datos.tpo_documento, datos.nro_documento,
                 datos.telefono, datos.email),
            )
            id_huesped = sql.fetchone()[0]
    return {"id_huesped": id_huesped}

@app.post("/empleado")
def crear_empleado(datos: DatosEmpleado):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute(
                """INSERT INTO empleado
                   (nombre, apellido, email, telefono, telefono_trabajo,
                    fecha_nacimiento, id_departamento)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   RETURNING id_empleado""",
                (datos.nombre, datos.apellido, datos.email, datos.telefono,
                 datos.telefono_trabajo, datos.fecha_nacimiento, datos.id_departamento),
            )
            id_empleado = sql.fetchone()[0]
    return {"id_empleado": id_empleado}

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
