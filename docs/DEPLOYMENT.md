# Deployment Guide

## Local Development

### Running the MCP Server

```bash
# Set environment variables
export ONTOLOGY_PATH=ontologies/sales_domain.owl
export MCP_PORT=8000
export LOG_LEVEL=DEBUG

# Start with auto-reload
uvicorn ontology_firewall.mcp.server:app --host 0.0.0.0 --port 8000 --reload

# Or use the CLI
ontology-firewall serve --port 8000 --reload
```

### Using Make

```bash
make run        # Start MCP server
make test       # Run tests
make lint       # Lint code
make format     # Format code
make all        # Run all checks
```

## Docker Deployment

### Build Image

```bash
docker build -t ontology-firewall .
```

### Run Container

```bash
docker run -p 8000:8000 \
  -e ONTOLOGY_PATH=ontologies/sales_domain.owl \
  -e LOG_LEVEL=INFO \
  -v $(pwd)/ontologies:/app/ontologies \
  ontology-firewall
```

### Docker Compose

```bash
docker-compose up -d
```

This starts:
- MCP server on port 8000
- Health check monitoring

## Production Deployment

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ONTOLOGY_PATH` | Yes | - | Path to OWL ontology |
| `MCP_HOST` | No | `0.0.0.0` | Server host |
| `MCP_PORT` | No | `8000` | Server port |
| `MCP_WORKERS` | No | `4` | Uvicorn workers |
| `LOG_LEVEL` | No | `INFO` | Log level |
| `LOG_FORMAT` | No | `text` | `text` or `json` |
| `ENABLE_CACHING` | No | `true` | Enable schema cache |
| `CORS_ORIGINS` | No | `*` | Allowed CORS origins |

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ontology-firewall
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ontology-firewall
  template:
    metadata:
      labels:
        app: ontology-firewall
    spec:
      containers:
      - name: ontology-firewall
        image: ontology-firewall:0.1.0
        ports:
        - containerPort: 8000
        env:
        - name: ONTOLOGY_PATH
          value: /ontologies/sales.owl
        - name: LOG_FORMAT
          value: json
        - name: MCP_WORKERS
          value: "4"
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 15
          periodSeconds: 30
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        volumeMounts:
        - name: ontologies
          mountPath: /ontologies
      volumes:
      - name: ontologies
        configMap:
          name: ontology-files
---
apiVersion: v1
kind: Service
metadata:
  name: ontology-firewall
spec:
  selector:
    app: ontology-firewall
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP
```

### Health Checks

The `/health` endpoint returns:

```json
{
  "status": "healthy",
  "ontology_loaded": true,
  "version": "0.1.0"
}
```

Use this for load balancer health checks, Kubernetes probes, etc.

## Monitoring

### Structured Logging

Enable JSON logging for log aggregation:

```bash
export LOG_FORMAT=json
```

Output format:
```json
{
  "timestamp": "2026-02-08T10:30:00Z",
  "level": "INFO",
  "logger": "ontology_firewall.core.ontology",
  "message": "Loaded ontology from sales.owl",
  "module": "ontology",
  "function": "__init__",
  "line": 85
}
```

### Metrics to Monitor

- Validation request rate
- Validation pass/fail ratio
- Response latency (p50, p95, p99)
- Ontology load time
- Memory usage

## Security Considerations

1. **Network**: Run behind a reverse proxy (nginx, traefik)
2. **Authentication**: Add API key middleware for production
3. **CORS**: Restrict `CORS_ORIGINS` to known clients
4. **Input**: All inputs are validated via Pydantic models
5. **Ontology**: Load only from trusted sources
6. **Logging**: Sensitive data is not logged by default
