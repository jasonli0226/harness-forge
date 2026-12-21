"""A registry of roles, their grants and their parent roles."""


class UnknownRole(KeyError):
    """Raised for a role name that was never added."""


class RoleCycle(ValueError):
    """Raised when a parent link would make a role inherit from itself."""


class RoleRegistry:
    """Roles with permissions and (multiple) inheritance.

    A role's effective permissions are its own grants plus the effective
    permissions of all of its parents, transitively. Effective permission
    sets are cached per role. Every change to grants or parent links is
    visible on the next query, for every role it affects.
    """

    def __init__(self):
        self._grants = {}
        self._parents = {}
        self._cache = {}

    def add_role(self, name, parents=()):
        """Add a role that inherits from the existing roles in `parents`."""
        if name in self._grants:
            raise ValueError(f"role {name!r} already exists")
        for parent in parents:
            self._require(parent)
        self._grants[name] = set()
        self._parents[name] = list(parents)

    def grant(self, role, permission):
        self._require(role)
        self._grants[role].add(permission)
        self._invalidate(role)

    def revoke(self, role, permission):
        self._require(role)
        self._grants[role].discard(permission)
        self._invalidate(role)

    def add_parent(self, role, parent):
        """Make `role` inherit from `parent` as well."""
        self._require(role)
        self._require(parent)
        if role == parent or role in self._ancestors(parent):
            raise RoleCycle(f"{role!r} cannot inherit from {parent!r}")
        if parent not in self._parents[role]:
            self._parents[role].append(parent)
        self._invalidate(role)

    def permissions(self, role):
        """Return the effective permissions of `role` as a frozenset."""
        self._require(role)
        if role not in self._cache:
            perms = set(self._grants[role])
            for parent in self._parents[role]:
                perms |= self.permissions(parent)
            self._cache[role] = frozenset(perms)
        return self._cache[role]

    def can(self, role, permission):
        return permission in self.permissions(role)

    def _ancestors(self, role):
        seen = set()
        stack = list(self._parents[role])
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.add(current)
                stack.extend(self._parents[current])
        return seen

    def _invalidate(self, role):
        self._cache.pop(role, None)

    def _require(self, role):
        if role not in self._grants:
            raise UnknownRole(role)
