from app.database.connection import (
    Base,
    engine,
    SessionLocal,
)

# registra listeners de segurança (RLS)
from app.database import rls