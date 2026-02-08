FROM python:3.11-slim

LABEL maintainer="Pankaj Kumar <cloudbadal007@gmail.com>"
LABEL description="Ontology Firewall MCP Server"
LABEL version="0.1.0"

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements first for Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ src/
COPY setup.py pyproject.toml ./
COPY ontologies/ ontologies/

# Install the package
RUN pip install --no-cache-dir -e .

# Environment defaults
ENV ONTOLOGY_PATH=ontologies/sales_domain.owl
ENV MCP_HOST=0.0.0.0
ENV MCP_PORT=8000
ENV LOG_LEVEL=INFO
ENV LOG_FORMAT=json

# Expose the MCP server port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:8000/health'); r.raise_for_status()" || exit 1

# Run the MCP server
CMD ["uvicorn", "ontology_firewall.mcp.server:app", "--host", "0.0.0.0", "--port", "8000"]
