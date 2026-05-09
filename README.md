# Distributed URL Shortener

A high-performance URL shortening service built with Python, Redis, MySQL, and FastAPI.

## Features

- URL shortening and redirection
- Redis caching for sub-50ms response times
- Analytics for click tracking
- Rate limiting to handle large-scale traffic
- Docker containerization
- AWS EC2 deployment ready

## Architecture

- **Backend**: FastAPI (Python)
- **Database**: MySQL for persistent storage
- **Cache**: Redis for caching and rate limiting
- **Containerization**: Docker
- **Deployment**: AWS EC2

## Local Development

1. Clone the repository
2. Run with Docker Compose:
   ```bash
   docker-compose up --build
   ```
3. Initialize the database:
   ```bash
   docker-compose exec app python init_db.py
   ```
4. Access the API at http://localhost:8000

## API Endpoints

- `POST /shorten` - Create a short URL
- `GET /{short_code}` - Redirect to original URL
- `GET /analytics/{short_code}` - Get analytics

## Deployment

1. Build and push Docker image to ECR
2. Deploy to AWS EC2 with RDS (MySQL) and ElastiCache (Redis)
3. Set up load balancer for scaling

## Monitoring

- Logging with Python logging
- Metrics can be added with Prometheus