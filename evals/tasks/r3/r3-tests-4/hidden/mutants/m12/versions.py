"""Version strings for our plugin marketplace (a subset of Semantic Versioning 2.0).

Format: MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]
  * MAJOR, MINOR, PATCH: non-negative integers without leading zeros ("0" is fine, "01" is not).
  * PRERELEASE: dot-separated identifiers of [0-9A-Za-z-]; numeric identifiers
    must not have leading zeros; no identifier may be empty.
  * BUILD: dot-separated identifiers of [0-9A-Za-z-], none empty; ignored for ordering.
Anything else raises ValueError; a non-string raises TypeError.
"""

import re
from functools import total_ordering

_CORE = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
_IDENT = re.compile(r"[0-9A-Za-z-]+")


def _idents(text, numeric_rule):
    parts = text.split(".")
    for p in parts:
        if not _IDENT.fullmatch(p):
            raise ValueError(f"bad identifier {p!r}")
        if numeric_rule and p.isdigit() and len(p) > 1 and p[0] == "0":
            raise ValueError(f"leading zero in {p!r}")
    return tuple(parts)


@total_ordering
class Version:
    def __init__(self, text):
        if not isinstance(text, str):
            raise TypeError("version must be a string")
        rest, _, build = text.partition("+")
        if "+" in text and not build:
            raise ValueError("empty build")
        core, _, pre = rest.partition("-")
        m = _CORE.fullmatch(core)
        if not m:
            raise ValueError(f"bad version {text!r}")
        if "-" in rest and not pre:
            raise ValueError("empty prerelease")
        self.major, self.minor, self.patch = (int(g) for g in m.groups())
        self.prerelease = _idents(pre, True) if pre else ()
        self.build = _idents(build, False) if build else ()

    def _key(self):
        # A release ranks above any of its pre-releases. Pre-release identifiers
        # compare left to right: numeric ones numerically and below alphanumeric
        # ones, alphanumeric ones in ASCII order; a shorter list ranks lower when
        # all shared identifiers are equal.
        if not self.prerelease:
            pre = (1,)
        else:
            pre = (0, tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in self.prerelease))
        return (self.major, self.minor, self.patch, pre)

    def __eq__(self, other):
        return isinstance(other, Version) and str(self.__dict__) == str(other.__dict__)

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() < other._key()

    def __hash__(self):
        return hash(self._key())

    def bump(self, part):
        """New Version with `part` ("major", "minor" or "patch") incremented, lower
        parts reset to 0, prerelease and build dropped. Bumping "patch" of a
        pre-release just drops the pre-release (1.2.3-rc.1 -> 1.2.3). Other
        parts -> ValueError."""
        if part == "major":
            return Version(f"{self.major + 1}.0.0")
        if part == "minor":
            return Version(f"{self.major}.{self.minor + 1}.0")
        if part == "patch":
            if self.prerelease:
                return Version(f"{self.major}.{self.minor}.{self.patch}")
            return Version(f"{self.major}.{self.minor}.{self.patch + 1}")
        raise ValueError(f"unknown part {part!r}")


def latest(versions, include_prerelease=False):
    """Highest version among the strings in `versions` (returned as the original
    string). Pre-releases are skipped unless include_prerelease is true. Returns
    None if nothing qualifies. Invalid strings raise ValueError."""
    best = None
    best_v = None
    for s in versions:
        v = Version(s)
        if v.prerelease and not include_prerelease:
            continue
        if best_v is None or v > best_v:
            best, best_v = s, v
    return best
