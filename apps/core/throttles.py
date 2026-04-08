"""apps/core/throttles.py — custom throttle scopes."""

from rest_framework.throttling import ScopedRateThrottle


class LoginRateThrottle(ScopedRateThrottle):
    scope = "login"


class RegisterRateThrottle(ScopedRateThrottle):
    scope = "register"


class RouteQueryThrottle(ScopedRateThrottle):
    scope = "route_query"
