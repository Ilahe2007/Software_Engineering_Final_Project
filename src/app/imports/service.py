"""Idempotent synchronization service for external university timetable data."""
from dataclasses import dataclass

from ..repositories import ActivityRepository, RoomRepository
from .provider import UniversityDataProvider
from .schema import ImportRowError


@dataclass(frozen=True)
class SyncResult:
    """Summary returned after synchronizing activities from a data provider."""

    source: str
    created: int
    updated: int
    failed: int
    errors: list[ImportRowError]

    def to_dict(self):
        return {
            "source": self.source,
            "counts": {
                "created": self.created,
                "updated": self.updated,
                "failed": self.failed,
            },
            "errors": [err.to_dict() for err in self.errors],
        }


class SyncService:
    """Synchronizes normalized activities from any UniversityDataProvider."""

    def __init__(self, activity_repo=None, room_repo=None):
        self._activities = activity_repo or ActivityRepository()
        self._rooms = room_repo or RoomRepository()

    def sync(self, provider: UniversityDataProvider) -> SyncResult:
        parsed = provider.load()

        room_types = {rt.name.lower(): rt for rt in self._rooms.list_room_types()}
        equipment_map = {eq.name.lower(): eq for eq in self._rooms.list_equipment()}

        errors = list(parsed.errors)
        created = 0
        updated = 0

        try:
            for item in parsed.activities:
                row_errors = {}

                room_type_id = None
                if item.required_room_type:
                    room_type = room_types.get(item.required_room_type)
                    if room_type is None:
                        row_errors["required_room_type"] = (
                            f"unknown room type '{item.required_room_type}'"
                        )
                    else:
                        room_type_id = room_type.id

                resolved_equipment = []
                if item.required_equipment:
                    missing = [
                        name for name in item.required_equipment if name not in equipment_map
                    ]
                    if missing:
                        row_errors["required_equipment"] = (
                            f"unknown equipment: {', '.join(missing)}"
                        )
                    else:
                        resolved_equipment = [
                            equipment_map[name] for name in item.required_equipment
                        ]

                if row_errors:
                    errors.append(
                        ImportRowError(
                            row_number=item.row_number,
                            external_id=item.external_id,
                            errors=row_errors,
                        )
                    )
                    continue

                fields = item.to_repository_fields()
                fields.pop("external_id")
                fields["required_room_type_id"] = room_type_id

                _, was_created = self._activities.upsert_by_external_id(
                    item.external_id,
                    fields,
                    required_equipment=resolved_equipment,
                    commit=False,
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

            self._activities.save()
        except Exception:
            self._activities.rollback()
            raise

        errors.sort(key=lambda err: (err.row_number, err.external_id or ""))
        return SyncResult(
            source=provider.source_name,
            created=created,
            updated=updated,
            failed=len(errors),
            errors=errors,
        )
