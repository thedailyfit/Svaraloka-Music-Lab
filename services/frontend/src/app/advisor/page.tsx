'use client'
import { useState, useRef, useEffect } from 'react'
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
interface Msg { role: 'user' | 'assistant'; content: string }

const PROMPTS = [
    'I want music for deep meditation and anxiety relief',
    'Recommend theta wave music for creativity',
    'What frequencies help with sleep?',
    'Create a 30-minute meditation session plan',
]

export default function AdvisorPage() {
    const [msgs, setMsgs] = useState<Msg[]>([{
        role: 'assistant',
        content: '🕉️ Welcome! I can help with meditation music recommendations, frequency advice, and session planning. How can I help?'
    }])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const [sid, setSid] = useState<string | null>(null)
    const [freqs, setFreqs] = useState<any[]>([])
    const endRef = useRef<HTMLDivElement>(null)

    useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs])

    async function send(text?: string) {
        const m = text || input
        if (!m.trim()) return
        setMsgs(p => [...p, { role: 'user', content: m }])
        setInput(''); setLoading(true)
        try {
            const r = await fetch(`${API}/api/chat`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: m, session_id: sid }),
            })
            const d = await r.json()
            setSid(d.session_id); setFreqs(d.suggested_frequencies || [])
            setMsgs(p => [...p, { role: 'assistant', content: d.response || 'Please try again.' }])
        } catch {
            setMsgs(p => [...p, { role: 'assistant', content: 'Service unavailable. Please ensure backend is running.' }])
        } finally { setLoading(false) }
    }

    return (
        <div className="animate-in">
            <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: '8px' }}>🤖 AI Meditation Advisor</h1>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '24px' }}>Chat with our AI for personalized music recommendations.</p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: '24px' }}>
                <div className="chat-container">
                    <div className="chat-messages">
                        {msgs.map((msg, i) => (
                            <div key={i} className={`message ${msg.role}`}>
                                {msg.content.split('\n').map((l, j) => <span key={j}>{l}{j < msg.content.split('\n').length - 1 && <br />}</span>)}
                            </div>
                        ))}
                        {loading && <div className="message assistant loading-pulse">🧠 Thinking...</div>}
                        <div ref={endRef} />
                    </div>
                    <div className="chat-input-row">
                        <input className="form-input" placeholder="Ask about meditation music..." value={input}
                            onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && send()} disabled={loading} />
                        <button className="btn btn-primary" onClick={() => send()} disabled={loading || !input.trim()}>Send</button>
                    </div>
                    <div className="prompt-suggestions">
                        {PROMPTS.map((p, i) => <button key={i} className="prompt-chip" onClick={() => send(p)} disabled={loading}>{p}</button>)}
                    </div>
                </div>
                <div>
                    {freqs.length > 0 && (
                        <div className="card" style={{ padding: '20px', marginBottom: '16px' }}>
                            <h4 style={{ marginBottom: '12px', fontSize: '0.9rem' }}>🎵 Suggested Frequencies</h4>
                            {freqs.map((f, i) => (
                                <div key={i} style={{ marginBottom: '10px', fontSize: '0.85rem' }}>
                                    <strong>{f.name}</strong> ({f.frequency}Hz)<br />
                                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.75rem' }}>{f.purpose}</span>
                                </div>
                            ))}
                        </div>
                    )}
                    <div className="card" style={{ padding: '20px' }}>
                        <h4 style={{ marginBottom: '12px', fontSize: '0.9rem' }}>💡 Tips</h4>
                        <ul style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.8, paddingLeft: '16px' }}>
                            <li>Describe your mood or goal</li>
                            <li>Ask about specific frequencies</li>
                            <li>Request session planning</li>
                            <li>Explore chakra frequencies</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    )
}
