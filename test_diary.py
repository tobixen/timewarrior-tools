"""Tests for diary.py."""

import datetime
import importlib
import io
import json
import os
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


def run_with_flags(flags, env=None):
    start = local_midnight_utc(2025, 1, 15)
    end = local_midnight_utc(2025, 1, 16)
    header = f"temp.report.start: {start}\ntemp.report.end: {end}\n\n"
    intervals = [{"start": start, "end": end, "tags": ["work"]}]
    stream = io.StringIO(header + json.dumps(intervals))
    argv = ["diary.py", "--tags=work", "--update-diary", *flags]
    with mock.patch("sys.stdin", stream), mock.patch("sys.argv", argv), \
            mock.patch.dict("os.environ", env or {}), \
            mock.patch.object(diary, "update_diary_with_lines") as update:
        diary.main()
    return update.call_args.kwargs["mode"]


class TestSectionMode:
    def test_default_is_safe(self):
        assert run_with_flags([]) == "safe"

    def test_replace(self):
        assert run_with_flags(["--replace"]) == "replace"

    def test_append(self):
        assert run_with_flags(["--append"]) == "append"

    def test_append_and_replace_conflict(self):
        import pytest
        with pytest.raises(SystemExit):
            run_with_flags(["--append", "--replace"])

    def test_mode_survives_reexec_via_timew(self):
        with mock.patch("sys.argv", ["diary.py", "--update-diary", "--replace", ":yesterday"]):
            args = diary.parse_args()
        with mock.patch("os.execvpe") as execvpe:
            diary.reexec_via_timew(args)
        env = execvpe.call_args[0][2]
        assert env["DIARY_MODE"] == "replace"

    def test_lines_written_in_one_go(self, tmp_path):
        diary_file = tmp_path / "diary.md"
        diary_file.write_text("## Monday 2025-01-13\n")
        with mock.patch("diary_md.cli.update.write_section", return_value="changed") as write:
            diary.update_diary_with_lines(["* a", "* b"], datetime.datetime(2025, 1, 13), "Time tracking",
                                          diary_file, mode="replace")
        write.assert_called_once_with(diary_file, datetime.datetime(2025, 1, 13), "Time tracking",
                                      ["* a", "* b"], mode="replace", dry_run=False)

    def test_conflict_exits_3(self, tmp_path, capsys):
        import pytest
        diary_file = tmp_path / "diary.md"
        diary_file.write_text("## Monday 2025-01-13\n")
        with mock.patch("diary_md.cli.update.write_section", return_value="conflict"), \
                pytest.raises(SystemExit) as exc:
            diary.update_diary_with_lines(["* a"], datetime.datetime(2025, 1, 13), "Time tracking", diary_file)
        assert exc.value.code == diary.CONFLICT_EXIT == 3
        # stdout, or timew reports the exit status as 255
        assert "--replace" in capsys.readouterr().out

    def test_unchanged_makes_no_commit(self, tmp_path):
        diary_file = tmp_path / "diary.md"
        diary_file.write_text("## Monday 2025-01-13\n")
        with mock.patch("diary_md.cli.update.write_section", return_value="unchanged"), \
                mock.patch("diary_md.git.git_commit") as commit:
            diary.update_diary_with_lines(["* a"], datetime.datetime(2025, 1, 13), "Time tracking", diary_file,
                                          commit=True)
        commit.assert_not_called()

    def test_mode_from_environment(self):
        """The child of the timew re-exec gets the mode only through DIARY_MODE."""
        assert run_with_flags([], env={"DIARY_MODE": "replace"}) == "replace"

    def test_bad_mode_in_environment_is_refused(self):
        import pytest
        with pytest.raises(SystemExit) as exc:
            run_with_flags([], env={"DIARY_MODE": "bogus"})
        assert exc.value.code == 1

    def test_dry_run_unchanged_would_not_commit(self, tmp_path, capsys):
        diary_file = tmp_path / "diary.md"
        diary_file.write_text("## Monday 2025-01-13\n")
        with mock.patch("diary_md.cli.update.write_section", return_value="unchanged"):
            diary.update_diary_with_lines(["* a"], datetime.datetime(2025, 1, 13), "Time tracking", diary_file,
                                          dry_run=True, commit=True)
        assert "Would commit" not in capsys.readouterr().out

    def test_too_old_diary_md_is_named(self, capsys):
        import builtins
        import pytest
        real_import = builtins.__import__

        def old_diary_md(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "diary_md.cli.update" and "write_section" in (fromlist or ()):
                raise ImportError("cannot import name 'write_section'")
            return real_import(name, globals, locals, fromlist, level)

        with mock.patch("builtins.__import__", old_diary_md), pytest.raises(SystemExit):
            diary.update_diary_with_lines(["* a"], datetime.datetime(2025, 1, 13), "Time tracking", "/nonexistent")
        err = capsys.readouterr().err
        assert "too old" in err
        assert "not installed" not in err


def report(argv, tags, env=None):
    """The diary lines for one interval per tag in `tags`, an hour each; the caller's own diary settings are left out."""
    start, end = local_midnight_utc(2025, 1, 15), local_midnight_utc(2025, 1, 16)
    intervals = [{"start": "20250115T100000Z", "end": "20250115T110000Z", "tags": [t]} for t in tags]
    header = f"temp.report.start: {start}\ntemp.report.end: {end}\n\n"
    own = ("TAGS_WANTED", "PRETTY_ALIAS", "DIARY_PRETTIFY")
    env = {k: v for k, v in os.environ.items() if k not in own} | (env or {})
    with mock.patch("sys.argv", ["diary.py", *argv]), mock.patch.dict("os.environ", env, clear=True):
        args = diary.parse_args()
        result = diary.calculate_totals(io.StringIO(header + json.dumps(intervals)), args)
    return [line[2:].split("  ")[0] for line in result["diary_lines"]]


class TestAliasOfTagWithColon:
    def test_tag_from_the_tags_list(self):
        argv = ["--tags=dinner:fish", "--pretty-alias=dinner:fish:Fish dinner"]
        assert report(argv, ["dinner:fish"]) == ["Fish dinner"]

    def test_longest_tag_wins(self):
        argv = ["--tags=dinner,dinner:fish", "--pretty-alias=dinner:fish:Fish dinner",
                "--pretty-alias=dinner:Other dinner"]
        assert sorted(report(argv, ["dinner", "dinner:fish"])) == ["Fish dinner", "Other dinner"]

    def test_alias_with_a_colon_still_works(self):
        assert report(["--pretty-alias=work:Work: paid"], ["work"]) == ["Work: paid"]


class TestPrettify:
    def test_underscores_and_capital(self):
        assert report(["--tags=boat_work", "--prettify"], ["boat_work"]) == ["Boat work"]

    def test_the_rest_of_the_case_is_kept(self):
        assert report(["--tags=visit_IKEA", "--prettify"], ["visit_IKEA"]) == ["Visit IKEA"]

    def test_alias_goes_first(self):
        argv = ["--tags=boat_work", "--prettify", "--pretty-alias=boat_work:Solveig"]
        assert report(argv, ["boat_work"]) == ["Solveig"]

    def test_off_by_default(self):
        assert report(["--tags=boat_work"], ["boat_work"]) == ["boat_work"]

    def test_from_environment(self):
        assert report(["--tags=boat_work"], ["boat_work"], {"DIARY_PRETTIFY": "1"}) == ["Boat work"]
        assert report(["--tags=boat_work"], ["boat_work"], {"DIARY_PRETTIFY": "0"}) == ["boat_work"]

    def test_passed_on_to_timew(self):
        with mock.patch("sys.argv", ["diary.py", "--tags=work", "--prettify"]):
            args = diary.parse_args()
        with mock.patch("os.execvpe") as execvpe:
            diary.reexec_via_timew(args)
        assert execvpe.call_args[0][2]["DIARY_PRETTIFY"] == "1"
