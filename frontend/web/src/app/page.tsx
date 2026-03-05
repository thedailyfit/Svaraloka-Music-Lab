'use client';

import { useState, useEffect } from 'react';
import AppShell from '@/components/AppShell';
import { healthCheck, getTracks } from '@/lib/api';

export default function HomePage() {
    const [health, setHealth] = useState<any>(null);
    const [stats, setStats] = useState({ tracks: 0, services: 0 });

    useEffect(() => {
        healthCheck()
            .then((h) => {
                setHealth(h);
                const svcCount = Object.values(h.services || {}).filter((v) => v === 'ok').length;
                setStats((s) => ({ ...s, services: svcCount }));
            })
            .catch(() => { });
        getTracks(1000)
            .then((r) => setStats((s) => ({ ...s, tracks: r.tracks?.length || 0 })))
            .catch(() => { });
    }, []);

    return (
        <AppShell>
            {/* Hero */}
            <section className="hero fade-in">
                <h1>Svaraloka Music Lab</h1>
                <p>
                    AI-powered meditation music platform. Generate, discover, and experience
                    healing frequencies, binaural beats, and ambient soundscapes.
                </p>
            </section>

            {/* Stats */}
            <div className="stats-row fade-in" style={{ animationDelay: '0.1s' }}>
                <div className="stat-card">
                    <div className="stat-value">{stats.tracks}</div>
                    <div className="stat-label">Tracks in Library</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">10</div>
                    <div className="stat-label">Music Styles</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">7</div>
                    <div className="stat-label">Chakra Frequencies</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">9</div>
                    <div className="stat-label">Solfeggio Tones</div>
                </div>
            </div>

            {/* Feature cards */}
            <h2 style={{ marginBottom: '1rem', marginTop: '2rem' }}>Quick Start</h2>
            <div className="card-grid fade-in" style={{ animationDelay: '0.2s' }}>
                <a href="/generate" className="card" style={{ textDecoration: 'none', color: 'inherit' }}>
                    <h3>✨ Generate Music</h3>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem', fontSize: '0.9rem' }}>
                        Create custom meditation music from a text prompt. Choose frequency, style, and duration.
                    </p>
                    <span className="tag" style={{ marginTop: '0.75rem' }}>MusicGen + Fallback Synthesis</span>
                </a>

                <a href="/library" className="card" style={{ textDecoration: 'none', color: 'inherit' }}>
                    <h3>📚 Browse Library</h3>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem', fontSize: '0.9rem' }}>
                        Explore your uploaded and generated tracks. Stream, download, and view audio features.
                    </p>
                    <span className="tag-teal tag" style={{ marginTop: '0.75rem' }}>Vector Search Enabled</span>
                </a>

                <a href="/advisor" className="card" style={{ textDecoration: 'none', color: 'inherit' }}>
                    <h3>🧘 AI Meditation Advisor</h3>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem', fontSize: '0.9rem' }}>
                        Chat with the AI to get personalized recommendations, learn meditation techniques, and plan sessions.
                    </p>
                    <span className="tag-gold tag" style={{ marginTop: '0.75rem' }}>RAG + LLM Powered</span>
                </a>

                <div className="card">
                    <h3>🎧 Binaural Beats</h3>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem', fontSize: '0.9rem' }}>
                        Generate stereo binaural beats for brainwave entrainment. Delta, Theta, Alpha, Beta, Gamma.
                    </p>
                    <span className="tag-rose tag" style={{ marginTop: '0.75rem' }}>Headphones Required</span>
                </div>
            </div>

            {/* Technology */}
            <h2 style={{ marginBottom: '1rem', marginTop: '2.5rem' }}>Technology Stack</h2>
            <div className="card fade-in" style={{ animationDelay: '0.3s' }}>
                <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap' }}>
                    {[
                        { label: 'MusicGen (Meta)', desc: 'AI Music Generation' },
                        { label: 'Qdrant', desc: 'Vector Search' },
                        { label: 'librosa', desc: 'Audio Analysis' },
                        { label: 'PostgreSQL', desc: 'Metadata Store' },
                        { label: 'MinIO (S3)', desc: 'Audio Storage' },
                        { label: 'Redis', desc: 'Job Queue' },
                        { label: 'FastAPI', desc: 'Microservices' },
                        { label: 'Next.js', desc: 'Frontend' },
                    ].map((t) => (
                        <div key={t.label} style={{ textAlign: 'center', minWidth: 100 }}>
                            <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{t.label}</div>
                            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{t.desc}</div>
                        </div>
                    ))}
                </div>
            </div>
        </AppShell>
    );
}
