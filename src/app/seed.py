"""Idempotent sample data seeding for UFAZ rooms and academic activities."""
from dataclasses import dataclass
from pathlib import Path

from .errors import ValidationError
from .imports import CsvActivityAdapter, JsonActivityAdapter, SyncService
from .models import Room
from .repositories import ActivityRepository, RoomRepository

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SAMPLE_CSV_PATH = DATA_DIR / "sample_activities.csv"
SAMPLE_JSON_PATH = DATA_DIR / "sample_activities.json"

SAMPLE_ROOM_TYPES = (
    ("lecture_hall", "Amphitheater or large hall for cohort lectures and exams"),
    ("classroom", "Standard seminar and tutorial classroom"),
    ("lab", "Computer or scientific laboratory"),
    ("meeting_room", "Faculty and committee meeting room"),
)

SAMPLE_EQUIPMENT = (
    "projector",
    "computers",
    "whiteboard",
    "microphone",
    "lab_benches",
)

SAMPLE_ROOMS = (
    {
        "code": "AMP-101",
        "name": "Main Amphitheater",
        "building": "Main",
        "floor": 1,
        "capacity": 200,
        "room_type": "lecture_hall",
        "equipment": ("projector", "microphone", "whiteboard"),
    },
    {
        "code": "AMP-102",
        "name": "Amphitheater Nizami",
        "building": "Main",
        "floor": 1,
        "capacity": 120,
        "room_type": "lecture_hall",
        "equipment": ("projector", "microphone", "whiteboard"),
    },
    {
        "code": "M-201",
        "name": "CS Lecture Hall",
        "building": "Main",
        "floor": 2,
        "capacity": 70,
        "room_type": "lecture_hall",
        "equipment": ("projector", "whiteboard"),
    },
    {
        "code": "M-202",
        "name": "Engineering Lecture Hall",
        "building": "Main",
        "floor": 2,
        "capacity": 50,
        "room_type": "lecture_hall",
        "equipment": ("projector", "whiteboard"),
    },
    {
        "code": "M-301",
        "name": "Seminar Room 301",
        "building": "Main",
        "floor": 3,
        "capacity": 35,
        "room_type": "classroom",
        "equipment": ("projector", "whiteboard"),
    },
    {
        "code": "M-302",
        "name": "Seminar Room 302",
        "building": "Main",
        "floor": 3,
        "capacity": 35,
        "room_type": "classroom",
        "equipment": ("projector", "whiteboard"),
    },
    {
        "code": "L-101",
        "name": "Computer Lab 1",
        "building": "Lab",
        "floor": 1,
        "capacity": 35,
        "room_type": "lab",
        "equipment": ("computers", "projector", "whiteboard"),
    },
    {
        "code": "L-102",
        "name": "Computer Lab 2",
        "building": "Lab",
        "floor": 1,
        "capacity": 35,
        "room_type": "lab",
        "equipment": ("computers", "projector"),
    },
    {
        "code": "L-201",
        "name": "Chemistry and Process Lab",
        "building": "Lab",
        "floor": 2,
        "capacity": 35,
        "room_type": "lab",
        "equipment": ("lab_benches", "projector", "whiteboard"),
    },
    {
        "code": "M-401",
        "name": "Faculty Conference Room",
        "building": "Main",
        "floor": 4,
        "capacity": 20,
        "room_type": "meeting_room",
        "equipment": ("projector", "whiteboard"),
    },
)


@dataclass(frozen=True)
class SeedSummary:
    """Counts produced by a sample-data seeding run."""

    room_types_created: int
    equipment_created: int
    rooms_created: int
    activities_created: int
    activities_updated: int
    activities_failed: int

    def to_dict(self):
        return {
            "room_types_created": self.room_types_created,
            "equipment_created": self.equipment_created,
            "rooms_created": self.rooms_created,
            "activities_created": self.activities_created,
            "activities_updated": self.activities_updated,
            "activities_failed": self.activities_failed,
        }


def seed_catalog(room_repo=None):
    """Idempotently create sample room types, equipment, and rooms."""
    repo = room_repo or RoomRepository()
    room_types_created = 0
    equipment_created = 0
    rooms_created = 0

    room_types = {}
    for name, description in SAMPLE_ROOM_TYPES:
        existing = repo.get_room_type_by_name(name)
        if existing is None:
            existing = repo.add_room_type(name, description=description)
            room_types_created += 1
        room_types[name] = existing

    existing_equipment = {eq.name: eq for eq in repo.list_equipment()}
    for name in SAMPLE_EQUIPMENT:
        if name not in existing_equipment:
            existing_equipment[name] = repo.add_equipment(name)
            equipment_created += 1

    for spec in SAMPLE_ROOMS:
        if repo.get_by_code(spec["code"]) is not None:
            continue
        room = Room(
            code=spec["code"],
            name=spec["name"],
            building=spec["building"],
            floor=spec["floor"],
            capacity=spec["capacity"],
            room_type_id=room_types[spec["room_type"]].id,
            is_active=True,
        )
        room.equipment = [existing_equipment[name] for name in spec["equipment"]]
        repo.add(room)
        rooms_created += 1

    return room_types_created, equipment_created, rooms_created


def _providers_for(source, file_path):
    if file_path is not None:
        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return [CsvActivityAdapter.from_file(path)]
        if suffix == ".json":
            return [JsonActivityAdapter.from_file(path)]
        raise ValidationError({"file": "must have a .csv or .json extension"})

    if source == "csv":
        return [CsvActivityAdapter.from_file(SAMPLE_CSV_PATH)]
    if source == "json":
        return [JsonActivityAdapter.from_file(SAMPLE_JSON_PATH)]
    if source == "both":
        return [
            CsvActivityAdapter.from_file(SAMPLE_CSV_PATH),
            JsonActivityAdapter.from_file(SAMPLE_JSON_PATH),
        ]
    raise ValidationError({"source": "must be 'csv', 'json', or 'both'"})


def seed_sample_data(*, source="both", file_path=None, room_repo=None, activity_repo=None):
    """Populate the database with sample UFAZ rooms and activities."""
    providers = _providers_for(source, file_path)

    rooms = room_repo or RoomRepository()
    activities = activity_repo or ActivityRepository()
    rt_created, eq_created, rooms_created = seed_catalog(rooms)

    sync_service = SyncService(activity_repo=activities, room_repo=rooms)
    created = 0
    updated = 0
    failed = 0
    for provider in providers:
        result = sync_service.sync(provider)
        created += result.created
        updated += result.updated
        failed += result.failed

    return SeedSummary(
        room_types_created=rt_created,
        equipment_created=eq_created,
        rooms_created=rooms_created,
        activities_created=created,
        activities_updated=updated,
        activities_failed=failed,
    )
