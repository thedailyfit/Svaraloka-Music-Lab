FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY libs/ /app/libs/
RUN for lib in /app/libs/*/; do \
      if [ -f "$lib/setup.py" ]; then pip install -e "$lib"; fi; \
    done

COPY services/binaural-engine/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/binaural-engine/ .

RUN mkdir -p /app/output

EXPOSE 8002

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -f http://localhost:8002/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
