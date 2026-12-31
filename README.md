# EDXSO DevSecOps Assignment

## Project Overview

This project implements a containerized video-generation backend application using FastAPI, PostgreSQL, Redis, and Celery.

## Technologies Used

- Ubuntu on AWS EC2
- Docker
- Docker Compose
- Python
- FastAPI
- PostgreSQL
- Redis
- Celery
- Prometheus
- Grafana

## Application Components

### FastAPI
Provides API endpoints for:
- Application health
- User credit balance
- Video-generation job submission
- Job status retrieval

### PostgreSQL
Stores:
- User information
- Job records
- Credit transactions

### Redis
Used as the Celery message broker and result backend.

### Celery
Processes video-generation tasks in the background.

### Prometheus and Grafana
Configured for application monitoring.

## Current Application Status

- API starts successfully.
- Database connection is working.
- Redis connection is working.
- Background task execution is working.
- Job status updates to completed.
- Credit reservation is implemented.

## Docker Services

- api
- worker
- redis
- postgres
- prometheus
- grafana

## Important Note

The current video-generation task is a simulation. It returns a successful job result but does not generate an actual video file.

## Environment Configuration

Copy the example file and set strong local passwords:

```bash
cp .env.example .env
```

Never commit `.env` or real credentials to Git.

## Prerequisites

- Docker Engine
- Docker Compose plugin
- Git

## Setup and Deployment

```bash
git clone https://github.com/kavyasri59/edxso-devsecops-assignment.git
cd edxso-devsecops-assignment
cp .env.example .env
# Edit .env and set strong passwords
docker compose up -d --build
docker compose ps
```

Verify the API:

```bash
curl -f http://localhost:8000/
curl -f http://localhost:8000/metrics
```

## Service URLs

- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090 (local access only)

Do not expose the database or Prometheus publicly. Restrict Grafana access.

## Rollback

Check recent commits:

```bash
git log --oneline -5
```

Back up the database before rollback: 

```bash
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > database-backup.sql
```

Check out a known-good commit and rebuild:

```bash
git checkout <KNOWN_GOOD_COMMIT>
docker compose up -d --build
docker compose ps
```

Return to the main branch when ready:

```bash
git checkout main
```

Check database schema compatibility before rollback. Restore a backup only after verifying it.

## Shutdown

```bash
docker compose down
```

This preserves named volumes. Avoid `docker compose down -v` unless you intentionally want to delete persistent data.

## Known Limitations

- Video generation is simulated; no actual video file is produced.
- The application currently uses a demo user and is not production-ready.
- Authentication and per-user authorization must be implemented before production use.
