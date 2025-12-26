# Infrastructure

Docker Compose configuration for PM Agent infrastructure services.

## Services

### PostgreSQL (with pgvector)
- **Image**: `pgvector/pgvector:pg16`
- **Port**: 5432
- **Database**: pmdb
- **User**: pmuser
- **Password**: pmpassword
- **Extensions**: pgvector for vector similarity search

### Redis
- **Image**: `redis:7-alpine`
- **Port**: 6379
- **Persistence**: AOF (Append Only File) enabled

## Usage

### Start all services
```bash
docker-compose -f infra/docker-compose.yml up -d
```

### Stop all services
```bash
docker-compose -f infra/docker-compose.yml down
```

### View logs
```bash
docker-compose -f infra/docker-compose.yml logs -f
```

### View logs for specific service
```bash
docker-compose -f infra/docker-compose.yml logs -f postgres
docker-compose -f infra/docker-compose.yml logs -f redis
```

### Check service health
```bash
docker-compose -f infra/docker-compose.yml ps
```

### Reset all data (WARNING: This will delete all data)
```bash
docker-compose -f infra/docker-compose.yml down -v
```

## Database Connection

From host machine:
```bash
psql -h localhost -p 5432 -U pmuser -d pmdb
```

From Docker network:
```bash
postgresql://pmuser:pmpassword@postgres:5432/pmdb
```

## Redis Connection

From host machine:
```bash
redis-cli -h localhost -p 6379
```

From Docker network:
```bash
redis://redis:6379/0
```

## pgvector Usage

The pgvector extension is automatically enabled. Example usage:

```sql
-- Create table with vector column
CREATE TABLE items (
  id SERIAL PRIMARY KEY,
  embedding vector(1536)
);

-- Insert vectors
INSERT INTO items (embedding) VALUES ('[1,2,3,...]');

-- Find similar vectors using cosine similarity
SELECT * FROM items ORDER BY embedding <=> '[1,2,3,...]' LIMIT 5;
```

## Volumes

- `postgres_data`: PostgreSQL data persistence
- `redis_data`: Redis data persistence

To backup volumes:
```bash
docker run --rm -v pm-agent_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres-backup.tar.gz -C /data .
```

## Network

All services are connected via the `pm-agent-network` bridge network, allowing them to communicate using service names as hostnames.

