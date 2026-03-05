# SVARALOKA MUSIC LAB - Complete Beginner's Deployment Guide

This guide will walk you through exactly how to take your code from your computer and put it onto the internet step-by-step using free and low-cost tools.

## Step 1: Push Your Code to GitHub (Storage)
GitHub is where your code lives online so that other services can read it and deploy it.

1. Go to [GitHub.com](https://github.com) and create a free account.
2. Click the `+` icon in the top right and select **New repository**.
3. Name it `svaraloka-music-lab` (or whatever you prefer). Keep it Private or Public. Click **Create repository**.
4. Open your terminal/command prompt on your computer, navigate to your project folder (`d:\Svaraloka Music Lab`), and run these commands:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/svaraloka-music-lab.git
   git push -u origin main
   ```
   *(Note: Replace the URL with the one GitHub provides you on the repository page).*

---

## Step 2: Set up Supabase (Database)
Supabase is your online PostgreSQL database. It stores user data and settings.

1. Go to [Supabase.com](https://supabase.com) and click **Start your project** to create a free account (you can sign in with GitHub).
2. Click **New Project**, select an organization (it can be your name), name the project `svaraloka-db`, and create a strong database password. Keep this password safe!
3. Choose a region close to you and click **Create new project** (it takes a few minutes to set up).
4. Once ready, click the **Settings** gear icon (bottom left) ➔ **Database**.
5. Scroll down to **Connection String** ➔ **URI**.
6. Copy that URL. It will look something like:
   `postgresql://postgres:[YOUR-PASSWORD]@db.xxxxxx.supabase.co:5432/postgres`
   *You will need this URL for the backend.*

---

## Step 3: Deploy the Backend to Railway (API & AI Generation)
Railway is where your Python code (FastAPI, Procedural Engine, AI Advisor) lives and runs.

1. Go to [Railway.app](https://railway.app) and sign up using your GitHub account.
2. Click **New Project** ➔ **Deploy from GitHub repo**.
3. Select your `svaraloka-music-lab` repository.
4. **Important Step:** Railway needs to build from the root of the repository to access the shared libraries (`libs/` folder).
   - Go to the new Railway service settings.
   - Go to **Settings > Build > Builder** and select **Dockerfile**.
   - Go to **Settings > Build > Root Directory** and leave it **empty** (or `/`).
   - Go to **Settings > Build > Dockerfile Path** and type: `services/api-gateway/Dockerfile`
5. Go to the **Variables** tab for this service and click **New Variable**. Add your Supabase URL from Step 2:
   - `VARIABLE NAME:` `DATABASE_URL`
   - `VALUE:` `postgresql://postgres:YOUR_PASSWORD_HERE@db.xxxxxx.supabase.co:5432/postgres`
6. Click **Deploy**. Railway will now build and host your backend. Once it is done, go to the **Settings** tab and click **Generate Domain**.
   - Copy this new URL! (e.g., `svaraloka-apigateway.up.railway.app`). You need this for the frontend!

*(Note: You can repeat this process (New Project -> Deploy from Github Repo -> Root Dir: `/services/agent`) if you want the AI Advisor running as a separate service).*

---

## Step 4: Deploy the Frontend to Vercel (Web App)
Vercel is where your Next.js web application (the UI that users see) is hosted.

1. Go to [Vercel.com](https://vercel.com) and sign up using your GitHub account.
2. Click **Add New** ➔ **Project**.
3. Find your `svaraloka-music-lab` repository and click **Import**.
4. **Important Step:** Open the **Root Directory** setting and click **Edit**. Select the `frontend/web` folder and save.
5. Open the **Environment Variables** section and add the connection to your new Railway backend:
   - `Name:` `NEXT_PUBLIC_API_URL`
   - `Value:` `https://[YOUR_RAILWAY_URL_FROM_STEP_3]` (Make sure it starts with `https://`)
6. Click **Deploy**. Vercel will build the React app and give you a live webpage URL.

---

## 🎉 You're Live!
Your users can now visit the Vercel URL to browse the site, use the Infinite Player, and talk to the RAG Advisor, which will communicate securely with your Railway backend and save data to your Supabase database!
