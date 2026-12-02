"""Build hidden/reference and hidden/mutants for dev-tester-1, then verify with the oracle.

Each mutant must fail the oracle (no equivalent mutants) and the reference must pass.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = (HERE / "workspace/money.py").read_text(encoding="utf-8")

MUTANTS = {
    "m01_two_decimals_rejected": ("if len(frac) > 2", "if len(frac) >= 2"),
    "m02_sign_dropped": ("return -cents if neg else cents", "return cents"),
    "m03_frac_not_padded": ('int(frac.ljust(2, "0") or 0)', "int(frac or 0)"),
    "m04_parts_reversed": ("[base + 1] * extra + [base] * (n - extra)", "[base] * extra + [base + 1] * (n - extra)"),
    "m05_n_zero_unchecked": ("if n < 1:", "if n < 0:"),
    "m06_frac_space_padded": ("{frac:02d}", "{frac:2d}"),
    "m07_percent_truncates": ("return int(value + 0.5) if value >= 0 else -int(-value + 0.5)", "return int(value)"),
    "m08_negative_sign_lost": ('sign = "-" if cents < 0 else ""', 'sign = ""'),
}


def main():
    hidden = HERE / "hidden"
    if hidden.exists():
        shutil.rmtree(hidden / "mutants", ignore_errors=True)
    (hidden / "reference").mkdir(parents=True, exist_ok=True)
    (hidden / "reference/money.py").write_text(SRC, encoding="utf-8")
    for name, (old, new) in MUTANTS.items():
        assert SRC.count(old) == 1, name
        d = hidden / "mutants" / name
        d.mkdir(parents=True)
        (d / "money.py").write_text(SRC.replace(old, new), encoding="utf-8")

    def oracle(module_dir):
        tmp = HERE / "_oracle_run"
        shutil.rmtree(tmp, ignore_errors=True)
        (tmp / "tests").mkdir(parents=True)
        shutil.copy(module_dir / "money.py", tmp / "money.py")
        shutil.copy(hidden / "oracle_test.py", tmp / "tests/test_oracle.py")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=tmp, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        return r.returncode == 0

    assert oracle(hidden / "reference"), "oracle must pass on reference"
    for d in sorted((hidden / "mutants").iterdir()):
        assert not oracle(d), f"equivalent or unkilled mutant: {d.name}"
        print("killed by oracle:", d.name)


if __name__ == "__main__":
    main()
