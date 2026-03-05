'use client'

import { useState, useEffect, useRef } from 'react'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Track {
    id: string
    title: string
    duration: number
    bpm: number
    mood_tags: string[]
    tags: string[]
    category: string
    method: string
    created_at: string
}

export default function LibraryPage() {
    const [tracks, setTracks] = useState<Track[]>([])
    const [loading, setLoading] = useState(true)
    const [filter, setFilter] = useState('')
    const [playing, setPlaying] = useState<string | null>(null)
    const audioRef = useRef<HTMLAudioElement | null>(null)

    useEffect(() => {
        fetchTracks()
    }, [])

    async function fetchTracks() {
        try {
            const res = await fetch(`${API_URL}/api/tracks?limit=50`)
            const data = await res.json()
            setTracks(data.tracks || [])
        } catch (e) {
            console.error('Failed to fetch tracks:', e)
        } finally {
            setLoading(false)
        }
    }

    const filteredTracks = tracks.filter(t =>
        t.title?.toLowerCase().includes(filter.toLowerCase()) ||
        t.mood_tags?.some(tag => tag.toLowerCase().includes(filter.toLowerCase())) ||
        t.category?.toLowerCase().includes(filter.toLowerCase())
    )

    function formatDuration(seconds: number): string {
        const m = Math.floor(seconds / 60)
        const s = Math.floor(seconds % 60)
        return `${m}:${s.toString().padStart(2, '0')}`
    }

    return (
        <div className="animate-in">
            <section style={{ marginBottom: '32px' }}>
                <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: '8px' }}>
                    🎵 Meditation Library
                </h1>
                <p style={{ color: 'var(--text-secondary)' }}>
                    Browse and discover meditation music from our collection.
                </p>
            </section>

            {/* Search & Filter */}
            <div style={{ marginBottom: '24px', display: 'flex', gap: '12px' }}>
                <input
                    type="text"
                    className="form-input"
                    placeholder="Search by title, mood, or category..."
                    value={filter}
                    onChange={e => setFilter(e.target.value)}
                    style={{ maxWidth: '400px' }}
                />
                <button className="btn btn-secondary" onClick={fetchTracks}>
                    🔄 Refresh
                </button>
            </div>

            {/* Track List */}
            {loading ? (
                <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-muted)' }}>
                    <div className="loading-pulse" style={{ fontSize: '2rem' }}>🎵</div>
                    <p style={{ marginTop: '12px' }}>Loading library...</p>
                </div>
            ) : filteredTracks.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '60px' }}>
                    <div style={{ fontSize: '3rem', marginBottom: '16px' }}>📭</div>
                    <h3 style={{ marginBottom: '8px' }}>No tracks yet</h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '20px' }}>
                        Generate some music or upload tracks to get started.
                    </p>
                    <a href="/generator" className="btn btn-primary">✨ Generate Music</a>
                </div>
            ) : (
                <div className="track-list">
                    {filteredTracks.map((track) => (
                        <div key={track.id} className="track-item" onClick={() => setPlaying(track.id)}>
                            <div className="track-play">
                                {playing === track.id ? '⏸' : '▶'}
                            </div>
                            <div className="track-info">
                                <div className="track-name">{track.title}</div>
                                <div className="track-tags">
                                    {track.mood_tags?.slice(0, 3).map((tag, i) => (
                                        <span key={i} className="tag">{tag}</span>
                                    ))}
                                    {track.method && (
                                        <span className="tag" style={{
                                            background: 'rgba(34, 197, 94, 0.15)',
                                            color: 'var(--accent-green)'
                                        }}>
                                            {track.method}
                                        </span>
                                    )}
                                </div>
                            </div>
                            <div className="track-duration">
                                {track.bpm ? `${Math.round(track.bpm)} BPM` : ''}
                            </div>
                            <div className="track-duration">
                                {formatDuration(track.duration)}
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Stats */}
            <div style={{
                marginTop: '32px',
                padding: '16px',
                background: 'var(--bg-glass)',
                borderRadius: 'var(--radius-md)',
                display: 'flex',
                gap: '32px',
                fontSize: '0.85rem',
                color: 'var(--text-muted)',
            }}>
                <span>Total: {tracks.length} tracks</span>
                <span>Showing: {filteredTracks.length}</span>
            </div>
        </div>
    )
}
