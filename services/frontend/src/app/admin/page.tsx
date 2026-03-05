'use client'
import { useState, useEffect } from 'react'
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function AdminPage() {
    const [stats, setStats] = useState<any>(null)
    const [tracks, setTracks] = useState<any[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => { load() }, [])

    async function load() {
        setLoading(true)
        try {
            const [sRes, tRes] = await Promise.all([
                fetch(`${API}/api/admin/tracks`).then(r => r.json()).catch(() => ({ tracks: [] })),
                fetch(`${API}/api/health`).then(r => r.json()).catch(() => null),
            ])
            setTracks(sRes.tracks || [])
            setStats(tRes)
        } catch { } finally { setLoading(false) }
    }

    async function deleteTrack(id: string) {
        if (!confirm('Delete this track?')) return
        try {
            await fetch(`${API}/api/admin/tracks/${id}`, { method: 'DELETE' })
            setTracks(t => t.filter(x => x.id !== id))
        } catch { }
    }

    return (
        <div className="animate-in">
            <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: '8px' }}>🛡️ Admin Dashboard</h1>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '24px' }}>Manage tracks, view system stats, and monitor services.</p>

            {/* Stats */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '32px' }}>
                {[
                    { label: 'Total Tracks', value: tracks.length, icon: '🎵' },
                    { label: 'Generated', value: tracks.filter(t => t.method !== 'upload').length, icon: '✨' },
                    { label: 'Uploaded', value: tracks.filter(t => t.method === 'upload').length, icon: '📤' },
                    { label: 'API Status', value: stats ? 'Online' : 'Offline', icon: stats ? '🟢' : '🔴' },
                ].map((s, i) => (
                    <div key={i} className="card" style={{ textAlign: 'center', padding: '20px' }}>
                        <div style={{ fontSize: '1.5rem', marginBottom: '8px' }}>{s.icon}</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{s.value}</div>
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{s.label}</div>
                    </div>
                ))}
            </div>

            {/* Track Management */}
            <div className="section">
                <h2 style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>📋 Track Management</span>
                    <button className="btn btn-secondary" onClick={load} style={{ fontSize: '0.85rem' }}>🔄 Refresh</button>
                </h2>
                {loading ? (
                    <div className="loading-pulse" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>Loading...</div>
                ) : tracks.length === 0 ? (
                    <p style={{ color: 'var(--text-muted)', padding: '40px', textAlign: 'center' }}>No tracks in database.</p>
                ) : (
                    <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
                            <thead>
                                <tr style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                                    {['Title', 'Category', 'Method', 'Duration', 'BPM', 'Moods', 'Actions'].map(h => (
                                        <th key={h} style={{ padding: '12px 16px', textAlign: 'left', color: 'var(--text-muted)', fontWeight: 500 }}>{h}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {tracks.map(t => (
                                    <tr key={t.id} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                                        <td style={{ padding: '12px 16px', fontWeight: 600 }}>{t.title}</td>
                                        <td style={{ padding: '12px 16px' }}><span className="tag">{t.category || 'meditation'}</span></td>
                                        <td style={{ padding: '12px 16px' }}><span className="tag alpha">{t.method}</span></td>
                                        <td style={{ padding: '12px 16px', color: 'var(--text-muted)' }}>{Math.round(t.duration || 0)}s</td>
                                        <td style={{ padding: '12px 16px', color: 'var(--text-muted)' }}>{Math.round(t.bpm || 0)}</td>
                                        <td style={{ padding: '12px 16px' }}>
                                            {(t.mood_tags || []).slice(0, 2).map((m: string, i: number) => <span key={i} className="tag" style={{ marginRight: '4px' }}>{m}</span>)}
                                        </td>
                                        <td style={{ padding: '12px 16px' }}>
                                            <button className="btn btn-secondary" style={{ padding: '4px 12px', fontSize: '0.75rem' }} onClick={() => deleteTrack(t.id)}>🗑️</button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {/* Service Links */}
            <div className="section">
                <h2>🔗 Service Links</h2>
                <div className="feature-grid">
                    {[
                        { name: 'API Docs', url: `${API}/docs`, icon: '📖' },
                        { name: 'MinIO Console', url: 'http://localhost:9001', icon: '💾' },
                        { name: 'Grafana', url: 'http://localhost:3001', icon: '📊' },
                        { name: 'Prometheus', url: 'http://localhost:9090', icon: '📈' },
                        { name: 'Qdrant Dashboard', url: 'http://localhost:6333/dashboard', icon: '🔍' },
                    ].map((s, i) => (
                        <a key={i} href={s.url} target="_blank" rel="noopener" className="feature-item" style={{ cursor: 'pointer' }}>
                            <div className="feature-emoji">{s.icon}</div>
                            <div><h4>{s.name}</h4><p>{s.url}</p></div>
                        </a>
                    ))}
                </div>
            </div>
        </div>
    )
}
