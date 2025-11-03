from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# --- CONFIGURACIÓN DE LA BASE DE DATOS ---
# Guarda la base en la carpeta backend con el nombre ventas.db
SQLALCHEMY_DATABASE_URL = "sqlite:///./ventas.db"

# Si prefieres guardarla en una subcarpeta, crea primero la carpeta "data" y cambia a:
# SQLALCHEMY_DATABASE_URL = "sqlite:///./data/ventas.db"

# --- CONEXIÓN A SQLITE ---
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Necesario para usar SQLite con FastAPI
)

# --- SESIÓN ---
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# --- BASE DE MODELOS ---
Base = declarative_base()