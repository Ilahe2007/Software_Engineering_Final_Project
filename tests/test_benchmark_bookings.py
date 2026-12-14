import pytest

from benchmark_bookings import CASES, build_dataset, main


def test_dataset_is_seeded():
    dataset = build_dataset(10, 200, seed=42)
    assert dataset == build_dataset(10, 200, seed=42)
    assert dataset != build_dataset(10, 200, seed=43)
    rooms, bookings = dataset
    assert len(rooms) == 10 and len(bookings) == 200
    assert all(0 <= room_index < 10 and start < end for room_index, start, end in bookings)


def test_benchmark_reports_each_case(capsys):
    main(["--seed", "42", "--requests", "3"])

    header, columns, *rows = capsys.readouterr().out.splitlines()
    assert "seed=42" in header and "in-memory SQLite" in header
    assert "Median (ms)" in columns
    assert len(rows) == len(CASES)
    for row, (room_count, booking_count) in zip(rows, CASES, strict=True):
        rooms, existing, confirmed, rejected, median, p95, slowest, target = row.split()
        assert (int(rooms), int(existing)) == (room_count, booking_count)
        assert int(confirmed) + int(rejected) == 3
        assert 0 <= float(median) <= float(slowest)
        assert target in {"met", "missed"}


def test_benchmark_rejects_zero_requests(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--requests", "0"])
    assert error.value.code == 2
    assert "--requests must be at least 1" in capsys.readouterr().err
