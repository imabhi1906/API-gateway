from app.gateway.route_registry import match_route


def test_match_users_route() -> None:
    route = match_route("/api/v1/users", "GET")
    assert route is not None
    assert route.service_name == "users"
    assert route.cacheable is True


def test_match_courses_route() -> None:
    route = match_route("/api/v1/courses/1", "GET")
    assert route is not None
    assert route.service_name == "courses"


def test_no_match_returns_none() -> None:
    assert match_route("/api/v1/unknown", "GET") is None
