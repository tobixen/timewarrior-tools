"""Tests for diary.py."""

import datetime
import importlib
import io
import json
from unittest import mock

from dateutil import tz

diary = importlib.import_module("diary")

DATEFORMAT = "%Y%m%dT%H%M%SZ"


def local_midnight_utc(year, month, day):
    """Local midnight of the given date, as a timewarrior UTC timestamp."""
    local = datetime.datetime(year, month, day, tzinfo=tz.tzlocal())
    return local.astimezone(tz.tzutc()).strftime(DATEFORMAT)


def run_update_diary(start, end, intervals, capsys):
    header = f"temp.report.start: {start}\ntemp.report.end: {end}\n\n"
    stream = io.StringIO(header + json.dumps(intervals))
    argv = ["diary.py", "--tags=work", "--update-diary", "--dry-run"]
    with mock.patch("sys.stdin", stream), mock.patch("sys.argv", argv), \
            mock.patch.object(diary, "update_diary_with_lines") as update:
        diary.main()
    return update, capsys.readouterr().out


class TestMultipleDaysWarning:
    def test_single_day_is_not_multiple_days(self, capsys):
        """:yesterday ends at the following midnight, which is exclusive."""
        start = local_midnight_utc(2025, 1, 15)
        end = local_midnight_utc(2025, 1, 16)
        intervals = [{"start": start, "end": end, "tags": ["work"]}]
        update, out = run_update_diary(start, end, intervals, capsys)
        assert "multiple days" not in out
        assert update.call_args[0][1].date() == datetime.date(2025, 1, 15)

    def test_two_days_warns(self, capsys):
        start = local_midnight_utc(2025, 1, 15)
        end = local_midnight_utc(2025, 1, 17)
        intervals = [{"start": start, "end": end, "tags": ["work"]}]
        update, out = run_update_diary(start, end, intervals, capsys)
        assert "Report spans multiple days (2025-01-15 - 2025-01-16)" in out
