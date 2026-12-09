"""Abstract interface for external university timetable data providers.

Design pattern: Adapter target interface. Every concrete data source (CSV, JSON,
or a future live university database connector) implements UniversityDataProvider
so the sync service never depends on a specific file format or vendor schema.
"""
from abc import ABC, abstractmethod

from .schema import ParseResult


class UniversityDataProvider(ABC):
    """Contract for loading academic activities from an external source."""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Short source tag stored on imported activities (e.g. 'csv', 'json')."""

    @abstractmethod
    def load(self) -> ParseResult:
        """Read and normalize records into ImportedActivity items and row errors."""
