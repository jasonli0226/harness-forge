from acl import RoleRegistry


def test_grant_reaches_child_role():
    reg = RoleRegistry()
    reg.add_role("viewer")
    reg.add_role("editor", parents=["viewer"])
    reg.grant("viewer", "read")
    assert reg.can("editor", "read")
    reg.grant("viewer", "comment")
    assert reg.can("editor", "comment")
