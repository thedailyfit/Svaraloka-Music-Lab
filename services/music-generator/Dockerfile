FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY libs/ /app/libs/
RUN for lib in /app/libs/*/; do \
      if [ -f "$lib/setup.py" ]; then pip install -e "$lib"; fi; \
    done

COPY services/music-generator/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/music-generator/ .

RUN mkdir -p /app/output

EXPOSE 8001

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
