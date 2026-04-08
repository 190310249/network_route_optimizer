# Network Route Optimizer API

Welcome to the Network Route Optimizer API! This Django REST Framework project helps you manage network topologies and calculate the shortest paths between nodes, with a strong focus on security and scalability. The API uses JWT authentication, role-based permissions, rate limiting, account lockout, and is fully containerized with Docker and Nginx.

---

## Table of Contents

1. [Features](#features)
2. [Architecture Overview](#architecture-overview)
3. [Project Structure](#project-structure)
4. [Security Model](#security-model)
5. [API Reference](#api-reference)
6. [Getting Started (Local Development)](#getting-started-local-development)
7. [Production Deployment](#production-deployment)
8. [Environment Variables](#environment-variables)
9. [Running Tests](#running-tests)
10. [Design Decisions](#design-decisions)

---

## Features

| Category         | Details                                                                                   |
|------------------|------------------------------------------------------------------------------------------|
| **Graph API**    | Add/delete nodes and edges, compute shortest path (Dijkstra), paginated query history    |
| **Authentication** | JWT (access & refresh tokens), token rotation, blacklisting on logout                  |
| **Authorization** | Role-based: admins can mutate, users can read                                           |
| **Security**     | Argon2 password hashing, account lockout, IP tracking, HTTPS headers                     |
| **Rate Limiting**| Per-endpoint throttles (login, register, queries, general API)                           |
| **Docs**         | Auto-generated OpenAPI 3 schema, Swagger UI, ReDoc                                       |
| **Production**   | Multi-stage Docker build, Gunicorn, Nginx, TLS, Redis cache                              |
| **Observability**| Structured logging, Sentry integration, health checks                                    |

---

## 🏛 Architecture Overview

```
Client/Browser
  │
  ▼
Nginx (TLS, rate limiting, static files, security headers)
  │
  ▼
Django + Gunicorn (JWT auth, DRF throttling, business logic)
   │                │
   ▼                ▼
PostgreSQL (data)   Redis (cache, throttling)
```

---

## 📁 Project Structure

```
network_route_optimizer/
├── config/           # Django settings, URLs, WSGI
├── apps/             # Django apps: authentication, nodes, edges, routes, core
├── nginx/            # Nginx configs and TLS certs
├── tests/            # Test suite
├── Dockerfile        # Multi-stage build
├── docker-compose*   # Compose files for prod/dev
├── Makefile          # Dev shortcuts
└── .env.example      # Environment variable template
```

---

## 🔐 Security Model

### Authentication Flow

1. Register: `POST /api/v1/auth/register/` → returns access & refresh tokens
2. Login: `POST /api/v1/auth/login/` → returns access & refresh tokens
3. Use access token for API requests: `Authorization: Bearer <access_token>`
4. Refresh token: `POST /api/v1/auth/token/refresh/` → new tokens
5. Logout: `POST /api/v1/auth/logout/` → blacklists refresh token

### Authorization Roles

| Role                  | Permissions                                                      |
|-----------------------|------------------------------------------------------------------|
| Unauthenticated       | No access                                                        |
| Authenticated User    | Read nodes, edges, own query history                             |
| Network Admin         | All of the above + create/delete nodes/edges, view all history   |
| Staff/Superuser       | Full admin panel and API access                                  |

### Account Lockout

After 5 failed login attempts, the account is locked for 15 minutes. Lockout persists across restarts. A successful login resets the counter.

### JWT Settings

- Access token: 15 minutes
- Refresh token: 7 days (rotated on use, blacklisted on logout)
- Passwords: Argon2 hashing

### Rate Limiting

**Nginx (by IP):**
- Login/Register: 5 requests/min (burst 3)
- Other API: 200 requests/min (burst 20)

**DRF (by user):**
- Login: 5/min
- Register: 3/min
- Route queries: 60/min
- General: 200/min
- Anonymous: 20/min

---

## 📡 API Reference

Base URL: `https://your-domain.com/api/v1/`  
Docs: `https://your-domain.com/api/docs/`

### Auth Endpoints

| Method | Path                    | Auth | Description                |
|--------|-------------------------|------|----------------------------|
| POST   | `/auth/register/`       | No   | Register new account       |
| POST   | `/auth/login/`          | No   | Obtain JWT tokens          |
| POST   | `/auth/token/refresh/`  | No   | Refresh access token       |
| POST   | `/auth/logout/`         | Yes  | Blacklist refresh token    |
| GET/PATCH | `/auth/profile/`     | Yes  | View/update own profile    |

**Register Example:**
```json
{ "email": "user@example.com", "password": "StrongPass123!", "password_confirm": "StrongPass123!", "first_name": "Jane", "last_name": "Doe" }
```

**Login Example:**
```json
{ "email": "user@example.com", "password": "StrongPass123!" }
```

---

### Node Endpoints

All require authentication. Creating/deleting nodes requires admin.

| Method | Path             | Role           | Description                |
|--------|------------------|----------------|----------------------------|
| GET    | `/nodes/`        | User/Admin     | List all nodes             |
| POST   | `/nodes/`        | Admin          | Create a node              |
| GET    | `/nodes/{id}/`   | User/Admin     | Get a node                 |
| DELETE | `/nodes/{id}/`   | Admin          | Delete node and its edges  |

---

### Edge Endpoints

| Method | Path             | Role           | Description                |
|--------|------------------|----------------|----------------------------|
| GET    | `/edges/`        | User/Admin     | List all edges             |
| POST   | `/edges/`        | Admin          | Create an edge             |
| GET    | `/edges/{id}/`   | User/Admin     | Get an edge                |
| DELETE | `/edges/{id}/`   | Admin          | Delete an edge             |

---

### Route Endpoints

| Method | Path                   | Role           | Description                |
|--------|------------------------|----------------|----------------------------|
| POST   | `/routes/shortest/`    | User/Admin     | Compute shortest path      |
| GET    | `/routes/history/`     | User/Admin     | Query history (own/all)    |

**Shortest Path Example:**
```json
{ "source": "ServerA", "destination": "ServerD" }
```

**History Query Parameters:**
- `source`, `destination` (string)
- `path_found` (boolean)
- `date_from`, `date_to` (ISO 8601)
- `page` (int)

---

## 🚀 Getting Started (Local Development)

### Prerequisites

- Docker Desktop 24+
- `make` (optional)

### Steps

```bash
git clone https://github.com/yourorg/network-route-optimizer.git
cd network-route-optimizer

# Start services (Postgres, Redis, Django)
make up
# or:
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Create a superuser
make superuser
# or:
docker-compose exec web python manage.py createsuperuser
```

### Example Requests

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"me@example.com","password":"StrongPass123!","password_confirm":"StrongPass123!"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"me@example.com","password":"StrongPass123!"}'

# Use the access token for further requests
TOKEN="<access token>"

# Create node (admin only)
curl -X POST http://localhost:8000/api/v1/nodes/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"ServerA"}'
```

---

## 🏭 Production Deployment

1. **Provision a server:** Ubuntu 22.04+ with Docker and Docker Compose.
2. **Clone and configure:**
   ```bash
   git clone https://github.com/yourorg/network-route-optimizer.git
   cd network-route-optimizer
   cp .env.example .env
   nano .env  # Fill in secrets
   ```
   Generate a Django secret key if needed:
   ```bash
   python3 scripts/generate_secrets.py --write
   ```
3. **TLS certificates:** Place in `nginx/certs/` (use Let's Encrypt if possible).
4. **Update Nginx config:** Edit `nginx/conf.d/default.conf` with your domain.
5. **Set superuser credentials in `.env`:**
   ```
   DJANGO_SUPERUSER_EMAIL=admin@your-domain.com
   DJANGO_SUPERUSER_PASSWORD=VeryStrongAdminPassword123!
   ```
6. **Launch:**
   ```bash
   docker-compose up -d
   docker-compose ps
   docker-compose logs -f web
   ```
7. **Verify:**
   ```bash
   curl https://your-domain.com/api/schema/
   ```

**To update/redeploy:**
```bash
git pull
docker-compose build web
docker-compose up -d --no-deps web
docker-compose exec web python manage.py migrate --noinput
```

---

## ⚙️ Environment Variables

| Variable                  | Required | Default           | Description                       |
|---------------------------|----------|-------------------|-----------------------------------|
| `SECRET_KEY`              | Yes      | —                 | Django secret key                 |
| `JWT_SECRET_KEY`          | Yes      | Fallback: SECRET  | JWT signing key                   |
| `DEBUG`                   | No       | False             | Never True in production          |
| `ALLOWED_HOSTS`           | Yes      | —                 | Comma-separated hostnames         |
| `DATABASE_URL`            | Yes      | —                 | Postgres connection string        |
| `POSTGRES_DB`             | Yes      | network_routes    | DB name                           |
| `POSTGRES_USER`           | Yes      | nro_user          | DB user                           |
| `POSTGRES_PASSWORD`       | Yes      | —                 | DB password                       |
| `REDIS_URL`               | Yes      | —                 | Redis connection string           |
| `REDIS_PASSWORD`          | Yes      | —                 | Redis password                    |
| `CORS_ALLOWED_ORIGINS`    | Yes      | —                 | Comma-separated CORS origins      |
| `SENTRY_DSN`              | No       | blank             | Sentry DSN                        |
| `GUNICORN_WORKERS`        | No       | 3                 | Gunicorn worker count             |
| `DJANGO_SUPERUSER_EMAIL`  | No       | admin@example.com | Bootstrap admin email             |
| `DJANGO_SUPERUSER_PASSWORD`| No      | —                 | Bootstrap admin password          |

---

## 🧪 Running Tests

```bash
make test
# or:
docker-compose exec web pytest tests/ -v --cov=apps --cov-report=term-missing
```

- Run only unit tests:
  ```bash
  docker-compose exec web pytest tests/test_api.py::TestDijkstra -v
  ```
- Run a specific test class:
  ```bash
  docker-compose exec web pytest tests/test_api.py::TestRoutes -v
  ```

---

## 🧠 Design Decisions

- **Dijkstra's algorithm:** Chosen for efficiency on sparse, non-negative graphs (like network latency).
- **Separate JWT signing key:** Allows rotating JWT keys without affecting Django's other secrets.
- **Argon2 password hashing:** More secure than bcrypt/PBKDF2, resistant to GPU attacks.
- **Short access token lifetime:** Limits risk if a token is leaked; refresh tokens are rotated and blacklisted.
- **Two layers of rate limiting:** Nginx blocks floods before Django; DRF throttles per user.
- **ATOMIC_REQUESTS:** Ensures DB consistency by wrapping each request in a transaction.
- **Data isolation:** Users only see their own route history, following least privilege.

