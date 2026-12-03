import pytest

from benchmark_schedule import CASES, build_dataset, main


def test_dataset_is_seeded_and_contains_room_blocks():
    activities, rooms, blocked = dataset = build_dataset(100, 20, seed=42)

    assert dataset == build_dataset(100, 20, seed=42)
    assert dataset != build_dataset(100, 20, seed=43)
    assert len({activity.id for activity in activities}) == 100
    assert len({room.id for room in rooms}) == 20
    assert set(blocked) <= {room.id for room in rooms}
    assert blocked


def test_benchmark_reports_each_case(capsys):
    main(["--seed", "42", "--repeats", "1"])

    header, columns, *rows = capsys.readouterr().out.splitlines()
    assert "seed=42" in header
    assert "Median (s)" in columns
    assert len(rows) == len(CASES)
    for row, (activity_count, room_count) in zip(rows, CASES, strict=True):
        activities, rooms, assigned, unassigned, median, slowest, target = row.split()
        assert (int(activities), int(rooms)) == (activity_count, room_count)
        assert int(assigned) + int(unassigned) == activity_count
        assert float(median) == float(slowest) >= 0
        assert target in {"met", "missed"}


def test_benchmark_rejects_zero_runs(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--repeats", "0"])

    assert error.value.code == 2
    assert "--repeats must be at least 1" in capsys.readouterr().err
