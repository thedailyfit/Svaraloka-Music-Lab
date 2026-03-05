# SVARALOKA MUSIC LAB — Basic Version (Quick Start)

The "Basic Version" strips away the heavy GPU requirements (MusicGen) and complex data pipelines (Redis Streams, Feature Stores). It gives you a lightweight, fully functional MVP (Minimum Viable Product) that you can run on a standard laptop or deploy to free/cheap cloud tiers.

## Core Features Included in Basic Version:
1. **Procedural Soundscape Engine** (Infinite, never-repeating generative music)
2. **AI Meditation Advisor** (RAG-powered conversational agent via OpenAI)
3. **Binaural Beat Engine** (Brainwave entrainment generation)
4. **Full UI** (Next.js frontend with Infinite Player, Guided Breathing, and Advisor chat)
5. **Core Database** (PostgreSQL for users/metadata)

---

## 💻 How to Run Locally

We have created a dedicated Docker Compose file tailored for the basic version (`docker-compose.basic.yml`). It skips the ML containers like `music-generator` and `analysis-worker`.

**1. Set your OpenAI Key (Optional but needed for AI Advisor)**
```bash
export OPENAI_API_KEY="your-sk-key-here"
# On Windows PowerShell: $env:OPENAI_API_KEY="your-sk-key-here"
```

**2. Start the Basic Stack**
```bash
docker compose -f docker-compose.basic.yml up --build -d
```
*This will spin up `postgres`, `redis`, `qdrant`, `api-gateway`, `binaural-engine`, and `agent`.*

**3. Run the Frontend**
Open a new terminal window:
```bash
cd frontend/web
npm install
npm run dev
```

**4. View the App**
Go to `http://localhost:3000` in your browser.

---

## ☁️ How to Deploy the Basic Version (MVP)

You can launch this Basic Version to the public over a weekend for less than $20/month using PaaS (Platform as a Service) providers.

### Step 1: Frontend (Vercel) - *Cost: Free*
1. Push your repository to GitHub.
2. Go to [Vercel.com](https://vercel.com) and click **"Add New Project"**.
3. Import your GitHub repository.
4. Set the **Root Directory** to `frontend/web`.
5. Click **Deploy**. Vercel will host your Next.js app on a global CDN and give you a live HTTPS URL.

### Step 2: Database (Supabase) - *Cost: Free*
1. Go to [Supabase.com](https://supabase.com) and create a new project.
2. Under project settings, find your **PostgreSQL Database URL**.
3. (Optional for later) You will also use Supabase Storage to replace MinIO if you start letting users save generated MP3s.

### Step 3: Backend Services (Railway.app) - *Cost: ~$5/month*
1. Go to [Railway.app](https://railway.app) and click **"New Project"**.
2. Select **"Deploy from GitHub repo"**.
3. Railway allows you to split a monorepo into multiple services. You will deploy two services:
   - **Service A (API Gateway):** Set the root directory to `services/api-gateway`.
   - **Service B (AI Agent):** Set the root directory to `services/agent`.
4. Add your **Environment Variables** in the Railway dashboard for each service:
   - `DATABASE_URL`: Add the Supabase Postgres URL you got in Step 2.
   - `OPENAI_API_KEY`: Add your OpenAI Key to the Agent service.

### Step 4: Update Frontend Environment
1. In Vercel, go to your project **Settings > Environment Variables**.
2. Add `NEXT_PUBLIC_API_URL` and set it to the live Railway URL of your API Gateway (e.g., `https://api-gateway-production.up.railway.app`).
3. Redeploy your frontend in Vercel.

**Done.** Your basic version is now live on the internet serving infinite procedural meditation soundscapes. When you are ready for the GPU-heavy generation, you can incrementally spin up AWS instances for the `music-generator` microservice.
