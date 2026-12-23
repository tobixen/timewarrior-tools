# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `diary.py --prettify`: shows tags without an alias with blanks for underscores
  and a capital first letter
- `diary.py --pretty-alias` works for tags with a colon: `dinner:fish:Fish dinner`
  names the tag `dinner:fish` when that is in `--tags`

### Changed
- `diary.py --update-diary` can be rerun safely: a diary section that already
  has content is left alone instead of getting a second copy of the lines.  If
  the new lines differ it warns and exits with status 3.  `--replace`
  overwrites the section and `--append` keeps the old behaviour.  Needs a
  diary-md with `write_section()`

### Fixed
- `timew-change-tag`: No longer retags the wrong intervals when something else
  writes to timewarrior at the same time
  - Timewarrior renumbers interval ids whenever an interval is added, so a
    background writer such as the ActivityWatch exporter could shift them
    mid-run: the intervals you asked about kept their old tag, while their
    neighbours silently got the new one
  - Intervals are now looked up by start time and each change is verified, and
    the command exits non-zero if anything unexpected gained or lost a tag
- `diary.py`: `--update-diary` no longer warns "Report spans multiple days"
  for a single day such as `:yesterday`
- `summarize.py`: `--regex`, `--negregex` and `--killtags` no longer crash on a
  report that includes an untagged interval
- `timew-short.sh waybar`: Output stays valid JSON when a tag contains `"` or `\`
- `timew-start-afk`: No longer errors on multi-word tags or warns about the
  deprecated `dom.active.tag` reference, and checks every active tag, not
  just the first three

### Added
- `aw-report.py`: New report extension showing the ActivityWatch activity
  recorded during each timewarrior interval (needs aw-export-timewarrior)
  - `--min-duration` skips short intervals, `--min-event-duration` hides short
    window events, `--aw-args` passes options through
  - `--edit` opens an editor on the matching `timew track :adjust` commands
    and runs them on save
  - `--uncategorised` limits the report to intervals with no category tag
    (one starting with `4`), as a worklist of what is left to categorise
- Shell tab completion for `summarize.py`, `aw-report.py` and
  `timew-undo-check` when argcomplete is installed
- `summarize.py`: `--min-duration` folds tags with little total time into a
  single "(short intervals)" row
- `summarize.py`: `--sort=time` orders rows by total, heaviest first, instead of
  alphabetically by tag
- `summarize.py`: `--unmatched=LABEL` collects time on intervals that are in
  scope but carry no tag matching `--regex`, which would otherwise be dropped
  from the report and from its total
  - `--tags` is unaffected: it selects which intervals the report is about, so
    what it rejects is out of scope rather than uncategorised
- `timew-undo-check`: New tool to check and repair timewarrior's `undo.data` journal
  - Repairs the `Cannot handle line '<NUL bytes>txn:'` damage an unclean
    shutdown can leave behind, which stops `timew undo` from working at all
  - `--truncate [N]` to keep only recent undo history, `--clean-tmp` to remove
    leftovers from interrupted timew runs, `--dry-run` to preview
  - Exit status 0/1/2 (clean/damaged/error) for use as a health check

## [0.4.0] - 2026-01-26

### Added
- `summarize.py`: `--tags` option for explicit OR filtering without regex
- `diary.py`: New report extension for diary-style time summaries
  - Shows time spent on specified tags, unmatched time as UNACCOUNTED
  - `--tags`/`--tags-wanted` options (comma-separated tag list)
  - `--pretty-alias` option to map tags to display names (can be repeated)
  - Aliased tags are automatically included in wanted tags (no need to repeat in `--tags`)
  - Direct invocation support with auto re-exec via `timew report`
- `diary.py`: Diary update integration (requires diary-md package)
  - `--update-diary` to inject output into markdown diary
  - `--diary-file` to specify custom diary file path
  - `--section` to set diary section name (default: timewarrior)
  - `--dry-run` to preview changes without modifying files
  - `--commit` and `--push` for git operations
  - Lazy loading ensures script works without diary-md installed

### Changed
- `summarize.py`: Tags in `--killtags`, `--ignoretags` now comma-separated (breaking change)
- `diary.py`: `TAGS_WANTED` env var now uses comma-separated format
- `diary.py`: `PRETTY_ALIAS` env var now uses JSON format (allows any characters in aliases)

## [0.3.1] - 2026-01-10

### Fixed
- `summarize.py`: ANSI escape codes now display correctly (ESC character was missing)
- `summarize.py`: Boolean options (`--concat`, `--split`) now correctly fall back to environment variables when not set on command line

### Documentation
- Added links to related timewarrior issues (#209, #339, #64, #230) in summarize.py docstring

## [0.3.0] - 2026-01-10

### Added
- `summarize.py`: Command-line options (`--regex`, `--negregex`, `--killtags`, `--ignoretags`, `--concat`, `--split`)
- `summarize.py`: Direct invocation support - auto re-execs via `timew report` when called from terminal
- `summarize.py`: Configuration header parsing as fallback for options

### Changed
- `summarize.py`: Refactored to use argparse for argument handling

## [0.2.0] - 2026-01-10

### Added
- Makefile with `install`, `install-dev` (symlinks), and `uninstall` targets
- Installation documentation in README

### Documentation
- Investigated timewarrior plugin parameter passing (see TODO.md)
- Documented that environment variables and `rc.key=value` are the supported approaches

## [0.1.0] - 2026-01-10

### Added
- `timew-short.sh`: waybar output mode (`timew-short.sh waybar`) with JSON output
- `timew-short.sh`: Support for `~css_class:X` tags for styling in waybar/swaybar
- `timew-change-tag`: `--dry-run` option to preview changes
- `timew-change-tag`: `--verbose` option for detailed output
- `timew-change-tag`: Support for tag combinations (match intervals with multiple tags)
- `timew-change-tag`: Support for removing tags (empty replacement)

### Changed
- Renamed `myday.py` to `summarize.py` for clarity
- `timew-change-tag`: Rewritten from bash to Python with argparse
- `timew-change-tag`: Now uses `timew export` JSON instead of parsing summary output
- `timew-short.sh`: Handle css_class removal in 'start' mode

### Fixed
- `timew-short.sh`: Fixed tag DOM references (`dom.active.tag` -> `dom.active.tags`)
