FROM myoung34/github-runner:ubuntu-jammy

# Python 3.10 viene nativo en Ubuntu 22.04
RUN apt-get update && apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
    && apt-get clean

# Pre-instalar dependencias del MCP RAG server
COPY mcp/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

# Pre-descargar el modelo de embeddings (evita descarga en runtime)
RUN python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
