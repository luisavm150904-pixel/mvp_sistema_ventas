from sqlalchemy import Column, Integer, Float, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

# =========================
# CLIENTE
# =========================
class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)

    limite_credito = Column(Float, default=0.0)
    dias_credito = Column(Integer, default=0)

    # datos opcionales
    rfc = Column(String, nullable=True)
    telefono = Column(String, nullable=True)
    email = Column(String, nullable=True)
    direccion = Column(String, nullable=True)
    colonia = Column(String, nullable=True)
    ciudad = Column(String, nullable=True)
    estado = Column(String, nullable=True)
    cp = Column(String, nullable=True)
    latitud = Column(Float, nullable=True)
    longitud = Column(Float, nullable=True)
    activo = Column(Boolean, default=True)

    notas = relationship("Nota", back_populates="cliente")


# =========================
# PRODUCTO
# =========================
class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, nullable=True)
    nombre = Column(String, nullable=False)
    categoria = Column(String, nullable=True)
    precio_lista = Column(Float, default=0.0)
    costo_unitario = Column(Float, default=0.0)
    unidad = Column(String, default="PZA")
    activo = Column(Boolean, default=True)
    stock = Column(Float, default=0.0)
    stock_minimo = Column(Float, default=0.0)  # ALERTA de mínimo

    detalles = relationship("NotaDetalle", back_populates="producto")
    movimientos = relationship("MovInventario", back_populates="producto")


# =========================
# NOTA (venta)
# =========================
class Nota(Base):
    __tablename__ = "notas"
    id = Column(Integer, primary_key=True, index=True)
    folio = Column(String, nullable=True)
    fecha = Column(String, nullable=False)

    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    tipo_venta = Column(String, default="CONTADO")
    dias_credito = Column(Integer, default=0)
    fecha_vencimiento = Column(String, nullable=True)

    subtotal = Column(Float, default=0.0)
    descuento_global_pct = Column(Float, default=0.0)
    iva_aplicado = Column(Boolean, default=False)
    iva_pct = Column(Float, default=16.0)
    total = Column(Float, default=0.0)

    estatus = Column(String, default="ABIERTA")

    cliente = relationship("Cliente", back_populates="notas")
    detalles = relationship("NotaDetalle", back_populates="nota", cascade="all, delete-orphan")
    pagos = relationship("Pago", back_populates="nota", cascade="all, delete-orphan")


# =========================
# DETALLE DE NOTA
# =========================
class NotaDetalle(Base):
    __tablename__ = "nota_detalles"
    id = Column(Integer, primary_key=True, index=True)
    nota_id = Column(Integer, ForeignKey("notas.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)

    cantidad = Column(Float, default=0.0)
    precio_unitario = Column(Float, default=0.0)
    descuento_pct = Column(Float, default=0.0)

    nota = relationship("Nota", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles")


# =========================
# PAGO
# =========================
class Pago(Base):
    __tablename__ = "pagos"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(String, nullable=False)

    nota_id = Column(Integer, ForeignKey("notas.id"), nullable=False)
    monto = Column(Float, default=0.0)
    metodo = Column(String, default="EFECTIVO")

    nota = relationship("Nota", back_populates="pagos")


# =========================
# MOVIMIENTOS INVENTARIO (Kárdex)
# =========================
class MovInventario(Base):
    __tablename__ = "movimientos"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(String, nullable=False)
    tipo = Column(String, nullable=False)           # ENTRADA | SALIDA | AJUSTE
    motivo = Column(String, nullable=True)          # NOTA: <id> , COMPRA, AJUSTE, etc.
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad = Column(Float, default=0.0)           # positivo entrada, negativo salida
    stock_resultante = Column(Float, default=0.0)

    producto = relationship("Producto", back_populates="movimientos")
