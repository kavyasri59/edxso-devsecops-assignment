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
