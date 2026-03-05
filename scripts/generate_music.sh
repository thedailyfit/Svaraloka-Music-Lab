#!/bin/bash
# Svaraloka Music Lab - Generate Music CLI
set -e

API_URL="${API_URL:-http://localhost:8000}"

usage() {
    echo "🕉️  Svaraloka Music Lab - Music Generator CLI"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -p, --prompt TEXT       Music generation prompt (required)"
    echo "  -d, --duration SECONDS  Duration in seconds (default: 30)"
    echo "  -t, --type TYPE         Generation type: music|binaural (default: music)"
    echo "  -f, --frequency FREQ    Base frequency for binaural (default: 200)"
    echo "  -b, --beat FREQ         Beat frequency for binaural (default: 6)"
    echo "  -w, --wave TYPE         Wave type: delta|theta|alpha|beta|gamma"
    echo "  -o, --output FILE       Output file path"
    echo "  -h, --help              Show this help"
    echo ""
    echo "Examples:"
    echo "  $0 -p 'Calm ambient meditation music' -d 60"
    echo "  $0 -t binaural -w theta -d 300"
    echo "  $0 -p 'Chakra healing frequencies' -d 120 -o output.wav"
    exit 0
}

TYPE="music"
DURATION=30
PROMPT=""
BASE_FREQ=200
BEAT_FREQ=6
WAVE_TYPE="theta"
OUTPUT=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--prompt) PROMPT="$2"; shift 2 ;;
        -d|--duration) DURATION="$2"; shift 2 ;;
        -t|--type) TYPE="$2"; shift 2 ;;
        -f|--frequency) BASE_FREQ="$2"; shift 2 ;;
        -b|--beat) BEAT_FREQ="$2"; shift 2 ;;
        -w|--wave) WAVE_TYPE="$2"; shift 2 ;;
        -o|--output) OUTPUT="$2"; shift 2 ;;
        -h|--help) usage ;;
        *) echo "Unknown option: $1"; usage ;;
    esac
done

if [ "$TYPE" = "music" ]; then
    if [ -z "$PROMPT" ]; then
        echo "❌ Prompt is required for music generation. Use -p 'your prompt'"
        exit 1
    fi

    echo "🎵 Generating music: '$PROMPT' (${DURATION}s)..."
    RESPONSE=$(curl -s -X POST "$API_URL/api/generate" \
        -H "Content-Type: application/json" \
        -d "{\"prompt\": \"$PROMPT\", \"duration\": $DURATION}")

    echo "$RESPONSE" | python3 -m json.tool
    echo ""
    echo "✅ Generation task submitted. Check status via API."

elif [ "$TYPE" = "binaural" ]; then
    echo "🎧 Generating binaural beat: $WAVE_TYPE wave (base: ${BASE_FREQ}Hz, beat: ${BEAT_FREQ}Hz, ${DURATION}s)..."
    RESPONSE=$(curl -s -X POST "$API_URL/api/generate-binaural" \
        -H "Content-Type: application/json" \
        -d "{\"base_frequency\": $BASE_FREQ, \"beat_frequency\": $BEAT_FREQ, \"duration\": $DURATION, \"wave_type\": \"$WAVE_TYPE\"}")

    echo "$RESPONSE" | python3 -m json.tool

    if [ -n "$OUTPUT" ]; then
        FILE_URL=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_url',''))" 2>/dev/null)
        if [ -n "$FILE_URL" ]; then
            curl -s "$API_URL$FILE_URL" -o "$OUTPUT"
            echo "✅ Saved to $OUTPUT"
        fi
    fi
fi
