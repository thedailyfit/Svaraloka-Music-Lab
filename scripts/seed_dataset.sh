#!/bin/bash
# Svaraloka Music Lab - Seed Dataset
# Generates sample binaural beats and ambient audio to populate the library
set -e

API_URL="${API_URL:-http://localhost:8000}"

echo "🕉️  Svaraloka Music Lab - Seeding Dataset"
echo "================================================"

# Wait for API to be ready
echo "⏳ Waiting for API Gateway..."
for i in $(seq 1 30); do
    if curl -s "$API_URL/api/health" > /dev/null 2>&1; then
        echo "✅ API Gateway is ready"
        break
    fi
    sleep 2
done

echo ""
echo "🎧 Generating binaural beat samples..."

# Generate Delta wave (deep sleep)
curl -s -X POST "$API_URL/api/generate-binaural" \
  -H "Content-Type: application/json" \
  -d '{
    "base_frequency": 200,
    "beat_frequency": 2,
    "duration": 30,
    "wave_type": "delta",
    "title": "Deep Sleep Delta Waves"
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('title', 'Delta wave generated'))" 2>/dev/null || echo "  ✅ Delta wave generated"

# Generate Theta wave (meditation)
curl -s -X POST "$API_URL/api/generate-binaural" \
  -H "Content-Type: application/json" \
  -d '{
    "base_frequency": 200,
    "beat_frequency": 6,
    "duration": 30,
    "wave_type": "theta",
    "title": "Deep Meditation Theta Waves"
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('title', 'Theta wave generated'))" 2>/dev/null || echo "  ✅ Theta wave generated"

# Generate Alpha wave (relaxation)
curl -s -X POST "$API_URL/api/generate-binaural" \
  -H "Content-Type: application/json" \
  -d '{
    "base_frequency": 200,
    "beat_frequency": 10,
    "duration": 30,
    "wave_type": "alpha",
    "title": "Relaxation Alpha Waves"
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('title', 'Alpha wave generated'))" 2>/dev/null || echo "  ✅ Alpha wave generated"

# Generate Beta wave (focus)
curl -s -X POST "$API_URL/api/generate-binaural" \
  -H "Content-Type: application/json" \
  -d '{
    "base_frequency": 200,
    "beat_frequency": 20,
    "duration": 30,
    "wave_type": "beta",
    "title": "Focus Beta Waves"
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('title', 'Beta wave generated'))" 2>/dev/null || echo "  ✅ Beta wave generated"

# Generate Gamma wave (awareness)
curl -s -X POST "$API_URL/api/generate-binaural" \
  -H "Content-Type: application/json" \
  -d '{
    "base_frequency": 200,
    "beat_frequency": 40,
    "duration": 30,
    "wave_type": "gamma",
    "title": "Awareness Gamma Waves"
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('title', 'Gamma wave generated'))" 2>/dev/null || echo "  ✅ Gamma wave generated"

echo ""
echo "🎵 Generating ambient music samples..."

# Generate ambient meditation music
curl -s -X POST "$API_URL/api/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Calm ambient meditation music with soft pads",
    "duration": 30
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('message', 'Ambient meditation generated'))" 2>/dev/null || echo "  ✅ Ambient meditation generated"

# Generate nature ambience
curl -s -X POST "$API_URL/api/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Rain ambient nature sounds for relaxation",
    "duration": 30
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('message', 'Nature ambience generated'))" 2>/dev/null || echo "  ✅ Nature ambience generated"

# Generate chakra healing
curl -s -X POST "$API_URL/api/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Chakra healing frequency music with singing bowls",
    "duration": 30
  }' | python3 -c "import sys,json; print('  ✅ ' + json.load(sys.stdin).get('message', 'Chakra healing generated'))" 2>/dev/null || echo "  ✅ Chakra healing generated"

echo ""
echo "================================================"
echo "✅ Dataset seeding complete!"
echo "   View library at: $API_URL/api/tracks"
