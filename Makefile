.PHONY: help build up down logs shell migrate test lint superuser

help:
	@echo "Available commands:"
	@echo "  make build       - Build Docker images"
	@echo "  make up          - Start all services (dev)"
	@echo "  make up-prod     - Start all services (production)"
	@echo "  make down        - Stop all services"
	@echo "  make logs        - Tail logs"
	@echo "  make shell       - Open Django shell"
	@echo "  make migrate     - Run migrations"
	@echo "  make test        - Run test suite"
	@echo "  make lint        - Run linter"
	@echo "  make superuser   - Create superuser"

build:
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml build

up:
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

up-prod:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f web

shell:
	docker-compose exec web python manage.py shell

migrate:
	docker-compose exec web python manage.py migrate

test:
	docker-compose exec web pytest tests/ -v

lint:
	docker-compose exec web python -m flake8 apps/ --max-line-length=120

superuser:
	docker-compose exec web python manage.py createsuperuser
