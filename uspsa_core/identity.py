"""Names, member numbers, and who a report entry belongs to."""
import json
import re
from dataclasses import dataclass
from pathlib import Path


def title(name):
    name = " ".join(name.split())
    return name.title() if name.isupper() or name.islower() else name


def member_key(mem):
    """A/TY/FY numbers keep their digits when a member renews; lifetime etc. stay as-is."""
    mem = (mem or "").strip().upper()
    m = re.fullmatch(r"(A|TY|FY|F)(\d+)", mem)
    return m.group(2) if m else mem


def clean_member(mem):
    """Keep real USPSA numbers (A12345, TY123, L1234...); drop blanks like 'None' or 'Unsure'."""
    mem = (mem or "").strip().upper().replace(" ", "")
    return mem if re.fullmatch(r"[A-Z]{1,3}\d{2,}", mem) else ""


@dataclass(frozen=True)
class Person:
    """One shooter, found in reports by member number digits or by last name.

    `member` is the number without its A/TY/FY prefix ("163233"); `last_name` is
    matched case-insensitively and catches entries typed without a number.
    """
    member: str = ""
    last_name: str = ""

    @classmethod
    def load(cls, path):
        """Read a person file: {"member": "A163233", "last_name": "Cojocarescu"}."""
        d = json.loads(Path(path).read_text())
        return cls(member=member_key(d.get("member", "")), last_name=d.get("last_name", "").strip().lower())

    def matches(self, entry):
        """True if a report's E row (a dict with USPSA and LastName) is this person."""
        if self.member and self.member in (entry.get("USPSA") or ""):
            return True
        return bool(self.last_name) and self.last_name in (entry.get("LastName") or "").lower()


_NICK = re.compile(r'\s*["\u201c\u201d][^"\u201c\u201d]*["\u201c\u201d]\s*')


def strip_nickname(name):
    """The name without a quoted nickname: 'George "SNIPER" Bullock' -> 'George Bullock'."""
    return re.sub(r"\s+", " ", _NICK.sub(" ", name)).strip()
