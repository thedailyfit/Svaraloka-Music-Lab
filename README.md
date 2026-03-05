# 🎵 Svaraloka Music Lab

**AI-Powered Meditation Music Platform**

> *Svaraloka* — the realm of sound. An intelligent platform for generating, organizing, and recommending instrumental meditation music using AI.

---

## 🏗️ Architecture

```
                           USERS
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
   Web App             Mobile App           External API
   (Next.js)           (Flutter)            (REST/JWT)
                             │
                             ▼
              ┌──────────────────────────────┐
              │     API GATEWAY LAYER         │
              │  Auth • Routing • Rate Limit  │
              └──────────┬───────────────────┘
                         │
        ┌────────────────┼────────────────────┐
        │                │                    │
        ▼                ▼                    ▼
 MUSIC LIBRARY      AI ADVISOR          GENERATION API
   (metadata)       (LLM agent)         (music create)
        │                │                    │
        └────────┬───────┴──────────┬─────────┘
                 ▼                  ▼
       RECOMMENDATION          SESSION ENGINE
       ENGINE (Spotify)        (meditation flow)
       ┌─────────────┐
       │ Collaborative│        collab + content +
       │ Content-Based│        context filtering
       │ Context-Aware│
       └──────┬──────┘
              ▼
       VECTOR SEARCH ENGINE (Qdrant)
              │
              ▼
       EMBEDDING ENGINE (CLAP / AudioCLIP / MFCC)
              │
              ▼
       MUSIC INTELLIGENCE ENGINE
       (Librosa • key • tempo • emotion • instruments)
              │
              ▼
       MUSIC GENERATION CLUSTER
       (MusicGen • Riffusion • Fallback Synth)
              │
              ▼
       AUDIO RENDERING ENGINE
       (Binaural • Spatial Audio • Nature • Chakra)
              │
              ▼
       PERSONALIZATION ENGINE
       (user events • mood • preferences • learning)
              │
              ▼
       DATA PIPELINE (Redis Streams)
       (EventBus • FeatureStore • Orchestrator)
              │
     ┌────────┼────────┬────────┐
     ▼        ▼        ▼        ▼
 PostgreSQL  Qdrant   MinIO   Redis
 (metadata) (vectors) (S3)   (queue)
              │
              ▼
       ML TRAINING INFRASTRUCTURE
       (PyTorch • HuggingFace • scan→embed→tune)
              │
              ▼
       ANALYTICS SYSTEM
       (user behavior • popular tracks • mood trends)

 AI MODELS: MusicGen │ Riffusion │ CLAP │ AudioCLIP │ LLM
 AI ENGINES: Intelligence │ Embedding │ Recommendation │
             Generation │ Binaural │ Session │ Personalization
```

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎶 **Music Library** | Upload, store, and organize meditation music with auto-extracted metadata |
| ♾️ **Infinite Soundscape Engine** | Procedural 6-layer synthesis (drone, pad, texture, nature, binaural, melody) |
| 🧠 **AI Music Generator** | Generate meditation music from text prompts (MusicGen + Riffusion + fallback) |
| 🎧 **Binaural Beat Engine** | Generate stereo binaural beats for Delta/Theta/Alpha/Beta/Gamma waves |
| 🔍 **Music Intelligence** | Auto-extract key, tempo, spectrum, emotion, instruments, calmness scores |
| 🎯 **Spotify Recommendations** | Hybrid 3-layer system: collaborative + content-based + context-aware |
| 🤖 **AI Meditation Advisor** | Conversational agent with RAG, session building, technique guidance |
| 👤 **Personalization** | User event tracking, mood logging, preference learning, stress monitoring |
| 📊 **Analytics System** | Popular tracks, mood trends, hourly activity, platform stats |
| 🔄 **Real-Time Adaptive Music** | Biometric-driven music adjustment (heart rate, EEG, breathing) |
| 🌊 **Spatial Audio & Nature** | 3D spatial audio, procedural nature sounds, chakra frequencies |
| 📡 **Data Pipeline** | Redis Streams event bus, feature store, pipeline orchestration |
| 🛡️ **Rate Limiting & Auth** | Sliding window rate limiter, API key + JWT authentication |
| 📋 **Session Builder** | Structured meditation sessions (intro → deep → return) |
| 📈 **Monitoring** | Prometheus metrics + Grafana dashboards |

### Music Focus (Instrumental Only)
- Meditation & Ambient
- Healing Frequency & Chakra Music
- Binaural Beats
- Nature Ambience
- Motivational Background

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for frontend dev)
- Python 3.11+ (for service dev)

### Local Development

```bash
# 1. Clone the repository
git clone https://github.com/your-org/svaraloka-music-lab.git
cd svaraloka-music-lab

# 2. Run dev setup
chmod +x scripts/dev_setup.sh
./scripts/dev_setup.sh

# 3. Start all services
docker-compose up --build -d

# 4. Seed sample data
chmod +x scripts/seed_dataset.sh
./scripts/seed_dataset.sh

# 5. Open the app
# Frontend:    http://localhost:3000
# API Gateway: http://localhost:8000
# API Docs:    http://localhost:8000/docs
# MinIO:       http://localhost:9001
# Grafana:     http://localhost:3001
# Prometheus:  http://localhost:9090
# Qdrant:      http://localhost:6333/dashboard
```

---

## 📡 API Endpoints

