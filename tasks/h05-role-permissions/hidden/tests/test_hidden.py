import pytest

from acl import RoleCycle, RoleRegistry


def make_chain():
    reg = RoleRegistry()
    reg.add_role("viewer")
    reg.add_role("editor", parents=["viewer"])
    reg.add_role("admin", parents=["editor"])
    reg.grant("viewer", "read")
    reg.grant("editor", "write")
    reg.grant("admin", "delete")
    return reg


def test_grant_reaches_grandchild():
    reg = make_chain()
    assert reg.permissions("admin") == {"read", "write", "delete"}
    reg.grant("viewer", "comment")
    assert reg.can("admin", "comment")


def test_revoke_reaches_grandchild():
    reg = make_chain()
    assert reg.can("admin", "read")
    reg.revoke("viewer", "read")
    assert not reg.can("editor", "read")
    assert not reg.can("admin", "read")


def test_add_parent_reaches_descendants():
    reg = make_chain()
    reg.add_role("billing")
    reg.grant("billing", "refund")
    assert not reg.can("admin", "refund")
    reg.add_parent("editor", "billing")
    assert reg.can("editor", "refund")
    assert reg.can("admin", "refund")


def test_multiple_inheritance_after_change():
    reg = make_chain()
    reg.add_role("auditor")
    reg.add_role("lead", parents=["auditor", "admin"])
    assert reg.permissions("lead") == {"read", "write", "delete"}
    reg.grant("auditor", "export")
    reg.grant("viewer", "share")
    assert reg.permissions("lead") == {"read", "write", "delete", "export", "share"}


def test_unrelated_role_unchanged():
    reg = make_chain()
    reg.add_role("guest")
    reg.grant("guest", "browse")
    reg.grant("viewer", "comment")
    assert reg.permissions("guest") == {"browse"}


def test_cycle_rejected():
    reg = make_chain()
    with pytest.raises(RoleCycle):
        reg.add_parent("viewer", "admin")
