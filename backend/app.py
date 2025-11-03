from pathlib import Path
from datetime import date, timedelta

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from sqlalchemy.orm import Session
from sqlalchemy import func

from .database import Base, engine, SessionLocal
from . import models, schemas

app = FastAPI(title="Sandalias Colima - Sistema de Ventas")

# ---- CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# ---- Evitar cache en HTML ----
@app.middleware("http")
async def no_cache_html(request, call_next):
    resp = await call_next(request)
    if "text/html" in (resp.headers.get("content-type") or ""):
        resp.headers["Cache-Control"] = "no-store"
    return resp

# ---- Crear tablas ----
Base.metadata.create_all(bind=engine)

# ---- Dependencia DB ----
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ================= Helpers =================
def saldo_cliente(db: Session, cliente_id: int) -> float:
    total_notas = db.query(func.coalesce(func.sum(models.Nota.total), 0.0))\
        .filter(models.Nota.cliente_id == cliente_id)\
        .filter(models.Nota.estatus == "ABIERTA").scalar()
    total_pagos = db.query(func.coalesce(func.sum(models.Pago.monto), 0.0))\
        .join(models.Nota, models.Pago.nota_id == models.Nota.id)\
        .filter(models.Nota.cliente_id == cliente_id).scalar()
    return float(total_notas or 0) - float(total_pagos or 0)

def registrar_movimiento(db: Session, producto_id: int, cantidad: float, motivo: str, fecha_str: str):
    prod = db.query(models.Producto).get(producto_id)
    if not prod:
        raise HTTPException(400, f"Producto {producto_id} no existe")
    nuevo_stock = float(prod.stock or 0) + float(cantidad)
    prod.stock = nuevo_stock
    mov = models.MovInventario(
        fecha=fecha_str,
        tipo="ENTRADA" if cantidad >= 0 else "SALIDA",
        motivo=motivo,
        producto_id=producto_id,
        cantidad=cantidad,
        stock_resultante=nuevo_stock
    )
    db.add(mov)

# ================= Clientes =================
@app.get("/api/clientes")
def listar_clientes(db: Session = Depends(get_db)):
    xs = db.query(models.Cliente).order_by(models.Cliente.id.desc()).all()
    return [dict(id=c.id, nombre=c.nombre, limite_credito=c.limite_credito, dias_credito=c.dias_credito, activo=c.activo) for c in xs]

@app.post("/api/clientes")
def crear_cliente(p: schemas.ClienteIn, db: Session = Depends(get_db)):
    c = models.Cliente(**p.dict())
    db.add(c); db.commit(); db.refresh(c)
    return dict(id=c.id, nombre=c.nombre, limite_credito=c.limite_credito, dias_credito=c.dias_credito, activo=c.activo)

