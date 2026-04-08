"""
tests/test_api.py — full integration test suite.
Run: pytest tests/ -v --cov=apps
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def regular_user(db):
    return User.objects.create_user(
        email="user@example.com",
        password="StrongPass123!",
        first_name="Test",
        last_name="User",
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        email="admin@example.com",
        password="AdminPass123!",
        is_network_admin=True,
        is_staff=True,
    )


@pytest.fixture
def auth_client(api_client, regular_user):
    token = RefreshToken.for_user(regular_user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token.access_token)}")
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    token = RefreshToken.for_user(admin_user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token.access_token)}")
    return api_client


# ── Auth Tests ────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestRegistration:
    def test_register_success(self, api_client):
        res = api_client.post("/api/v1/auth/register/", {
            "email": "new@example.com",
            "password": "NewStrongPass1!",
            "password_confirm": "NewStrongPass1!",
            "first_name": "New",
            "last_name": "User",
        })
        assert res.status_code == 201
        assert "tokens" in res.data
        assert "access" in res.data["tokens"]

    def test_register_password_mismatch(self, api_client):
        res = api_client.post("/api/v1/auth/register/", {
            "email": "new2@example.com",
            "password": "NewStrongPass1!",
            "password_confirm": "Different123!",
        })
        assert res.status_code == 400

    def test_register_duplicate_email(self, api_client, regular_user):
        res = api_client.post("/api/v1/auth/register/", {
            "email": regular_user.email,
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        })
        assert res.status_code == 400

    def test_register_weak_password(self, api_client):
        res = api_client.post("/api/v1/auth/register/", {
            "email": "weak@example.com",
            "password": "short",
            "password_confirm": "short",
        })
        assert res.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_success(self, api_client, regular_user):
        res = api_client.post("/api/v1/auth/login/", {
            "email": regular_user.email,
            "password": "StrongPass123!",
        })
        assert res.status_code == 200
        assert "access" in res.data
        assert "refresh" in res.data

    def test_login_wrong_password(self, api_client, regular_user):
        res = api_client.post("/api/v1/auth/login/", {
            "email": regular_user.email,
            "password": "WrongPassword!",
        })
        assert res.status_code == 401

    def test_login_nonexistent_user(self, api_client):
        res = api_client.post("/api/v1/auth/login/", {
            "email": "ghost@example.com",
            "password": "SomePass123!",
        })
        assert res.status_code == 401

    def test_account_locks_after_5_failures(self, api_client, regular_user):
        for _ in range(5):
            api_client.post("/api/v1/auth/login/", {
                "email": regular_user.email,
                "password": "WrongPassword!",
            })
        regular_user.refresh_from_db()
        assert regular_user.is_account_locked

    def test_unauthenticated_access_denied(self, api_client):
        res = api_client.get("/api/v1/nodes/")
        assert res.status_code == 401


@pytest.mark.django_db
class TestLogout:
    def test_logout_blacklists_token(self, auth_client, regular_user):
        refresh = RefreshToken.for_user(regular_user)
        res = auth_client.post("/api/v1/auth/logout/", {"refresh": str(refresh)})
        assert res.status_code == 200

    def test_logout_invalid_token(self, auth_client):
        res = auth_client.post("/api/v1/auth/logout/", {"refresh": "notavalidtoken"})
        assert res.status_code == 400


# ── Node Tests ────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestNodes:
    def test_create_node_as_admin(self, admin_client):
        res = admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        assert res.status_code == 201
        assert res.data["name"] == "ServerA"

    def test_create_node_as_regular_user_forbidden(self, auth_client):
        res = auth_client.post("/api/v1/nodes/", {"name": "ServerX"})
        assert res.status_code == 403

    def test_create_duplicate_node(self, admin_client):
        admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        res = admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        assert res.status_code == 400

    def test_create_node_blank_name(self, admin_client):
        res = admin_client.post("/api/v1/nodes/", {"name": "   "})
        assert res.status_code == 400

    def test_list_nodes_authenticated(self, auth_client, admin_client):
        admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        admin_client.post("/api/v1/nodes/", {"name": "ServerB"})
        res = auth_client.get("/api/v1/nodes/")
        assert res.status_code == 200
        assert res.data["count"] == 2

    def test_delete_node_as_admin(self, admin_client):
        res = admin_client.post("/api/v1/nodes/", {"name": "ToDelete"})
        node_id = res.data["id"]
        res = admin_client.delete(f"/api/v1/nodes/{node_id}/")
        assert res.status_code == 204

    def test_delete_node_as_regular_user_forbidden(self, auth_client, admin_client):
        res = admin_client.post("/api/v1/nodes/", {"name": "Protected"})
        node_id = res.data["id"]
        res = auth_client.delete(f"/api/v1/nodes/{node_id}/")
        assert res.status_code == 403


# ── Edge Tests ────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestEdges:
    def setup_nodes(self, admin_client):
        admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        admin_client.post("/api/v1/nodes/", {"name": "ServerB"})
        admin_client.post("/api/v1/nodes/", {"name": "ServerC"})

    def test_create_edge_success(self, admin_client):
        self.setup_nodes(admin_client)
        res = admin_client.post("/api/v1/edges/", {
            "source": "ServerA", "destination": "ServerB", "latency": 12.5
        })
        assert res.status_code == 201
        assert res.data["latency"] == 12.5

    def test_create_edge_zero_latency(self, admin_client):
        self.setup_nodes(admin_client)
        res = admin_client.post("/api/v1/edges/", {
            "source": "ServerA", "destination": "ServerB", "latency": 0
        })
        assert res.status_code == 400

    def test_create_edge_negative_latency(self, admin_client):
        self.setup_nodes(admin_client)
        res = admin_client.post("/api/v1/edges/", {
            "source": "ServerA", "destination": "ServerB", "latency": -5.0
        })
        assert res.status_code == 400

    def test_create_duplicate_edge(self, admin_client):
        self.setup_nodes(admin_client)
        admin_client.post("/api/v1/edges/", {"source": "ServerA", "destination": "ServerB", "latency": 10})
        res = admin_client.post("/api/v1/edges/", {"source": "ServerA", "destination": "ServerB", "latency": 20})
        assert res.status_code == 400

    def test_create_edge_nonexistent_node(self, admin_client):
        self.setup_nodes(admin_client)
        res = admin_client.post("/api/v1/edges/", {
            "source": "Ghost", "destination": "ServerB", "latency": 10
        })
        assert res.status_code == 400

    def test_self_loop_edge_rejected(self, admin_client):
        self.setup_nodes(admin_client)
        res = admin_client.post("/api/v1/edges/", {
            "source": "ServerA", "destination": "ServerA", "latency": 5
        })
        assert res.status_code == 400


# ── Route Tests ───────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestRoutes:
    def build_graph(self, admin_client):
        """Creates: A→B (10), B→C (5), A→C (30), C→D (2)"""
        for name in ["ServerA", "ServerB", "ServerC", "ServerD"]:
            admin_client.post("/api/v1/nodes/", {"name": name})
        admin_client.post("/api/v1/edges/", {"source": "ServerA", "destination": "ServerB", "latency": 10})
        admin_client.post("/api/v1/edges/", {"source": "ServerB", "destination": "ServerC", "latency": 5})
        admin_client.post("/api/v1/edges/", {"source": "ServerA", "destination": "ServerC", "latency": 30})
        admin_client.post("/api/v1/edges/", {"source": "ServerC", "destination": "ServerD", "latency": 2})

    def test_shortest_route_found(self, auth_client, admin_client):
        self.build_graph(admin_client)
        res = auth_client.post("/api/v1/routes/shortest/", {
            "source": "ServerA", "destination": "ServerD"
        })
        assert res.status_code == 200
        assert res.data["total_latency"] == 17.0   # A→B(10)→C(5)→D(2)
        assert res.data["path"] == ["ServerA", "ServerB", "ServerC", "ServerD"]

    def test_shortest_route_prefers_lower_latency(self, auth_client, admin_client):
        self.build_graph(admin_client)
        res = auth_client.post("/api/v1/routes/shortest/", {
            "source": "ServerA", "destination": "ServerC"
        })
        # A→B→C (15) is shorter than A→C (30)
        assert res.data["total_latency"] == 15.0
        assert res.data["path"] == ["ServerA", "ServerB", "ServerC"]

    def test_no_path_returns_404(self, auth_client, admin_client):
        for name in ["Island", "Mainland"]:
            admin_client.post("/api/v1/nodes/", {"name": name})
        # No edges — no path
        res = auth_client.post("/api/v1/routes/shortest/", {
            "source": "Island", "destination": "Mainland"
        })
        assert res.status_code == 404

    def test_invalid_source_node(self, auth_client, admin_client):
        admin_client.post("/api/v1/nodes/", {"name": "ServerA"})
        res = auth_client.post("/api/v1/routes/shortest/", {
            "source": "Ghost", "destination": "ServerA"
        })
        assert res.status_code == 400

    def test_history_is_recorded(self, auth_client, admin_client):
        self.build_graph(admin_client)
        auth_client.post("/api/v1/routes/shortest/", {
            "source": "ServerA", "destination": "ServerD"
        })
        res = auth_client.get("/api/v1/routes/history/")
        assert res.status_code == 200
        assert res.data["count"] >= 1

    def test_history_filter_by_source(self, auth_client, admin_client):
        self.build_graph(admin_client)
        auth_client.post("/api/v1/routes/shortest/", {"source": "ServerA", "destination": "ServerD"})
        auth_client.post("/api/v1/routes/shortest/", {"source": "ServerB", "destination": "ServerC"})
        res = auth_client.get("/api/v1/routes/history/?source=ServerA")
        assert res.status_code == 200
        for record in res.data["results"]:
            assert record["source"] == "ServerA"

    def test_unauthenticated_route_denied(self, api_client):
        res = api_client.post("/api/v1/routes/shortest/", {
            "source": "A", "destination": "B"
        })
        assert res.status_code == 401


# ── Dijkstra Unit Tests ───────────────────────────────────────────────────────

class TestDijkstra:
    """Pure unit tests — no DB needed."""

    from apps.routes.dijkstra import build_adjacency_map, dijkstra

    def _graph(self, edges):
        nodes = list({n for e in edges for n in e[:2]})
        return build_adjacency_map(edges, nodes)

    def test_simple_path(self):
        from apps.routes.dijkstra import dijkstra, build_adjacency_map
        g = build_adjacency_map([("A", "B", 10), ("B", "C", 5)], ["A", "B", "C"])
        dist, path = dijkstra(g, "A", "C")
        assert dist == 15.0
        assert path == ["A", "B", "C"]

    def test_prefers_lower_latency(self):
        from apps.routes.dijkstra import dijkstra, build_adjacency_map
        g = build_adjacency_map([("A", "B", 10), ("B", "C", 5), ("A", "C", 30)], ["A", "B", "C"])
        dist, path = dijkstra(g, "A", "C")
        assert dist == 15.0

    def test_no_path(self):
        from apps.routes.dijkstra import dijkstra, build_adjacency_map
        g = build_adjacency_map([], ["A", "B"])
        dist, path = dijkstra(g, "A", "B")
        assert dist is None
        assert path is None

    def test_same_source_destination(self):
        from apps.routes.dijkstra import dijkstra, build_adjacency_map
        g = build_adjacency_map([("A", "B", 5)], ["A", "B"])
        dist, path = dijkstra(g, "A", "A")
        assert dist == 0.0
        assert path == ["A"]

    def test_unknown_node(self):
        from apps.routes.dijkstra import dijkstra, build_adjacency_map
        g = build_adjacency_map([("A", "B", 5)], ["A", "B"])
        dist, path = dijkstra(g, "A", "GHOST")
        assert dist is None
