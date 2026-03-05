FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 ffmpeg curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY libs/ /app/libs/
RUN for lib in /app/libs/*/; do \
      if [ -f "$lib/setup.py" ]; then pip install -e "$lib"; fi; \
    done

COPY services/analysis-worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/analysis-worker/ .

EXPOSE 8007

HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -f http://localhost:8007/health || exit 1

CMD ["python", "main.py", "--mode", "poll"]
