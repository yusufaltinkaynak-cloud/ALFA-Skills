"""Oracle suite used only to prove every mutant is killable (not shown to agents)."""
import pytest
from versions import Version as V, latest


def test_leading_zero(): pytest.raises(ValueError, V, "01.0.0")
def test_pre_leading_zero(): pytest.raises(ValueError, V, "1.0.0-01")
def test_release_above_pre(): assert V("1.0.0-rc.1") < V("1.0.0")
def test_numeric_below_alpha(): assert V("1.0.0-1") < V("1.0.0-a")
def test_numeric_numeric(): assert V("1.0.0-rc.2") < V("1.0.0-rc.10")
def test_build_ignored(): assert not (V("1.0.0+a") < V("1.0.0+b")) and not (V("1.0.0+b") < V("1.0.0+a"))
def test_build_equal(): assert V("1.0.0+a") == V("1.0.0+b")
def test_bump_minor(): assert V("1.2.3").bump("minor") == V("1.3.0")
def test_bump_patch_pre(): assert V("1.2.3-rc.1").bump("patch") == V("1.2.3")
def test_latest_pre(): assert latest(["1.0.0", "2.0.0-rc.1"]) == "1.0.0" and latest(["1.0.0", "2.0.0-rc.1"], True) == "2.0.0-rc.1"
def test_latest_first_equal(): assert latest(["1.0.0+x", "1.0.0+y"]) == "1.0.0+x"
def test_empty_build(): pytest.raises(ValueError, V, "1.0.0+")
