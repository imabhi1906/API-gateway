"""Role constants — extend as your domain grows."""

from enum import StrEnum


class Role(StrEnum):
    USER = "user"
    ADMIN = "admin"
    INSTRUCTOR = "instructor"


DEFAULT_USER_ROLES = [Role.USER.value]