### API Gateway (`http://localhost:8000`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/tracks` | List all tracks |
| `GET` | `/api/tracks/{id}` | Get track details |
| `POST` | `/api/upload` | Upload audio file |
| `POST` | `/api/generate` | Generate music from prompt |
| `POST` | `/api/generate-binaural` | Generate binaural beat |
| `POST` | `/api/recommend` | Get AI recommendations |
| `POST` | `/api/chat` | Chat with AI advisor |
| `POST` | `/api/sessions` | Create meditation session |
| `GET` | `/api/admin/tracks` | Admin: list all tracks |
| `PUT` | `/api/admin/tracks/{id}` | Admin: update track metadata |
| `DELETE` | `/api/admin/tracks/{id}` | Admin: delete track |

### Request/Response Examples

**Generate Music:**
```json
POST /api/generate
{
  "prompt": "Calm ambient meditation music with theta binaural beat and soft pads",
  "duration": 60,
  "format": "wav"
}
→ { "task_id": "abc-123", "status": "processing" }
```

**Generate Binaural Beat:**
```json
POST /api/generate-binaural
{
  "base_frequency": 200,
  "beat_frequency": 6,
  "duration": 300,
  "wave_type": "theta"
}
→ { "file_url": "/storage/binaural/theta_200hz_6hz.wav" }
```

**Recommend Music:**
```json
POST /api/recommend
{
  "query": "I want music for deep meditation and anxiety relief",
  "limit": 5
}
→ { "tracks": [...], "explanation": "Based on your need for..." }
```

---

## 🧩 Repository Structure

```
svaraloka-music-lab/
├── README.md
├── docker-compose.yml
├── infra/
│   ├── k8s/                    # Kubernetes manifests
│   └── monitoring/             # Prometheus & Grafana configs
├── services/
│   ├── api-gateway/            # FastAPI gateway (auth, rate limit)
│   ├── music-generator/        # AI music generation
│   ├── binaural-engine/        # Binaural beat generation
│   ├── ingest-service/         # Audio upload & processing
│   ├── analysis-worker/        # Audio feature analysis
│   ├── recommendation-engine/  # AI recommendations
│   ├── agent/                  # Conversational AI advisor
│   ├── admin-dashboard/        # Admin API
│   └── frontend/               # Next.js web application
├── libs/
│   ├── audio_utils/            # Audio I/O + Music Intelligence Engine
│   ├── embedding_utils/        # Embedding generation & Qdrant
│   ├── rag_utils/              # RAG pipeline utilities
│   ├── music_generation/       # MusicGen + Riffusion + fallback
│   ├── frequency_tools/        # Binaural & frequency utilities
│   ├── personalization/        # User tracking, mood, preferences
│   ├── recommendation/         # Spotify-style 3-layer recommender
│   ├── pipeline/               # EventBus, FeatureStore, Orchestrator
│   ├── adaptive/               # Real-time biometric music controller
│   └── future_modules/         # Spatial audio, nature, chakra, journey
├── frontend/
│   └── web/                    # Next.js web application
├── scripts/
│   ├── dev_setup.sh
│   ├── seed_dataset.sh
│   ├── train_model.sh
│   ├── train_pipeline.py       # 5-phase dataset training pipeline
│   └── generate_music.sh
└── ci/
    └── github-actions.yml
```

---

## 🔧 Model Requirements

| Model | Purpose | Required? |
|-------|---------|-----------|
| **MusicGen** (Meta Audiocraft) | AI music generation | Optional (fallback available) |
| **Riffusion** (Stable Diffusion) | Spectrogram-based music generation | Optional (fallback available) |
| **CLAP** | Audio-text embeddings | Optional (MFCC fallback) |
| **AudioCLIP** | Audio-image-text embeddings | Optional (MFCC fallback) |
| **OpenAI GPT / Llama** | LLM for agent & recommendations | Optional (placeholder responses) |

> The platform works without GPU or API keys using built-in fallback generators.

---

## ⚠️ Safety & Disclaimers

> **BINAURAL BEAT WARNING**: Binaural beats produce auditory stimulation that can affect brainwave patterns. Use responsibly.

- ❌ **Epilepsy Risk**: Persons with epilepsy or seizure disorders should consult a physician before using binaural beats.
- ❌ **Not Medical Advice**: This platform does not provide medical advice. Meditation music is for relaxation purposes only.
- ✅ **Disable Option**: All binaural audio features can be disabled in user settings.
- 🎧 **Headphones Required**: Binaural beats require stereo headphones to be effective.

---

## 🗺️ Roadmap

### Current (v1.0)
- [x] Music library with metadata extraction
- [x] AI music generator (fallback + MusicGen)
- [x] Binaural beat engine
- [x] Vector embedding pipeline
- [x] AI recommendation agent
- [x] Session builder
- [x] Admin dashboard
- [x] Docker deployment

### Future
- [ ] Adaptive meditation music (real-time mood detection)
- [ ] EEG integration (Muse, OpenBCI)
- [ ] Heart rate sync music generation
- [ ] Spatial audio (Ambisonics/Dolby Atmos)
- [ ] AI meditation journey generator
- [ ] Nature soundscape engine
- [ ] Music marketplace
- [ ] Plugin API for third-party integrations
- [ ] Mobile offline generation (Flutter)
- [ ] Personalized meditation AI profiles

---

## 🧪 Testing

```bash
# Run all service tests
docker-compose exec api-gateway pytest
docker-compose exec music-generator pytest

# API smoke test
curl http://localhost:8000/api/health

# Generate a test binaural beat
curl -X POST http://localhost:8000/api/generate-binaural \
  -H "Content-Type: application/json" \
  -d '{"base_frequency": 200, "beat_frequency": 6, "duration": 10}'
```

---

## 📦 Deployment

### Docker Compose (Development)
```bash
docker-compose up --build -d
```

### Kubernetes (Production)
```bash
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/
```

---

## 📄 License

MIT License — See [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>🕉️ Svaraloka Music Lab</strong><br>
  <em>Where AI meets meditation through sound</em>
</p>
