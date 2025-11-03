from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from .database import Base, engine, SessionLocal
from . import models, schemas

app = FastAPI(title="Sistema Ventas MVP")

# CORS (para frontend local)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB init
Base.metadata.create_all(bind=engine)

# ✅ Servir frontend (carpeta frontend)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- Clientes ----------
@app.post("/api/clientes", response_model=schemas.ClienteOut)
def crear_cliente(in_obj: schemas.ClienteIn):
    with SessionLocal() as db:
        c = models.Cliente(**in_obj.dict())
        db.add(c); db.commit(); db.refresh(c)
        return c

@app.get("/api/clientes", response_model=list[schemas.ClienteOut])
def listar_clientes():
    with SessionLocal() as db:
        return db.scalars(select(models.Cliente).order_by(models.Cliente.nombre)).all()

# ---------- Productos ----------
@app.post("/api/productos", response_model=schemas.ProductoOut)
def crear_producto(in_obj: schemas.ProductoIn):
    with SessionLocal() as db:
        p = models.Producto(**in_obj.dict())
        db.add(p); db.commit(); db.refresh(p)
        return p

@app.get("/api/productos", response_model=list[schemas.ProductoOut])
def listar_productos():
    with SessionLocal() as db:
        return db.scalars(select(models.Producto).order_by(models.Producto.nombre)).all()

# ---------- Vendedores ----------
@app.post("/api/vendedores", response_model=schemas.VendedorOut)
def crear_vendedor(in_obj: schemas.VendedorIn):
    with SessionLocal() as db:
        v = models.Vendedor(**in_obj.dict())
        db.add(v); db.commit(); db.refresh(v)
        return v

@app.get("/api/vendedores", response_model=list[schemas.VendedorOut])
def listar_vendedores():
    with SessionLocal() as db:
        return db.scalars(select(models.Vendedor).order_by(models.Vendedor.nombre)).all()

# ---------- Rutas ----------
@app.post("/api/rutas", response_model=schemas.RutaOut)
def crear_ruta(in_obj: schemas.RutaIn):
    with SessionLocal() as db:
        r = models.Ruta(**in_obj.dict())
        db.add(r); db.commit(); db.refresh(r)
        return r

@app.get("/api/rutas", response_model=list[schemas.RutaOut])
def listar_rutas():
    with SessionLocal() as db:
        return db.scalars(select(models.Ruta).order_by(models.Ruta.nombre)).all()

@app.post("/api/ruta-paradas", response_model=schemas.RutaParadaOut)
def crear_parada(in_obj: schemas.RutaParadaIn):
    with SessionLocal() as db:
        rp = models.RutaParada(**in_obj.dict())
        db.add(rp); db.commit(); db.refresh(rp)
        return rp

@app.get("/api/ruta-paradas/{ruta_id}", response_model=list[schemas.RutaParadaOut])
def listar_paradas(ruta_id: int):
    with SessionLocal() as db:
        return db.scalars(select(models.RutaParada).where(models.RutaParada.ruta_id==ruta_id).order_by(models.RutaParada.orden)).all()

# ---------- Notas de venta ----------
@app.post("/api/notas", response_model=schemas.NotaOut)
def crear_nota(in_obj: schemas.NotaIn):
    data = in_obj.dict()
    detalles = data.pop("detalles", [])
    with SessionLocal() as db:
        # Calcular totales y afectar inventario
        subtotal = 0.0
        for i, d in enumerate(detalles, start=1):
            linea = (d["precio_unitario"] * d["cantidad"]) * (1 - d.get("descuento_pct", 0)/100.0)
            subtotal += linea
            # bajar stock
            prod = db.get(models.Producto, d["producto_id"])
            if not prod:
                raise HTTPException(400, f"Producto {d['producto_id']} no existe")
            if prod.stock is not None and prod.stock < d["cantidad"]:
                # permitir negativo? por simplicidad, sí
                pass
            prod.stock = (prod.stock or 0) - d["cantidad"]
        iva = round(subtotal * 0.16, 2)
        total = round(subtotal + iva, 2)

        nota = models.NotaVenta(**data, subtotal=subtotal, iva=iva, total=total, estatus="ABIERTA")
        db.add(nota); db.commit(); db.refresh(nota)

        # guardar detalles
        for i, d in enumerate(detalles, start=1):
            linea = (d["precio_unitario"] * d["cantidad"]) * (1 - d.get("descuento_pct", 0)/100.0)
            det = models.NotaDetalle(nota_id=nota.id, renglon=i, subtotal=linea, **d)
            db.add(det)
        db.commit(); db.refresh(nota)
        return nota

@app.get("/api/notas", response_model=list[schemas.NotaOut])
def listar_notas():
    with SessionLocal() as db:
        return db.scalars(select(models.NotaVenta).order_by(models.NotaVenta.fecha.desc())).all()

# ---------- Pagos y saldos ----------
@app.post("/api/pagos", response_model=schemas.PagoOut)
def crear_pago(in_obj: schemas.PagoIn):
    with SessionLocal() as db:
        nota = db.get(models.NotaVenta, in_obj.nota_id)
        if not nota:
            raise HTTPException(404, "Nota no encontrada")
        pago = models.Pago(**in_obj.dict())
        db.add(pago); db.commit(); db.refresh(pago)
        # cerrar nota si saldo = 0
        saldo = get_saldo(db, nota.id)
        if saldo <= 0.001:
            nota.estatus = "CERRADA"
            db.commit()
        return pago

def get_saldo(db: Session, nota_id: int) -> float:
    nota = db.get(models.NotaVenta, nota_id)
    if not nota: raise HTTPException(404, "Nota no encontrada")
    total_pagos = db.scalar(select(func.coalesce(func.sum(models.Pago.monto), 0)).where(models.Pago.nota_id==nota_id))
    return float(nota.total - (total_pagos or 0))

@app.get("/api/notas/{nota_id}/saldo")
def saldo_nota(nota_id: int):
    with SessionLocal() as db:
        return {"nota_id": nota_id, "saldo": get_saldo(db, nota_id)}

@app.get("/api/cobranza")
def cobranza():
    # lista notas con saldo > 0
    with SessionLocal() as db:
        notas = db.scalars(select(models.NotaVenta)).all()
        out = []
        for n in notas:
            total_pagos = db.scalar(select(func.coalesce(func.sum(models.Pago.monto), 0)).where(models.Pago.nota_id==n.id)) or 0
            saldo = float(n.total - total_pagos)
            if saldo > 0:
                out.append({"id": n.id, "folio": n.folio, "fecha": n.fecha, "cliente_id": n.cliente_id, "total": n.total, "saldo": saldo})
        return out
