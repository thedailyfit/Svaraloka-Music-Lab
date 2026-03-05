'use client';

import { useState } from 'react';
import AppShell, { playTrack } from '@/components/AppShell';
import { generateMusic, GenerateParams } from '@/lib/api';

const STYLES = [
    'ambient', 'meditation', 'healing', 'chakra', 'nature',
    'binaural', 'drone', 'motivational', 'sleep', 'focus',
];

const STYLE_EMOJIS: Record<string, string> = {
    ambient: '🌌', meditation: '🧘', healing: '💚', chakra: '🔮',
    nature: '🌿', binaural: '🎧', drone: '🔊', motivational: '🚀',
    sleep: '🌙', focus: '🎯',
};

const PRESETS = [
    { label: 'Calm focus for studying', prompt: 'calm ambient focus music for studying', frequency: 200, style: 'focus', duration: 120 },
    { label: 'Deep sleep healing', prompt: 'deep sleep healing frequencies', frequency: 174, style: 'sleep', duration: 300 },
    { label: 'Heart chakra meditation', prompt: 'heart chakra meditation with singing bowls', frequency: 341.3, style: 'chakra', duration: 180 },
    { label: 'Stress relief nature', prompt: 'stress relief with rain and ocean sounds', style: 'nature', duration: 120 },
];

export default function GeneratePage() {
    const [prompt, setPrompt] = useState('');
    const [duration, setDuration] = useState(60);
    const [frequency, setFrequency] = useState<number | undefined>();
    const [style, setStyle] = useState<string | undefined>();
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState('');

    const generate = async () => {
        if (!prompt.trim()) return;
        setLoading(true);
        setError('');
        setResult(null);
        try {
            const params: GenerateParams = { prompt, duration };
            if (frequency) params.frequency = frequency;
            if (style) params.style = style;
            const r = await generateMusic(params);
            setResult(r);
        } catch (err: any) {
            setError(err.message || 'Generation failed');
        }
        setLoading(false);
    };

    const usePreset = (p: typeof PRESETS[0]) => {
        setPrompt(p.prompt);
        setDuration(p.duration);
        setFrequency(p.frequency);
        setStyle(p.style);
    };

    return (
        <AppShell>
            <h1>Generate Music</h1>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
                Create custom meditation music from a text description
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '1.5rem' }}>
                {/* Main form */}
                <div>
                    <div className="card">
                        <div className="form-group">
                            <label>Prompt</label>
                            <textarea
                                className="textarea"
                                placeholder="Describe the music you want... e.g. 'peaceful morning meditation with gentle pads and singing bowls'"
                                value={prompt}
                                onChange={(e) => setPrompt(e.target.value)}
                                rows={3}
                            />
                        </div>

                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                            <div className="form-group">
                                <label>Duration (seconds)</label>
                                <input
                                    type="number"
                                    className="input"
                                    value={duration}
                                    min={5}
                                    max={1200}
                                    onChange={(e) => setDuration(parseInt(e.target.value) || 30)}
                                />
                            </div>
                            <div className="form-group">
                                <label>Base Frequency (Hz)</label>
                                <input
                                    type="number"
                                    className="input"
                                    placeholder="e.g. 432, 528"
                                    value={frequency || ''}
                                    onChange={(e) => setFrequency(e.target.value ? parseFloat(e.target.value) : undefined)}
                                />
                            </div>
                        </div>

                        <div className="form-group">
                            <label>Style</label>
                            <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                                {STYLES.map((s) => (
                                    <button
                                        key={s}
                                        className={`btn ${style === s ? 'btn-primary' : 'btn-secondary'}`}
                                        style={{ fontSize: '0.8rem', padding: '0.35rem 0.75rem' }}
                                        onClick={() => setStyle(style === s ? undefined : s)}
                                    >
                                        {STYLE_EMOJIS[s]} {s}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <button
                            className="btn btn-primary"
                            onClick={generate}
                            disabled={loading || !prompt.trim()}
                            style={{ width: '100%', marginTop: '0.5rem', justifyContent: 'center', padding: '0.8rem' }}
                        >
                            {loading ? <><span className="spinner" /> Generating...</> : '✨ Generate Music'}
                        </button>
                    </div>

                    {/* Result */}
                    {error && (
                        <div className="card fade-in" style={{ marginTop: '1rem', borderColor: 'var(--rose)' }}>
                            <p style={{ color: 'var(--rose)' }}>❌ {error}</p>
                        </div>
                    )}

                    {result && (
                        <div className="card fade-in" style={{ marginTop: '1rem' }}>
                            <h3>✅ Generated Successfully</h3>
                            <div style={{ marginTop: '0.75rem' }}>
                                <p><strong>Method:</strong> {result.method}</p>
                                <p><strong>Duration:</strong> {result.duration}s</p>
                                {result.enriched_prompt && (
                                    <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                                        <em>Enriched: {result.enriched_prompt}</em>
                                    </p>
                                )}
                                {result.mood_tags?.length > 0 && (
                                    <div style={{ marginTop: '0.5rem', display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                                        {result.mood_tags.map((t: string) => <span key={t} className="tag">{t}</span>)}
                                    </div>
                                )}
                            </div>
                            <div style={{ marginTop: '1rem', display: 'flex', gap: '0.5rem' }}>
                                <button
                                    className="btn btn-primary"
                                    onClick={() => playTrack({ title: result.title, file_url: result.file_url })}
                                >
                                    ▶ Play
                                </button>
                                {result.file_url && (
                                    <a href={result.file_url} download className="btn btn-secondary">⬇ Download</a>
                                )}
                            </div>
                        </div>
                    )}
                </div>

                {/* Sidebar: Presets */}
                <div>
                    <div className="card">
                        <h3>Quick Presets</h3>
                        <div style={{ marginTop: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                            {PRESETS.map((p) => (
                                <button
                                    key={p.label}
                                    className="btn btn-secondary"
                                    style={{ fontSize: '0.8rem', textAlign: 'left' }}
                                    onClick={() => usePreset(p)}
                                >
                                    {p.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="card" style={{ marginTop: '1rem' }}>
                        <h3>Frequency Reference</h3>
                        <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                            <p>• <strong>136.1 Hz</strong> — Om / Cosmic Pitch</p>
                            <p>• <strong>174 Hz</strong> — Pain relief</p>
                            <p>• <strong>396 Hz</strong> — Liberating fear</p>
                            <p>• <strong>432 Hz</strong> — Harmonic tuning</p>
                            <p>• <strong>528 Hz</strong> — DNA repair, love</p>
                            <p>• <strong>639 Hz</strong> — Connection</p>
                            <p>• <strong>741 Hz</strong> — Awakening intuition</p>
                        </div>
                    </div>
                </div>
            </div>
        </AppShell>
    );
}
