'use client';

import { useState, useRef, useEffect } from 'react';
import AppShell, { playTrack } from '@/components/AppShell';
import { chat } from '@/lib/api';

interface Message {
    role: 'user' | 'assistant';
    content: string;
    tracks?: any[];
    frequencies?: any[];
    techniques?: any[];
    session?: any;
    canGenerate?: boolean;
    generationPrompt?: string;
}

const STARTERS = [
    'I need relaxing music for anxiety',
    'What meditation technique helps with sleep?',
    'Suggest a 30-minute meditation session',
    'Tell me about healing frequencies',
    'Generate calm ambient music at 432Hz',
];

export default function AdvisorPage() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [sessionId, setSessionId] = useState<string | undefined>();
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const send = async (text?: string) => {
        const msg = text || input.trim();
        if (!msg) return;
        setInput('');

        const userMsg: Message = { role: 'user', content: msg };
        setMessages((prev) => [...prev, userMsg]);
        setLoading(true);

        try {
            const r = await chat(msg, sessionId);
            setSessionId(r.session_id);

            const assistantMsg: Message = {
                role: 'assistant',
                content: r.response,
                tracks: r.tracks,
                frequencies: r.suggested_frequencies,
                techniques: r.techniques,
                session: r.suggested_session,
                canGenerate: r.can_generate,
                generationPrompt: r.generation_prompt,
            };
            setMessages((prev) => [...prev, assistantMsg]);
        } catch (err: any) {
            setMessages((prev) => [
                ...prev,
                { role: 'assistant', content: '⚠️ Could not connect to the AI advisor. Make sure the backend is running.' },
            ]);
        }
        setLoading(false);
    };

    const onKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            send();
        }
    };

    return (
        <AppShell>
            <h1>🧘 AI Meditation Advisor</h1>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem', fontSize: '0.9rem' }}>
                Ask me anything about meditation, healing frequencies, music recommendations, or session planning.
            </p>

            <div className="chat-container">
                <div className="chat-messages">
                    {messages.length === 0 && (
                        <div style={{ padding: '2rem 0' }}>
                            <p style={{ color: 'var(--text-muted)', marginBottom: '1rem' }}>Try asking:</p>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                {STARTERS.map((s) => (
                                    <button
                                        key={s}
                                        className="btn btn-secondary"
                                        style={{ textAlign: 'left', fontSize: '0.85rem' }}
                                        onClick={() => send(s)}
                                    >
                                        "{s}"
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {messages.map((m, i) => (
                        <div key={i} className={`chat-message ${m.role}`}>
                            <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>

                            {/* Tracked recommendations */}
                            {m.tracks && m.tracks.length > 0 && (
                                <div style={{ marginTop: '0.75rem' }}>
                                    <strong style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Recommended Tracks:</strong>
                                    {m.tracks.slice(0, 3).map((t: any) => (
                                        <div
                                            key={t.track_id}
                                            style={{
                                                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                                                background: 'rgba(155,109,255,0.08)', padding: '0.4rem 0.75rem',
                                                borderRadius: '8px', marginTop: '0.35rem', fontSize: '0.85rem',
                                            }}
                                        >
                                            <span>{t.title || 'Untitled'}</span>
                                            {t.file_path && (
                                                <button
                                                    className="btn btn-primary"
                                                    style={{ fontSize: '0.7rem', padding: '0.2rem 0.5rem' }}
                                                    onClick={() => playTrack({ title: t.title, file_url: t.file_path })}
                                                >
                                                    ▶
                                                </button>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {/* Frequencies */}
                            {m.frequencies && m.frequencies.length > 0 && (
                                <div style={{ marginTop: '0.5rem', display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
                                    {m.frequencies.map((f: any, j: number) => (
                                        <span key={j} className="tag-gold tag">{f.name} ({f.frequency}Hz)</span>
                                    ))}
                                </div>
                            )}

                            {/* Techniques */}
                            {m.techniques && m.techniques.length > 0 && (
                                <div style={{ marginTop: '0.5rem' }}>
                                    {m.techniques.map((t: any, j: number) => (
                                        <div key={j} style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
                                            <span className="tag-teal tag">{t.name}</span>
                                            <span style={{ color: 'var(--text-muted)', marginLeft: '0.5rem' }}>{t.best_for}</span>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    ))}

                    {loading && (
                        <div className="chat-message assistant">
                            <div className="spinner" />
                        </div>
                    )}
                    <div ref={bottomRef} />
                </div>

                <div className="chat-input-row">
                    <input
                        className="input"
                        placeholder="Ask about meditation, frequencies, or music..."
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={onKeyDown}
                        disabled={loading}
                    />
                    <button
                        className="btn btn-primary"
                        onClick={() => send()}
                        disabled={loading || !input.trim()}
                    >
                        Send
                    </button>
                </div>
            </div>
        </AppShell>
    );
}
