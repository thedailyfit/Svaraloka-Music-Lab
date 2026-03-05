#!/bin/bash
# Svaraloka Music Lab - Development Setup
set -e

echo "🕉️  Svaraloka Music Lab - Dev Setup"
echo "================================================"

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "❌ Docker is required but not installed."; exit 1; }
command -v docker-compose >/dev/null 2>&1 || command -v docker compose >/dev/null 2>&1 || { echo "❌ Docker Compose is required but not installed."; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3 is required but not installed."; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js is required but not installed."; exit 1; }

echo "✅ All prerequisites found"

# Create Python virtual environment
echo ""
echo "📦 Setting up Python virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# Install shared libraries
echo "📚 Installing shared libraries..."
for lib in libs/*/; do
    if [ -f "$lib/setup.py" ]; then
        pip install -e "$lib" -q
        echo "  ✅ Installed $(basename $lib)"
    fi
done

# Install service dependencies
echo ""
echo "🔧 Installing service dependencies..."
for svc in services/*/; do
    if [ -f "$svc/requirements.txt" ]; then
        pip install -r "$svc/requirements.txt" -q
        echo "  ✅ $(basename $svc)"
    fi
done

# Setup frontend
echo ""
echo "🎨 Setting up frontend..."
cd services/frontend
npm install
cd ../..

# Create .env file if not exists
if [ ! -f .env ]; then
    echo ""
    echo "📝 Creating .env file..."
    cat > .env << 'EOF'
# Svaraloka Music Lab Environment
OPENAI_API_KEY=
LLM_MODEL=gpt-3.5-turbo
POSTGRES_PASSWORD=svaraloka_secret
MINIO_ACCESS_KEY=svaraloka
MINIO_SECRET_KEY=svaraloka_secret
EOF
    echo "  ✅ Created .env (set your OPENAI_API_KEY if needed)"
fi

# Start infrastructure
echo ""
echo "🐳 Starting Docker infrastructure..."
docker compose up -d postgres redis qdrant minio prometheus grafana

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 10

echo ""
echo "================================================"
echo "✅ Dev setup complete!"
echo ""
echo "  Start all services:  docker compose up --build -d"
echo "  Frontend dev:        cd services/frontend && npm run dev"
echo "  API docs:            http://localhost:8000/docs"
echo "  MinIO console:       http://localhost:9001"
echo "  Grafana:             http://localhost:3001"
echo "  Qdrant:              http://localhost:6333/dashboard"
echo ""
echo "🕉️  Happy meditating!"
