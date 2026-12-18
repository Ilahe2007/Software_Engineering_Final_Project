import pytest

from benchmark_availability import CASES, build_dataset, main


def test_dataset_is_seeded():
    dataset = build_dataset(10, 300, 200, seed=42)
    assert dataset == build_dataset(10, 300, 200, seed=42)
    assert dataset != build_dataset(10, 300, 200, seed=43)
    rooms, activities, bookings = dataset
    assert len(rooms) == 10 and len(activities) == 300 and len(bookings) == 200
    assert all(0 <= room_index < 10 and start < end for room_index, start, end in activities + bookings)


def test_benchmark_reports_both_forms_for_each_case(capsys):
    main(["--seed", "42", "--requests", "3"])

    header, columns, *rows = capsys.readouterr().out.splitlines()
    assert "seed=42" in header and "in-memory SQLite" in header
    assert "Median (ms)" in columns
    assert len(rows) == 2 * len(CASES)
    pairs = zip(rows[::2], rows[1::2], strict=True)
    for pair, (room_count, activity_count, booking_count) in zip(pairs, CASES, strict=True):
        for row, expected_form in zip(pair, ("day", "window"), strict=True):
            rooms, activities, bookings, form, median, p95, slowest, target = row.split()
            assert (int(rooms), int(activities), int(bookings)) == (room_count, activity_count, booking_count)
            assert form == expected_form
            assert 0 <= float(median) <= float(slowest)
            assert target in {"met", "missed"}


def test_benchmark_rejects_zero_requests(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--requests", "0"])
    assert error.value.code == 2
    assert "--requests must be at least 1" in capsys.readouterr().err
