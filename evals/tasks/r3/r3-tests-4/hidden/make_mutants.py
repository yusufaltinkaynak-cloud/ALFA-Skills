"""Regenerates hidden/mutants/mNN/versions.py from hidden/reference/versions.py (subtle, realistic bugs)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ref = open(os.path.join(HERE, "reference", "versions.py"), encoding="utf-8").read()
MUTANTS = {
    "m01": (r'_CORE = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")', r'_CORE = re.compile(r"(\d+)\.(\d+)\.(\d+)")'),  # leading zeros accepted
    "m02": ('        if numeric_rule and p.isdigit() and len(p) > 1 and p[0] == "0":', '        if False:'),  # prerelease leading zeros accepted
    "m03": ('            pre = (1,)', '            pre = (-1,)'),  # release below its pre-releases
    "m04": ('(0, int(p), "") if p.isdigit() else (1, 0, p)', '(1, int(p), "") if p.isdigit() else (0, 0, p)'),  # numeric above alphanumeric
    "m05": ('(0, int(p), "") if p.isdigit() else (1, 0, p)', '(1, 0, p)'),  # numeric identifiers compared as text
    "m06": ('        return (self.major, self.minor, self.patch, pre)', '        return (self.major, self.minor, self.patch, pre, self.build)'),  # build affects ordering
    "m07": ('            return Version(f"{self.major}.{self.minor + 1}.0")', '            return Version(f"{self.major}.{self.minor + 1}.{self.patch}")'),  # minor bump keeps patch
    "m08": ('            if self.prerelease:\n                return Version(f"{self.major}.{self.minor}.{self.patch}")\n', ''),  # rc patch bump skips a version
    "m09": ('        if v.prerelease and not include_prerelease:', '        if v.prerelease and include_prerelease:'),  # flag inverted
    "m10": ('        if best_v is None or v > best_v:', '        if best_v is None or v >= best_v:'),  # last of equal versions wins
    "m11": ('        if "+" in text and not build:\n            raise ValueError("empty build")\n', ''),  # "1.0.0+" accepted
    "m12": ('        return isinstance(other, Version) and self._key() == other._key()', '        return isinstance(other, Version) and str(self.__dict__) == str(other.__dict__)'),  # build breaks equality
}
for name, (old, new) in MUTANTS.items():
    assert ref.count(old) == 1, name
    d = os.path.join(HERE, "mutants", name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "versions.py"), "w", encoding="utf-8", newline="\n").write(ref.replace(old, new))
print("ok", len(MUTANTS))
