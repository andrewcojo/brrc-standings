"""Shared USPSA scoring code: PractiScore Web Report parsing, score checks,
per-person season rows and shooter identity.

Used by the club standings (standings.py), the personal season page and the
Downloads watcher, so a scoring fix made here applies to all of them.
"""
from .identity import Person, clean_member, member_key, strip_nickname, title
from .report import parse_report, read_report
from .checks import check_report
from .season import person_rows

__all__ = ["Person", "clean_member", "member_key", "strip_nickname", "title", "parse_report", "read_report",
           "check_report", "person_rows"]
