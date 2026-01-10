# Makefile
.PHONY: help build up down logs shell migrate test clean seed

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build all Docker containers
	docker-compose -f docker/docker-compose.yml build

up: ## Start all services
	docker-compose -f docker/docker-compose.yml up -d

down: ## Stop all services
	docker-compose -f docker/docker-compose.yml down

restart: down up ## Restart all services

logs: ## View logs from all services
	docker-compose -f docker/docker-compose.yml logs -f

logs-backend: ## View backend logs
	docker-compose -f docker/docker-compose.yml logs -f backend

logs-celery: ## View celery worker logs
	docker-compose -f docker/docker-compose.yml logs -f celery_worker

logs-validation: ## View validation service logs
	docker-compose -f docker/docker-compose.yml logs -f validation-service

shell: ## Open Django shell
	docker-compose -f docker/docker-compose.yml exec backend python manage.py shell

bash: ## Open bash in backend container
	docker-compose -f docker/docker-compose.yml exec backend bash

migrate: ## Run database migrations
	docker-compose -f docker/docker-compose.yml exec backend python manage.py migrate

makemigrations: ## Create new migrations
	docker-compose -f docker/docker-compose.yml exec backend python manage.py makemigrations

createsuperuser: ## Create Django superuser
	docker-compose -f docker/docker-compose.yml exec backend python manage.py createsuperuser

collectstatic: ## Collect static files
	docker-compose -f docker/docker-compose.yml exec backend python manage.py collectstatic --noinput

test: ## Run all tests
	docker-compose -f docker/docker-compose.yml exec backend python manage.py test

test-backend: ## Run backend tests with coverage
	docker-compose -f docker/docker-compose.yml exec backend pytest --cov=apps --cov-report=html

test-validation: ## Run validation service tests
	docker-compose -f docker/docker-compose.yml exec validation-service npm test

lint: ## Run linting
	docker-compose -f docker/docker-compose.yml exec backend flake8 .
	docker-compose -f docker/docker-compose.yml exec backend black --check .
	docker-compose -f docker/docker-compose.yml exec validation-service npm run lint

format: ## Format code
	docker-compose -f docker/docker-compose.yml exec backend black .
	docker-compose -f docker/docker-compose.yml exec validation-service npm run format

seed: ## Seed database with sample data
	docker-compose -f docker/docker-compose.yml exec backend python manage.py seed_data

clean: ## Remove all containers, volumes, and images
	docker-compose -f docker/docker-compose.yml down -v --remove-orphans
	docker system prune -f

ps: ## Show running containers
	docker-compose -f docker/docker-compose.yml ps

db-backup: ## Backup database
	docker-compose -f docker/docker-compose.yml exec db mysqldump -u root -p${DB_ROOT_PASSWORD} ${DB_NAME} > backup_$$(date +%Y%m%d_%H%M%S).sql

db-restore: ## Restore database (usage: make db-restore FILE=backup.sql)
	docker-compose -f docker/docker-compose.yml exec -T db mysql -u root -p${DB_ROOT_PASSWORD} ${DB_NAME} < $(FILE)

redis-cli: ## Open Redis CLI
	docker-compose -f docker/docker-compose.yml exec redis redis-cli

celery-flower: ## Start Celery Flower monitoring (accessible at http://localhost:5555)
	docker-compose -f docker/docker-compose.yml exec celery_worker celery -A config flower --port=5555

check-health: ## Check health of all services
	@echo "Checking service health..."
	@curl -s http://localhost:8000/api/health || echo "Backend: DOWN"
	@curl -s http://localhost:3001/health || echo "Validation Service: DOWN"
	@curl -s http://localhost:3000 > /dev/null && echo "Frontend: UP" || echo "Frontend: DOWN"

generate-sample-csv: ## Generate sample CSV file for testing
	docker-compose -f docker/docker-compose.yml exec backend python manage.py generate_sample_csv

load-test: ## Run load tests
	docker-compose -f docker/docker-compose.yml exec backend locust -f tests/load/locustfile.py --host=http://backend:8000

install: build up migrate createsuperuser ## Complete installation

dev: ## Start development environment
	@echo "Starting development environment..."
	@make up
	@echo "Waiting for services to be ready..."
	@sleep 10
	@make migrate
	@echo ""
	@echo "Development environment ready!"
	@echo "Backend API: http://localhost:8000"
	@echo "Frontend: http://localhost:3000"
	@echo "Admin: http://localhost:8000/admin"
	@echo "Validation Service: http://localhost:3001"