# PM Agent - AI-Powered Project Management

A modern, full-stack monorepo for an AI-powered project management agent built with FastAPI and Next.js.

## 🏗️ Architecture

This is a monorepo containing:

- **apps/api**: FastAPI backend with SQLAlchemy, Alembic, structured logging, and async support
- **apps/web**: Next.js frontend with TypeScript, Tailwind CSS, and type-safe API client
- **infra**: Docker Compose configuration for PostgreSQL (with pgvector) and Redis

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Docker & Docker Compose**
- **Git**

### 1. Clone the Repository

```bash
git clone <repository-url>
cd pm-agent
```

### 2. Start Infrastructure Services

```bash
# Start PostgreSQL and Redis
npm run docker:up

# Or manually:
docker-compose -f infra/docker-compose.yml up -d
```

### 3. Setup Backend (API)

```bash
cd apps/api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Optional, for development

# Copy environment file
cp api.env.example .env

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### 4. Setup Frontend (Web)

```bash
# In a new terminal
cd apps/web

# Install dependencies
npm install

# Copy environment file
cp env.example .env.local

# Start the development server
npm run dev
```

The web app will be available at http://localhost:3000

## 📁 Project Structure

```
pm-agent/
├── apps/
│   ├── api/                      # FastAPI backend
│   │   ├── src/
│   │   │   ├── main.py          # Application entry point
│   │   │   ├── config.py        # Pydantic settings
│   │   │   ├── database.py      # Database configuration
│   │   │   ├── logging_config.py # Structured logging
│   │   │   ├── models/          # SQLAlchemy models
│   │   │   └── routers/         # API endpoints
│   │   ├── alembic/             # Database migrations
│   │   ├── requirements.txt     # Python dependencies
│   │   └── api.env.example      # Environment template
│   │
│   └── web/                      # Next.js frontend
│       ├── src/
│       │   ├── app/             # Next.js app directory
│       │   ├── lib/             # Utilities & API client
│       │   └── types/           # TypeScript types
│       ├── package.json
│       └── env.example          # Environment template
│
├── infra/
│   ├── docker-compose.yml       # Infrastructure services
│   └── init-db.sql             # Database initialization
│
├── package.json                 # Workspace scripts
└── README.md                    # This file
```

## 🛠️ Development

### Available Scripts

From the root directory:

```bash
# Start all services (requires Docker)
npm run docker:up

# Stop all services
npm run docker:down

# View Docker logs
npm run docker:logs

# Start API dev server
npm run dev:api

# Start web dev server
npm run dev:web
```

### API Development

```bash
cd apps/api

# Format code
black src/
isort src/

# Lint code
flake8 src/
mypy src/

# Run tests
pytest
pytest --cov=src  # With coverage

# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Web Development

```bash
cd apps/web

# Type check
npm run type-check

# Lint
npm run lint

# Build for production
npm run build

# Start production server
npm run start
```

## 🔧 Technology Stack

### Backend (API)

- **[FastAPI](https://fastapi.tiangolo.com/)** - Modern, fast web framework
- **[SQLAlchemy](https://www.sqlalchemy.org/)** - SQL toolkit and ORM with async support
- **[Alembic](https://alembic.sqlalchemy.org/)** - Database migration tool
- **[Pydantic](https://docs.pydantic.dev/)** - Data validation using Python type annotations
- **[Structlog](https://www.structlog.org/)** - Structured logging
- **[PostgreSQL](https://www.postgresql.org/)** - Primary database
- **[pgvector](https://github.com/pgvector/pgvector)** - Vector similarity search extension
- **[Redis](https://redis.io/)** - Caching and message broker

### Frontend (Web)

- **[Next.js 14](https://nextjs.org/)** - React framework with App Router
- **[TypeScript](https://www.typescriptlang.org/)** - Type-safe JavaScript
- **[Tailwind CSS](https://tailwindcss.com/)** - Utility-first CSS framework
- **[Axios](https://axios-http.com/)** - HTTP client with interceptors

### Infrastructure

- **[Docker](https://www.docker.com/)** - Containerization
- **[Docker Compose](https://docs.docker.com/compose/)** - Multi-container orchestration

## 📊 Database

### PostgreSQL with pgvector

The database includes the pgvector extension for storing and querying vector embeddings:

```sql
-- Example: Create table with embeddings
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    content TEXT,
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Example: Find similar documents
SELECT * FROM documents 
ORDER BY embedding <=> '[0.1, 0.2, ...]' 
LIMIT 5;
```

### Connection Details

- **Host**: localhost
- **Port**: 5432
- **Database**: pmdb
- **User**: pmuser
- **Password**: pmpassword

```bash
# Connect via psql
psql -h localhost -p 5432 -U pmuser -d pmdb
```

## 🔐 Environment Variables

### API Environment (.env)

See `apps/api/api.env.example` for all available variables:

- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `API_PORT` - API server port (default: 8000)
- `LOG_LEVEL` - Logging level (DEBUG, INFO, WARNING, ERROR)
- `CORS_ORIGINS` - Allowed CORS origins

### Web Environment (.env.local)

See `apps/web/env.example` for all available variables:

- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8000)

## 📝 API Endpoints

### Health Checks

- `GET /` - Root endpoint with API information
- `GET /health` - Comprehensive health check
- `GET /health/ready` - Readiness probe (Kubernetes)
- `GET /health/live` - Liveness probe (Kubernetes)

### API Documentation

- `GET /docs` - Swagger UI (interactive documentation)
- `GET /redoc` - ReDoc (alternative documentation)
- `GET /openapi.json` - OpenAPI schema

## 🧪 Testing

### Backend Tests

```bash
cd apps/api
pytest                    # Run all tests
pytest -v                 # Verbose output
pytest --cov=src         # With coverage
pytest -k "test_health"  # Run specific tests
```

### Frontend Tests

```bash
cd apps/web
npm run test             # Run tests (when configured)
npm run type-check       # Type checking
```

## 🚢 Production Deployment

### Build Backend

```bash
cd apps/api

# Install production dependencies only
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start with gunicorn (recommended for production)
gunicorn src.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Build Frontend

```bash
cd apps/web

# Build for production
npm run build

# Start production server
npm run start
```

### Docker Production Build

```dockerfile
# Example Dockerfile for API (create as needed)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 🐛 Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# View PostgreSQL logs
docker logs pm-agent-postgres

# Restart PostgreSQL
docker restart pm-agent-postgres
```

### API Issues

```bash
# Check API logs
cd apps/api
tail -f logs/app.log

# Verify database connection
psql -h localhost -p 5432 -U pmuser -d pmdb -c "SELECT 1"

# Reset database
alembic downgrade base
alembic upgrade head
```

### Frontend Issues

```bash
# Clear Next.js cache
cd apps/web
rm -rf .next
npm run dev

# Check API connectivity
curl http://localhost:8000/health
```

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [pgvector Documentation](https://github.com/pgvector/pgvector)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -am 'Add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 👥 Authors

- Your Team

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- Next.js for the powerful React framework
- pgvector for vector similarity search capabilities

