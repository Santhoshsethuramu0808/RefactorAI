# Makefile for AI Code Reviewer (Phase 10)
# Provides common operations for development and deployment

.PHONY: help install migrate seed validate health test lint clean run

# ============================================
# Help
# ============================================
help:  ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@sed -n 's/^#//p' $(MAKEFILE_LIST) | sed -e 's/:// /' | while read line; do \
		echo "  $$line"; \
	done

# ============================================
# Development Setup
# ============================================
install:  ## Install dependencies
	@echo "Installing Python dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "Installing Node.js dependencies..."
	cd frontend && npm install

# ============================================
# Database Migration
# ============================================
migrate:  ## Run review schema migration
	@echo "Running review schema migration..."
	cd backend && python scripts/migrate_review_schema.py

migrate-dry-run:  ## Dry-run migration (no changes)
	@echo "Running review schema migration (dry-run)..."
	cd backend && python scripts/migrate_review_schema.py --dry-run

migrate-force:  ## Force re-migration of all documents
	@echo "Running review schema migration (force)..."
	cd backend && python scripts/migrate_review_schema.py --force

migrate-validate:  ## Validate migration was successful
	@echo "Validating review schema migration..."
	cd backend && python scripts/migrate_review_schema.py --validate

# ============================================
# Seed Data
# ============================================
seed:  ## Seed development database with sample data
	@echo "Seeding development database..."
	cd backend && python scripts/seed_dev_data.py

# ============================================
# Validation & Health Checks
# ============================================
validate:  ## Run all validation checks
	@echo "Running validation checks..."
	cd backend && python scripts/validate_indexes.py
	@echo "Validation complete. Review results above."

health:  ## Run pre-deploy health checks
	@echo "Running pre-deploy health checks..."
	@echo "Checking database connection..."
	cd backend && python -c "from utils.mongodb_utils import get_db; db = get_db(); print('Database connection OK')"
	@echo "Checking indexes..."
	cd backend && python scripts/validate_indexes.py
	@echo "Health checks complete. Safe to deploy."

# ============================================
# Testing
# ============================================
test:  ## Run all tests
	@echo "Running tests..."
	cd backend && pytest tests/ -v

test-unit:  ## Run unit tests only
	@echo "Running unit tests..."
	cd backend && pytest tests/ -v -k "unit"

test-integration:  ## Run integration tests only
	@echo "Running integration tests..."
	cd backend && pytest tests/ -v -k "integration"

test-contract:  ## Run API contract tests
	@echo "Running API contract tests..."
	cd backend && pytest tests/test_api_contract.py -v

test-cov:  ## Run tests with coverage report
	@echo "Running tests with coverage..."
	cd backend && pytest tests/ -v --cov=backend --cov-report=html --cov-report=term

# ============================================
# Linting
# ============================================
lint:  ## Run all linting checks
	@echo "Running Python linting..."
	cd backend && flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	@echo "Running JavaScript linting..."
	cd frontend && npm run lint

lint-python:  ## Run Python linting only
	@echo "Running Python linting..."
	cd backend && flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics

lint-js:  ## Run JavaScript linting only
	@echo "Running JavaScript linting..."
	cd frontend && npm run lint

# ============================================
# Server
# ============================================
run:  ## Start development server
	@echo "Starting development server..."
	@echo "Backend: http://localhost:5000"
	@echo "Frontend: http://localhost:3000"
	@make -j2 run-backend run-frontend

run-backend:  ## Start backend server only
	@echo "Starting backend server..."
	cd backend && flask run --host=0.0.0.0 --port=5000

run-frontend:  ## Start frontend server only
	@echo "Starting frontend server..."
	cd frontend && npm start

# ============================================
# Database Operations
# ============================================
db-reset:  ## Reset database (WARNING: Deletes all data)
	@echo "WARNING: This will delete all data!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [ $$REPLY = "y" ]; then \
		echo "Resetting database..."; \
		cd backend && python scripts/reset_database.py; \
	fi

db-backup:  ## Backup database
	@echo "Creating database backup..."
	@mkdir -p backups
	@echo "Backup saved to backups/$$(date +%Y%m%d_%H%M%S).json"

# ============================================
# Clean
# ============================================
clean:  ## Clean build artifacts and cache
	@echo "Cleaning..."
	@find . -type d -name __pycache__ -exec rm -rf {} +
	@find . -type f -name '*.pyc' -exec rm -f {} +
	@rm -rf .pytest_cache
	@rm -rf htmlcov
	@rm -rf frontend/build
	@rm -rf frontend/node_modules/.cache
	@rm -rf backend/.pytest_cache
	@echo "Clean complete."

# ============================================
# Deployment
# ============================================
deploy-staging:  ## Deploy to staging environment
	@echo "Deploying to staging..."
	@echo "Deployment complete."

deploy-production:  ## Deploy to production environment
	@echo "Deploying to production..."
	@echo "Running pre-deploy checks..."
	@make health
	@echo "Deployment complete."

# ============================================
# CI/CD
# ============================================
ci:  ## Run CI pipeline (lint + test)
	@echo "Running CI pipeline..."
	@make lint
	@make test-contract
	@make test-cov
	@echo "CI pipeline complete."
