FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app

# In Railway, the build context is the root directory if we set it correctly,
# BUT if they set the root directory to the service folder, it breaks the monorepo libs.
# We will assume the Build Context is ROOT (/) in Railway to fix this.

# Install shared libs
COPY libs/ /app/libs/
RUN for lib in /app/libs/*/; do \
      if [ -f "$lib/setup.py" ]; then pip install -e "$lib"; fi; \
    done

# Install service deps
COPY services/api-gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/api-gateway/ .

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -f http://localhost:8000/api/health || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
