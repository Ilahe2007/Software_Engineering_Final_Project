"""University data import providers and adapters (Part C)."""
from .adapters import CsvActivityAdapter, JsonActivityAdapter, get_adapter
from .provider import UniversityDataProvider
from .schema import ImportedActivity, ImportRowError, ParseResult

__all__ = [
    "CsvActivityAdapter",
    "ImportRowError",
    "ImportedActivity",
    "JsonActivityAdapter",
    "ParseResult",
    "UniversityDataProvider",
    "get_adapter",
]
