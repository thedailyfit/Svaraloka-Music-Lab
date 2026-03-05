'use client'

import { useState } from 'react'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

const PROMPT_SUGGESTIONS = [
    'Calm ambient meditation music with soft pads',
    'Deep theta brainwave meditation',
    'Chakra healing frequency music with singing bowls',
    'Rain ambient nature sounds for sleep',
    'Alpha focus meditation for productivity',
    'Ocean wave ambient relaxation',
    'Motivational background instrumental',
    'Deep drone meditation with Tibetan bowls',
]

const WAVE_TYPES = [
    { value: 'delta', label: 'Delta (1-4 Hz)', desc: 'Deep sleep, healing' },
    { value: 'theta', label: 'Theta (4-8 Hz)', desc: 'Meditation, creativity' },
    { value: 'alpha', label: 'Alpha (8-12 Hz)', desc: 'Relaxation, calm focus' },
    { value: 'beta', label: 'Beta (12-30 Hz)', desc: 'Focus, concentration' },
    { value: 'gamma', label: 'Gamma (30-80 Hz)', desc: 'Peak awareness' },
]

export default function GeneratorPage() {
    const [mode, setMode] = useState<'music' | 'binaural'>('music')

    // Music generation
    const [prompt, setPrompt] = useState('')
    const [duration, setDuration] = useState(30)
    const [generating, setGenerating] = useState(false)
    const [result, setResult] = useState<any>(null)

    // Binaural
    const [baseFreq, setBaseFreq] = useState(200)
    const [waveType, setWaveType] = useState('theta')
    const [binDuration, setBinDuration] = useState(300)

    async function generateMusic() {
        if (!prompt) return
        setGenerating(true)
        setResult(null)
        try {
            const res = await fetch(`${API_URL}/api/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ prompt, duration }),
            })
            const data = await res.json()
            setResult(data)
        } catch (e) {
            setResult({ status: 'error', message: 'Failed to connect to API' })
        } finally {
            setGenerating(false)
        }
    }

    async function generateBinaural() {
        setGenerating(true)
        setResult(null)
        try {
            const res = await fetch(`${API_URL}/api/generate-binaural`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    base_frequency: baseFreq,
                    wave_type: waveType,
                    duration: binDuration,
                }),
            })
            const data = await res.json()
            setResult(data)
        } catch (e) {
            setResult({ status: 'error', message: 'Failed to connect to API' })
        } finally {
            setGenerating(false)
        }
    }

    return (
        <div className="animate-in">
            <section style={{ marginBottom: '32px' }}>
                <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: '8px' }}>
                    ✨ Music Generator
                </h1>
                <p style={{ color: 'var(--text-secondary)' }}>
                    Create unique meditation music from text prompts or generate binaural beats.
                </p>
            </section>

            {/* Mode Toggle */}
            <div style={{ display: 'flex', gap: '8px', marginBottom: '24px' }}>
                <button
                    className={`btn ${mode === 'music' ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setMode('music')}
                >
                    🎵 AI Music
                </button>
                <button
                    className={`btn ${mode === 'binaural' ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setMode('binaural')}
                >
                    🎧 Binaural Beats
                </button>
            </div>

            {/* Safety Banner */}
            {mode === 'binaural' && (
                <div className="safety-banner">
                    <div className="icon">⚠️</div>
                    <p>
                        <strong>Safety Notice:</strong> Binaural beats affect brainwave patterns.
                        Do not use with epilepsy or seizure disorders. Stereo headphones required.
                    </p>
                </div>
            )}

            <div className="generator-panel">
                {/* Form */}
                <div className="generator-form">
                    <h3 style={{ marginBottom: '20px', fontWeight: 600 }}>
                        {mode === 'music' ? '🎵 Music Generation' : '🎧 Binaural Beat Generation'}
                    </h3>

                    {mode === 'music' ? (
                        <>
                            <div className="form-group">
                                <label>Prompt</label>
                                <textarea
                                    className="form-textarea"
                                    placeholder="Describe the meditation music you want to create..."
                                    value={prompt}
                                    onChange={e => setPrompt(e.target.value)}
                                />
                            </div>

                            <div className="form-group">
                                <label>Duration (seconds)</label>
                                <input
                                    type="number"
                                    className="form-input"
                                    value={duration}
                                    onChange={e => setDuration(Number(e.target.value))}
                                    min={5}
                                    max={1200}
                                />
                            </div>

                            <button
                                className="btn btn-primary"
                                onClick={generateMusic}
                                disabled={generating || !prompt}
                                style={{ width: '100%', justifyContent: 'center' }}
                            >
                                {generating ? '⏳ Generating...' : '✨ Generate Music'}
                            </button>

                            <div style={{ marginTop: '20px' }}>
                                <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '8px' }}>
                                    Prompt Ideas:
                                </label>
                                <div className="prompt-suggestions">
                                    {PROMPT_SUGGESTIONS.map((s, i) => (
                                        <button key={i} className="prompt-chip" onClick={() => setPrompt(s)}>
                                            {s}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </>
                    ) : (
                        <>
                            <div className="form-group">
                                <label>Wave Type</label>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                    {WAVE_TYPES.map(w => (
                                        <label
                                            key={w.value}
                                            className="feature-item"
                                            style={{
                                                cursor: 'pointer',
                                                borderColor: waveType === w.value ? 'var(--accent-purple)' : undefined,
                                                padding: '12px 16px',
                                            }}
                                        >
                                            <input
                                                type="radio"
                                                name="waveType"
                                                value={w.value}
                                                checked={waveType === w.value}
                                                onChange={() => setWaveType(w.value)}
                                                style={{ display: 'none' }}
                                            />
                                            <div>
                                                <h4>{w.label}</h4>
                                                <p>{w.desc}</p>
                                            </div>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <div className="form-group">
                                <label>Base Frequency (Hz)</label>
                                <input
                                    type="number"
                                    className="form-input"
                                    value={baseFreq}
                                    onChange={e => setBaseFreq(Number(e.target.value))}
                                    min={20}
                                    max={1000}
                                />
                            </div>

                            <div className="form-group">
                                <label>Duration (seconds)</label>
                                <input
                                    type="number"
                                    className="form-input"
                                    value={binDuration}
                                    onChange={e => setBinDuration(Number(e.target.value))}
                                    min={5}
                                    max={3600}
                                />
                            </div>

                            <button
                                className="btn btn-primary"
                                onClick={generateBinaural}
                                disabled={generating}
                                style={{ width: '100%', justifyContent: 'center' }}
                            >
                                {generating ? '⏳ Generating...' : '🎧 Generate Binaural Beat'}
                            </button>
                        </>
                    )}
                </div>

                {/* Output */}
                <div className="generator-output">
                    {generating ? (
                        <>
                            <div className="icon loading-pulse">🎵</div>
                            <h3 style={{ marginBottom: '8px' }}>Generating...</h3>
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                                Creating your meditation music. This may take a moment.
                            </p>
                        </>
                    ) : result ? (
                        <>
                            <div className="icon">
                                {result.status === 'error' ? '❌' : '✅'}
                            </div>
                            <h3 style={{ marginBottom: '8px' }}>
                                {result.status === 'error' ? 'Generation Failed' : 'Generation Complete!'}
                            </h3>
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>
                                {result.message || result.title || 'Your music has been created.'}
                            </p>
                            {result.method && (
                                <span className="tag" style={{ marginBottom: '12px' }}>
                                    Method: {result.method}
                                </span>
                            )}
                            {result.wave_type && (
                                <span className="tag theta" style={{ marginBottom: '12px', marginLeft: '8px' }}>
                                    {result.wave_type}
                                </span>
                            )}
                            {result.safety_warning && (
                                <p style={{ fontSize: '0.75rem', color: 'var(--accent-amber)', marginTop: '12px', maxWidth: '300px' }}>
                                    {result.safety_warning}
                                </p>
                            )}
                            {result.duration && (
                                <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '8px' }}>
                                    Duration: {result.duration}s
                                </p>
                            )}
                        </>
                    ) : (
                        <>
                            <div className="icon" style={{ opacity: 0.3 }}>🎵</div>
                            <h3 style={{ marginBottom: '8px', color: 'var(--text-muted)' }}>
                                No generation yet
                            </h3>
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                                Configure your settings and click generate to create music.
                            </p>
                        </>
                    )}
                </div>
            </div>
        </div>
    )
}
