from pydantic import BaseModel, Field
from typing import List, Optional

# -------- Clientes --------
class ClienteIn(BaseModel):
    nombre: str
    limite_credito: float = 0.0
    dias_credito: int = 0
    activo: bool = True

class ClienteUpdate(BaseModel):
    nombre: Optional[str] = None
    limite_credito: Optional[float] = None
    dias_credito: Optional[int] = None
    activo: Optional[bool] = None

# -------- Productos --------
class ProductoIn(BaseModel):
    sku: Optional[str] = None
    nombre: str
    categoria: Optional[str] = ""
    precio_lista: float = 0.0
    costo_unitario: float = 0.0
    unidad: str = "PZA"
    activo: bool = True
    stock: float = 0.0
    stock_minimo: float = 0.0

class ProductoUpdate(BaseModel):
    sku: Optional[str] = None
    nombre: Optional[str] = None
    categoria: Optional[str] = None
    precio_lista: Optional[float] = None
    costo_unitario: Optional[float] = None
    unidad: Optional[str] = None
    activo: Optional[bool] = None
    stock: Optional[float] = None
    stock_minimo: Optional[float] = None

# -------- Notas --------
class NotaDetalleIn(BaseModel):
    producto_id: int
    cantidad: float
    precio_unitario: float
    descuento_pct: float = 0.0

class NotaIn(BaseModel):
    folio: Optional[str] = None
    fecha: Optional[str] = None
    cliente_id: int
    tipo_venta: str = "CONTADO"      # CONTADO | CREDITO
    dias_credito: int = 0
    descuento_global_pct: float = 0.0
    # Acepta dos nombres desde el frontend por compatibilidad:
    iva_aplicado: Optional[bool] = Field(default=None)
    iva_activo: Optional[bool] = Field(default=None)
    iva_pct: float = 16.0
    detalles: List[NotaDetalleIn]

# -------- Pagos --------
class PagoIn(BaseModel):
    fecha: str
    nota_id: int
    monto: float
    metodo: str = "EFECTIVO"

# -------- Movimientos (entrada opcional para futuros usos) --------
class MovimientoIn(BaseModel):
    fecha: str
    tipo: str              # ENTRADA / SALIDA / AJUSTE
    motivo: str
    producto_id: int
    cantidad: float