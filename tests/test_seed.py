import pytest

from app.errors import ValidationError
from app.imports import CsvActivityAdapter, JsonActivityAdapter
from app.repositories import ActivityRepository, RoomRepository
from app.ScheduleEngine.service import ScheduleService
from app.seed import SAMPLE_CSV_PATH, SAMPLE_JSON_PATH, seed_sample_data


def test_sample_data_files_parse_cleanly_with_unique_external_ids():
    csv_result = CsvActivityAdapter.from_file(SAMPLE_CSV_PATH).load()
    json_result = JsonActivityAdapter.from_file(SAMPLE_JSON_PATH).load()

    assert csv_result.errors == []
    assert json_result.errors == []
    assert len(csv_result.activities) == 12
    assert len(json_result.activities) == 6

    all_ids = [item.external_id for item in csv_result.activities + json_result.activities]
    assert len(all_ids) == len(set(all_ids))


def test_seed_sample_data_is_idempotent_and_schedulable(app):
    first = seed_sample_data()
    assert first.to_dict() == {
        "room_types_created": 4,
        "equipment_created": 5,
        "rooms_created": 10,
        "activities_created": 18,
        "activities_updated": 0,
        "activities_failed": 0,
    }

    assert len(RoomRepository().list_rooms()) == 10
    assert ActivityRepository().count() == 18

    # Re-running updates activities in place and creates zero duplicate rooms or types.
    second = seed_sample_data()
    assert second.to_dict() == {
        "room_types_created": 0,
        "equipment_created": 0,
        "rooms_created": 0,
        "activities_created": 0,
        "activities_updated": 18,
        "activities_failed": 0,
    }
    assert len(RoomRepository().list_rooms()) == 10
    assert ActivityRepository().count() == 18

    # Every seeded activity fits the seeded rooms without conflicts.
    draft = ScheduleService().generate()
    assert len(draft["assignments"]) == 18
    assert not draft["conflicts"]


def test_seed_sample_data_supports_individual_sources_and_custom_files(app, tmp_path):
    csv_only = seed_sample_data(source="csv")
    assert csv_only.activities_created == 12
    assert ActivityRepository().count() == 12

    json_only = seed_sample_data(source="json")
    assert json_only.activities_created == 6
    assert ActivityRepository().count() == 18

    custom_csv = tmp_path / "extra.csv"
    custom_csv.write_text(
        "external_id,title,kind,expected_attendance,start_time,end_time\n"
        "CUSTOM-1,Guest Seminar,lecture,40,2027-02-22T10:00,2027-02-22T11:30\n",
        encoding="utf-8",
    )
    custom_summary = seed_sample_data(file_path=custom_csv)
    assert custom_summary.activities_created == 1
    assert ActivityRepository().get_by_external_id("CUSTOM-1") is not None

    custom_json = tmp_path / "extra.json"
    custom_json.write_text(
        '{"activities": [{"external_id": "CUSTOM-2", "title": "Defense Prep", '
        '"expected_attendance": 20, "start_time": "2027-02-22T14:00", '
        '"end_time": "2027-02-22T15:00"}]}',
        encoding="utf-8",
    )
    assert seed_sample_data(file_path=custom_json).activities_created == 1


def test_seed_sample_data_rejects_invalid_source_or_extension(app, tmp_path):
    with pytest.raises(ValidationError):
        seed_sample_data(source="xml")

    bad_file = tmp_path / "activities.txt"
    bad_file.write_text("hello", encoding="utf-8")
    with pytest.raises(ValidationError):
        seed_sample_data(file_path=bad_file)


def test_seed_data_cli_command(app, tmp_path):
    runner = app.test_cli_runner()

    result = runner.invoke(args=["seed-data"])
    assert result.exit_code == 0
    assert "rooms=+10" in result.output
    assert "created=18" in result.output

    rerun = runner.invoke(args=["seed-data", "--source", "csv"])
    assert rerun.exit_code == 0
    assert "rooms=+0" in rerun.output
    assert "updated=12" in rerun.output

    bad_file = tmp_path / "bad.xml"
    bad_file.write_text("<xml/>", encoding="utf-8")
    failed = runner.invoke(args=["seed-data", "--file", str(bad_file)])
    assert failed.exit_code != 0
    assert ".csv or .json" in failed.output
