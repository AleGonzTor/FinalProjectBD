import csv
import io
from fastapi import FastAPI, HTTPException
import psycopg
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.responses import StreamingResponse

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

class DatosSolicitudMantenimiento(BaseModel):
    falla_descripcion: str = Field(min_length=1, max_length=255)
    id_habitacion: int
    id_empleado_responsable: int
    id_empleado_reporta: int | None = None
    id_insumo: int | None = None
    observaciones: str | None = Field(default=None, max_length=255)


def exportar_csv(consulta: str, nombre_archivo: str):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute(consulta)
            encabezados = [columna.name for columna in sql.description]
            filas = sql.fetchall()

    archivo = io.StringIO()
    archivo.write("\ufeff")  # Facilita que Excel reconozca el texto UTF-8.
    escritor = csv.writer(archivo)
    escritor.writerow(encabezados)
    escritor.writerows(filas)
    archivo.seek(0)
    return StreamingResponse(
        iter([archivo.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={nombre_archivo}"},
    )


@app.get("/reporte/ingresos.csv")
def reporte_ingresos_csv():
    consulta = """SELECT metodo_pago,
        COUNT(*) FILTER (WHERE estado = 'C') AS pagos_cobrados,
        COALESCE(SUM(monto) FILTER (WHERE estado = 'C'), 0) AS total_cobrado,
        COALESCE(SUM(monto) FILTER (WHERE estado = 'P'), 0) AS total_pendiente
        FROM pago
        GROUP BY metodo_pago
        HAVING COALESCE(SUM(monto) FILTER (WHERE estado = 'C'), 0) > 0
        ORDER BY total_cobrado DESC"""
    return exportar_csv(consulta, "ingresos_por_metodo.csv")


@app.get("/reporte/mantenimiento.csv")
def reporte_mantenimiento_csv():
    consulta = """SELECT e.id_empleado,
        e.nombre || ' ' || e.apellido AS empleado,
        COUNT(*) FILTER (WHERE ot.fecha_fin IS NULL) AS ordenes_abiertas,
        COUNT(*) AS total_ordenes
        FROM orden_trabajo ot
        JOIN empleado e ON e.id_empleado = ot.id_empleado_responsable
        GROUP BY e.id_empleado, e.nombre, e.apellido
        HAVING COUNT(*) FILTER (WHERE ot.fecha_fin IS NULL) > 0
        ORDER BY ordenes_abiertas DESC"""
    return exportar_csv(consulta, "mantenimiento_pendiente_por_empleado.csv")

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

@app.post("/solicitudes-mantenimiento")
def crear_solicitud_mantenimiento(datos: DatosSolicitudMantenimiento):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute(
                "SELECT id_habitacion FROM habitacion WHERE id_habitacion = %s FOR UPDATE",
                (datos.id_habitacion,),
            )
            if sql.fetchone() is None:
                raise HTTPException(status_code=404, detail="No se encontró la habitación")

            sql.execute(
                """INSERT INTO solicitud_mantenimiento
                   (falla_descripcion, estado, id_habitacion, id_empleado_reporta)
                   VALUES (%s, 'E', %s, %s) RETURNING id_solicitud""",
                (datos.falla_descripcion, datos.id_habitacion, datos.id_empleado_reporta),
            )
            id_solicitud = sql.fetchone()[0]

            sql.execute(
                """INSERT INTO orden_trabajo
                   (fecha_inicio, observaciones, id_solicitud, id_empleado_responsable, id_insumo)
                   VALUES (CURRENT_DATE, %s, %s, %s, %s) RETURNING id_orden""",
                (datos.observaciones, id_solicitud, datos.id_empleado_responsable, datos.id_insumo),
            )
            id_orden = sql.fetchone()[0]
            sql.execute(
                "UPDATE habitacion SET estado = 'M' WHERE id_habitacion = %s",
                (datos.id_habitacion,),
            )

    return {"id_solicitud": id_solicitud, "id_orden": id_orden, "estado_habitacion": "M"}

@app.put("/solicitudes-mantenimiento/{id_solicitud}/cerrar")
def cerrar_solicitud_mantenimiento(id_solicitud: int):
    with psycopg.connect(dbname=database, user=admin, password=pswrd, host="localhost") as db:
        with db.cursor() as sql:
            sql.execute(
                "SELECT id_habitacion, estado FROM solicitud_mantenimiento WHERE id_solicitud = %s FOR UPDATE",
                (id_solicitud,),
            )
            solicitud = sql.fetchone()
            if solicitud is None:
                raise HTTPException(status_code=404, detail="La solicitud no existe.")
            if solicitud[1] == "R":
                raise HTTPException(status_code=409, detail="La solicitud ya fue atendida.")

            sql.execute(
                """UPDATE orden_trabajo SET fecha_fin = CURRENT_TIMESTAMP
                   WHERE id_solicitud = %s AND fecha_fin IS NULL""",
                (id_solicitud,),
            )
            ordenes_cerradas = sql.rowcount
            if ordenes_cerradas == 0:
                raise HTTPException(status_code=409, detail="La solicitud no está abierta.")

            sql.execute(
                "UPDATE solicitud_mantenimiento SET estado = 'R' WHERE id_solicitud = %s",
                (id_solicitud,),
            )
            sql.execute(
                "UPDATE habitacion SET estado = 'D' WHERE id_habitacion = %s",
                (solicitud[0],),
            )

    return {"mensaje": "Solicitud cerrada", "ordenes_cerradas": ordenes_cerradas, "estado_habitacion": "D"}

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
