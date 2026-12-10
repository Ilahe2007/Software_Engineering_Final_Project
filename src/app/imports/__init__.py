"""University data import providers, adapters, sync service and routes (Part C)."""
from .adapters import CsvActivityAdapter, JsonActivityAdapter, get_adapter
from .provider import UniversityDataProvider
from .routes import bp
from .schema import ImportedActivity, ImportRowError, ParseResult
from .service import SyncResult, SyncService

__all__ = [
    "CsvActivityAdapter",
    "ImportRowError",
    "ImportedActivity",
    "JsonActivityAdapter",
    "ParseResult",
    "SyncResult",
    "SyncService",
    "UniversityDataProvider",
    "bp",
    "get_adapter",
]
