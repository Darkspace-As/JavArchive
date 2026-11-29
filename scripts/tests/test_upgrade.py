import pytest
import upgrade


def test_readonly_plan():
    def git(*args):
        if args[0] == "status":
            return ""
        return "a"*40 if args[-1] == "HEAD" else "b"*40
    result = upgrade.plan("v1.0.0", git)
    assert not result["applied"]
    assert result["current_commit"] != result["target_commit"]
    assert len(result["steps"]) == 7
    with pytest.raises(ValueError):
        upgrade.plan("--unsafe", git)


def test_dirty_tree():
    with pytest.raises(ValueError):
        upgrade.plan("v1.0.0", lambda *args: " M file")