@app.put("/api/clientes/{cliente_id}")
def actualizar_cliente(cliente_id: int, p: schemas.ClienteUpdate, db: Session = Depends(get_db)):
    c = db.query(models.Cliente).get(cliente_id)
    if not c: raise HTTPException(404, "Cliente no encontrado")
    for k, v in p.dict(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit(); db.refresh(c)
    return dict(id=c.id, nombre=c.nombre, limite_credito=c.limite_credito, dias_credito=c.dias_credito, activo=c.activo)

@app.delete("/api/clientes/{cliente_id}")
def eliminar_cliente(cliente_id: int, db: Session = Depends(get_db)):
    c = db.query(models.Cliente).get(cliente_id)
    if not c: raise HTTPException(404, "Cliente no encontrado")
    tiene_notas = db.query(models.Nota).filter(models.Nota.cliente_id == cliente_id).first()
    if tiene_notas: raise HTTPException(400, "No se puede eliminar: el cliente tiene notas registradas")
    db.delete(c); db.commit()
    return {"ok": True}

# ================= Productos =================
@app.get("/api/productos")
def listar_productos(search: str = "", db: Session = Depends(get_db)):
    q = db.query(models.Producto)
    if search:
        like = f"%{search}%"
        q = q.filter((models.Producto.nombre.ilike(like)) | (models.Producto.sku.ilike(like)))
    xs = q.order_by(models.Producto.id.desc()).all()
    salida = []
    for p in xs:
        alerta_min = (p.stock_minimo or 0) > 0 and (p.stock or 0) <= (p.stock_minimo or 0)
        salida.append(dict(
            id=p.id, sku=p.sku, nombre=p.nombre, categoria=p.categoria,
            precio_lista=p.precio_lista, costo_unitario=p.costo_unitario,
            unidad=p.unidad, activo=p.activo, stock=p.stock, stock_minimo=p.stock_minimo,
            alerta_minimo=alerta_min
        ))
    return salida

@app.post("/api/productos")
def crear_producto(p: schemas.ProductoIn, db: Session = Depends(get_db)):
    x = models.Producto(**p.dict())
    db.add(x); db.commit(); db.refresh(x)
    return dict(
        id=x.id, sku=x.sku, nombre=x.nombre, categoria=x.categoria,
        precio_lista=x.precio_lista, costo_unitario=x.costo_unitario,
        unidad=x.unidad, activo=x.activo, stock=x.stock, stock_minimo=x.stock_minimo
    )

@app.put("/api/productos/{producto_id}")
def actualizar_producto(producto_id: int, p: schemas.ProductoUpdate, db: Session = Depends(get_db)):
    x = db.query(models.Producto).get(producto_id)
    if not x: raise HTTPException(404, "Producto no encontrado")
    for k, v in p.dict(exclude_unset=True).items():
        setattr(x, k, v)
    db.commit(); db.refresh(x)
    return dict(
        id=x.id, sku=x.sku, nombre=x.nombre, categoria=x.categoria,
        precio_lista=x.precio_lista, costo_unitario=x.costo_unitario,
        unidad=x.unidad, activo=x.activo, stock=x.stock, stock_minimo=x.stock_minimo
    )

@app.delete("/api/productos/{producto_id}")
def eliminar_producto(producto_id: int, db: Session = Depends(get_db)):
    x = db.query(models.Producto).get(producto_id)
    if not x: raise HTTPException(404, "Producto no encontrado")
    usado = db.query(models.NotaDetalle).filter(models.NotaDetalle.producto_id == producto_id).first()
    if usado: raise HTTPException(400, "No se puede eliminar: el producto existe en notas")
    db.delete(x); db.commit()
    return {"ok": True}

# ================= Notas (ventas) =================
@app.get("/api/notas")
def listar_notas(db: Session = Depends(get_db)):
    xs = db.query(models.Nota).order_by(models.Nota.id.desc()).all()
    return [dict(
        id=n.id, folio=n.folio, fecha=n.fecha, cliente_id=n.cliente_id,
        tipo_venta=n.tipo_venta, dias_credito=n.dias_credito,
        fecha_vencimiento=n.fecha_vencimiento,
        subtotal=n.subtotal, descuento_global_pct=n.descuento_global_pct,
        iva_aplicado=n.iva_aplicado, iva_pct=n.iva_pct,
        total=n.total, estatus=n.estatus
    ) for n in xs]

@app.post("/api/notas")
def crear_nota(in_obj: schemas.NotaIn, db: Session = Depends(get_db)):
    cli = db.query(models.Cliente).get(in_obj.cliente_id)
    if not cli: raise HTTPException(400, "El cliente no existe")
    if not in_obj.detalles: raise HTTPException(400, "Agrega al menos un producto")

    # IVA: aceptamos iva_activo o iva_aplicado
    aplicar_iva = in_obj.iva_aplicado if in_obj.iva_aplicado is not None else bool(in_obj.iva_activo)
    iva_pct = float(in_obj.iva_pct or 0.0)

    # Subtotal
    subtotal = 0.0
    detalles_ok = []
    for d in in_obj.detalles:
        prod = db.query(models.Producto).get(d.producto_id)
        if not prod: raise HTTPException(400, f"Producto {d.producto_id} no existe")
        if d.cantidad <= 0: raise HTTPException(400, "Cantidad debe ser > 0")

        precio = float(d.precio_unitario or 0) or float(prod.precio_lista or 0)
        desc_pct = float(d.descuento_pct or 0)
        subtotal += precio * d.cantidad * (1.0 - desc_pct/100.0)
        detalles_ok.append(dict(
            producto_id=prod.id, cantidad=float(d.cantidad),
            precio_unitario=precio, descuento_pct=desc_pct
        ))

    # Descuento global + IVA
    desc_global = float(in_obj.descuento_global_pct or 0.0)
    subtotal_desc = subtotal * (1.0 - desc_global/100.0)
    iva_monto = subtotal_desc * (iva_pct/100.0) if aplicar_iva else 0.0
    total = round(subtotal_desc + iva_monto, 2)

    # Crédito: validar límite
    if in_obj.tipo_venta.upper() == "CREDITO":
        actual = saldo_cliente(db, cli.id)
        futuro = actual + total
        if futuro > float(cli.limite_credito or 0.0):
            raise HTTPException(400, f"Límite de crédito excedido. Saldo actual {actual:.2f}, total nota {total:.2f}, límite {cli.limite_credito:.2f}")

    # Fechas
    f = in_obj.fecha or date.today().isoformat()
    dias = int(in_obj.dias_credito or 0)
    venc = (date.fromisoformat(f) + timedelta(days=dias)).isoformat() if in_obj.tipo_venta.upper()=="CREDITO" else None

    # Crear nota
    nota = models.Nota(
        folio=(in_obj.folio or "").strip(),
        fecha=f,
        cliente_id=cli.id,
        tipo_venta=in_obj.tipo_venta.upper(),
        dias_credito=dias,
        fecha_vencimiento=venc,
        subtotal=round(subtotal, 2),
        descuento_global_pct=desc_global,
        iva_aplicado=aplicar_iva,
        iva_pct=iva_pct,
        total=total,
        estatus="ABIERTA",
    )
    db.add(nota); db.flush()

    # Detalles + Kárdex (salida)
    for d in detalles_ok:
        det = models.NotaDetalle(
            nota_id=nota.id,
            producto_id=d["producto_id"],
            cantidad=d["cantidad"],
            precio_unitario=d["precio_unitario"],
            descuento_pct=d["descuento_pct"]
        )
        db.add(det)
        registrar_movimiento(db, d["producto_id"], -d["cantidad"], f"NOTA:{nota.id}", f)

    db.commit(); db.refresh(nota)
    return dict(
        id=nota.id, folio=nota.folio, fecha=nota.fecha, cliente_id=nota.cliente_id,
        tipo_venta=nota.tipo_venta, dias_credito=nota.dias_credito, fecha_vencimiento=nota.fecha_vencimiento,
        subtotal=nota.subtotal, descuento_global_pct=nota.descuento_global_pct,
        iva_aplicado=nota.iva_aplicado, iva_pct=nota.iva_pct, total=nota.total, estatus=nota.estatus
    )

# ================= Cobranza =================
@app.get("/api/cobranza")
def listar_cobranza(db: Session = Depends(get_db)):
    xs = db.query(models.Nota).order_by(models.Nota.id.desc()).all()
    salida = []
    for n in xs:
        pagos = db.query(func.coalesce(func.sum(models.Pago.monto), 0.0))\
            .filter(models.Pago.nota_id == n.id).scalar()
        saldo = float(n.total or 0) - float(pagos or 0)
        salida.append(dict(
            id=n.id, folio=n.folio, fecha=n.fecha, cliente_id=n.cliente_id,
            total=n.total, saldo=saldo, fecha_vencimiento=n.fecha_vencimiento,
            tipo_venta=n.tipo_venta, estatus=n.estatus
        ))
    return salida

@app.post("/api/pagos")
def registrar_pago(p: schemas.PagoIn, db: Session = Depends(get_db)):
    n = db.query(models.Nota).get(p.nota_id)
    if not n: raise HTTPException(404, "Nota no encontrada")
    pay = models.Pago(fecha=p.fecha, nota_id=p.nota_id, monto=p.monto, metodo=p.metodo)
    db.add(pay); db.commit(); db.refresh(pay)

    pagos = db.query(func.coalesce(func.sum(models.Pago.monto), 0.0))\
        .filter(models.Pago.nota_id == p.nota_id).scalar()
    saldo = float(n.total or 0) - float(pagos or 0)
    if saldo <= 0.0001:
        n.estatus = "CERRADA"
        db.commit()
    return dict(id=pay.id, fecha=pay.fecha, nota_id=pay.nota_id, monto=pay.monto, metodo=pay.metodo)

# ================= Kárdex =================
@app.get("/api/movimientos")
def listar_movimientos(db: Session = Depends(get_db)):
    xs = db.query(models.MovInventario).order_by(models.MovInventario.id.desc()).limit(200).all()
    return [dict(
        id=m.id, fecha=m.fecha, tipo=m.tipo, motivo=m.motivo,
        producto_id=m.producto_id, cantidad=m.cantidad, stock_resultante=m.stock_resultante
    ) for m in xs]

@app.get("/api/kardex/{producto_id}")
def kardex_producto(producto_id: int, db: Session = Depends(get_db)):
    xs = db.query(models.MovInventario)\
        .filter(models.MovInventario.producto_id == producto_id)\
        .order_by(models.MovInventario.id.desc()).all()
    return [dict(
        id=m.id, fecha=m.fecha, tipo=m.tipo, motivo=m.motivo,
        producto_id=m.producto_id, cantidad=m.cantidad, stock_resultante=m.stock_resultante
    ) for m in xs]

# ================= Ticket imprimible =================
@app.get("/nota/{nota_id}")
def ver_ticket(nota_id: int, db: Session = Depends(get_db)):
    n = db.query(models.Nota).get(nota_id)
    if not n: raise HTTPException(404, "Nota no encontrada")
    dets = db.query(models.NotaDetalle).filter(models.NotaDetalle.nota_id == nota_id).all()
    filas = "".join([
        f"<tr><td>{d.producto_id}</td><td>{d.cantidad:.2f}</td><td>${d.precio_unitario:.2f}</td><td>{d.descuento_pct:.0f}%</td></tr>"
        for d in dets
    ])
    iva_txt = f"{'Sí' if n.iva_aplicado else 'No'} ({n.iva_pct:.0f}%)"
    return f"""
<!doctype html>
<html><head>
<meta charset="utf-8"><title>Nota {n.folio or n.id}</title>
<style>
body{{font-family:system-ui,Segoe UI,Arial;margin:24px;}}
h1{{margin:0 0 8px 0;}} table{{width:100%;border-collapse:collapse;margin-top:12px}}
td,th{{border-bottom:1px solid #eee;padding:6px;text-align:left}}
.small{{color:#666;font-size:12px}} .tot{{text-align:right}}
@media print{{button{{display:none}} body{{margin:0}}}}
</style></head><body>
<button onclick="window.print()">Imprimir</button>
<h1>Sandalias Colima</h1>
<div class="small">Folio: <b>{n.folio or n.id}</b> · Fecha: {n.fecha} · Cliente: {n.cliente_id}</div>
<table>
<thead><tr><th>Producto</th><th>Cant</th><th>Precio</th><th>Desc %</th></tr></thead>
<tbody>{filas}</tbody>
</table>
<p class="tot">Subtotal: <b>${n.subtotal:.2f}</b><br>
Desc. global: {n.descuento_global_pct:.0f}%<br>
IVA: {iva_txt}<br>
Total: <b>${n.total:.2f}</b></p>
</body></html>
"""

# ---- Servir frontend (al final) ----
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
