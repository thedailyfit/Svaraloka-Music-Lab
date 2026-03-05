'use client';

import { useState, useEffect } from 'react';
import AppShell, { playTrack } from '@/components/AppShell';
import { getTracks, uploadTrack } from '@/lib/api';

interface Track {
    id: string;
    title: string;
    file_url?: string;
    file_size?: number;
    status?: string;
    category?: string;
    mood_tags?: string[];
    created_at?: string;
}

export default function LibraryPage() {
    const [tracks, setTracks] = useState<Track[]>([]);
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);
    const [filter, setFilter] = useState('all');

    const load = () => {
        setLoading(true);
        getTracks(100)
            .then((r) => setTracks(r.tracks || []))
            .catch(() => setTracks([]))
            .finally(() => setLoading(false));
    };

    useEffect(load, []);

    const onUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;
        setUploading(true);
        try {
            await uploadTrack(file, file.name);
            load();
        } catch (err) {
            alert('Upload failed');
        }
        setUploading(false);
        e.target.value = '';
    };

    const filtered = filter === 'all' ? tracks : tracks.filter((t) => t.status === filter);

    return (
        <AppShell>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <div>
                    <h1>Music Library</h1>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                        {tracks.length} track{tracks.length !== 1 ? 's' : ''} in your library
                    </p>
                </div>
                <div style={{ display: 'flex', gap: '0.75rem' }}>
                    <label className="btn btn-primary" style={{ cursor: 'pointer' }}>
                        {uploading ? <span className="spinner" /> : '⬆ Upload'}
                        <input type="file" accept="audio/*" hidden onChange={onUpload} />
                    </label>
                    <button className="btn btn-secondary" onClick={load}>🔄 Refresh</button>
                </div>
            </div>

            {/* Filters */}
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.25rem' }}>
                {['all', 'uploaded', 'analyzed'].map((f) => (
                    <button
                        key={f}
                        className={`btn ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setFilter(f)}
                        style={{ textTransform: 'capitalize', fontSize: '0.8rem', padding: '0.4rem 1rem' }}
                    >
                        {f}
                    </button>
                ))}
            </div>

            {loading ? (
                <div style={{ textAlign: 'center', padding: '3rem' }}><div className="spinner" style={{ margin: '0 auto' }} /></div>
            ) : filtered.length === 0 ? (
                <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
                    <p style={{ color: 'var(--text-muted)' }}>No tracks yet. Upload audio or generate music to get started.</p>
                </div>
            ) : (
                <div className="card-grid">
                    {filtered.map((t) => (
                        <div key={t.id} className="card fade-in">
                            <h3 style={{ fontSize: '1rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {t.title || 'Untitled'}
                            </h3>
                            <div style={{ margin: '0.5rem 0', display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                                {t.status && <span className={`tag ${t.status === 'analyzed' ? 'tag-teal' : ''}`}>{t.status}</span>}
                                {t.category && <span className="tag-gold tag">{t.category}</span>}
                                {(t.mood_tags || []).slice(0, 3).map((m) => <span key={m} className="tag">{m}</span>)}
                            </div>
                            {t.file_size && (
                                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                    {(t.file_size / 1024 / 1024).toFixed(1)} MB
                                </p>
                            )}
                            <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem' }}>
                                {t.file_url && (
                                    <button
                                        className="btn btn-primary"
                                        style={{ fontSize: '0.8rem', padding: '0.35rem 0.75rem' }}
                                        onClick={() => playTrack({ title: t.title, file_url: t.file_url })}
                                    >
                                        ▶ Play
                                    </button>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </AppShell>
    );
}
