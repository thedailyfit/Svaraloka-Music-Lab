'use client';

import { useState } from 'react';
import { playTrack } from '@/components/AppShell';

const STYLES = ['meditation', 'sleep', 'focus', 'healing', 'nature', 'spiritual'];
const KEYS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const BRAINWAVES = ['delta', 'theta', 'alpha', 'beta', 'gamma'];

export default function InfinitePlayerPage() {
    const [style, setStyle] = useState('meditation');
    const [musicKey, setMusicKey] = useState('C');
    const [brainwave, setBrainwave] = useState('theta');
    const [natureSounds, setNatureSounds] = useState('rain,wind');
    const [carrierFreq, setCarrierFreq] = useState(200);

    const [isGenerating, setIsGenerating] = useState(false);
    const [result, setResult] = useState<any>(null);

    const generateInfinite = async () => {
        setIsGenerating(true);
        setResult(null);
        try {
            const url = `http://localhost:8000/api/generate/infinite?style=${style}&key=${musicKey}&brainwave=${brainwave}&nature_sounds=${natureSounds}&carrier_freq=${carrierFreq}`;
            const res = await fetch(url, { method: 'POST' });
            if (!res.ok) throw new Error('API Error');
            const data = await res.json();
            setResult(data);

            if (data.status === 'completed' && data.track_id) {
                // Play it immediately using AppShell audio
                playTrack({
                    title: `Infinite ${style} — ${musicKey} ${brainwave}`,
                    file_url: `http://localhost:8000/api/tracks/${data.track_id}/audio`,
                    duration: data.duration
                });
            }
        } catch (err) {
            console.error(err);
            setResult({ status: 'error', message: 'Failed to connect to procedual engine.' });
        } finally {
            setIsGenerating(false);
        }
    };

    return (
        <div className="infinite-page">
            <header className="page-header">
                <h2>♾️ Infinite Procedural Player</h2>
                <p>Endel / Brain.fm style endless, never-repeating soundscapes.</p>
            </header>

            <div className="generator-grid">
                <div className="card form-card">
                    <h3>Soundscape Configuration</h3>

                    <div className="form-group">
                        <label>Style Preset</label>
                        <select value={style} onChange={(e) => setStyle(e.target.value)}>
                            {STYLES.map((s) => (
                                <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
                            ))}
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Root Key</label>
                        <select value={musicKey} onChange={(e) => setMusicKey(e.target.value)}>
                            {KEYS.map((k) => (
                                <option key={k} value={k}>{k}</option>
                            ))}
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Brainwave Entrainment</label>
                        <select value={brainwave} onChange={(e) => setBrainwave(e.target.value)}>
                            {BRAINWAVES.map((b) => (
                                <option key={b} value={b}>{b} ({
                                    b === 'delta' ? '1-4 Hz' :
                                        b === 'theta' ? '4-8 Hz' :
                                            b === 'alpha' ? '8-12 Hz' :
                                                b === 'beta' ? '12-30 Hz' : '30-50 Hz'
                                })</option>
                            ))}
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Nature Sounds (comma separated)</label>
                        <input
                            type="text"
                            value={natureSounds}
                            onChange={(e) => setNatureSounds(e.target.value)}
                            placeholder="rain,wind,water,forest,ocean"
                        />
                    </div>

                    <div className="form-group">
                        <label>Binaural Carrier Frequency (Hz)</label>
                        <input
                            type="range"
                            min="100"
                            max="500"
                            value={carrierFreq}
                            onChange={(e) => setCarrierFreq(parseInt(e.target.value))}
                        />
                        <div style={{ textAlign: 'right', fontSize: '0.9em' }}>{carrierFreq} Hz</div>
                    </div>

                    <button
                        className="btn primary full-width"
                        style={{ marginTop: '20px' }}
                        onClick={generateInfinite}
                        disabled={isGenerating}
                    >
                        {isGenerating ? 'Synthesizing...' : 'Generate 5-Minute Block'}
                    </button>
                    <p style={{ fontSize: '0.8rem', color: '#888', textAlign: 'center', marginTop: '10px' }}>
                        In a full production web app, this would stream Endless WebAudio chunks. Here, we generate a 5-minute procedural block for playback.
                    </p>
                </div>

                <div className="card result-card">
                    <h3>Procedural Status</h3>
                    {isGenerating && (
                        <div className="loading-state">
                            <div className="spinner"></div>
                            <p>Synthesizing 6 layers via Procedural Engine...</p>
                            <ul style={{ textAlign: 'left', marginTop: '20px', fontSize: '0.9em', color: '#aaa', listStyle: 'none' }}>
                                <li>✓ Drone Layer: Additive LFO drift</li>
                                <li>✓ Pad Layer: Markov chord progression</li>
                                <li>✓ Texture Layer: Granular shimmer</li>
                                <li>✓ Nature Layer: {natureSounds}</li>
                                <li>✓ Binaural Layer: {brainwave} wave entrainment</li>
                                <li>✓ Master: Reverb & Spatial compression</li>
                            </ul>
                        </div>
                    )}
                    {result && result.status === 'completed' && (
                        <div className="success-state">
                            <div className="icon">✅</div>
                            <h4>Synthesized Successfully</h4>
                            <p>Your unique non-repeating soundscape is ready and playing below.</p>
                            <div style={{ background: 'var(--bg-1)', padding: '15px', borderRadius: '8px', textAlign: 'left', marginTop: '15px' }}>
                                <strong>Track ID:</strong> {result.track_id}<br />
                                <strong>File:</strong> {result.filename}<br />
                                <strong>Chunks Stitched:</strong> {result.chunks}<br />
                                <strong>RNG Seed:</strong> {result.seed} (Unique Sequence)
                            </div>
                        </div>
                    )}
                    {result && result.status === 'error' && (
                        <div className="error-state">
                            <div className="icon">❌</div>
                            <p>{result.message}</p>
                        </div>
                    )}
                    {!isGenerating && !result && (
                        <div className="empty-state">
                            <p>Configure your soundscape and press generate.</p>
                        </div>
                    )}
                </div>
            </div>
            <style jsx>{`
        .generator-grid {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 20px;
          margin-top: 20px;
        }
        .form-group {
          margin-bottom: 20px;
        }
        .form-group label {
          display: block;
          margin-bottom: 8px;
          font-weight: 500;
          color: var(--text-2);
        }
        input, select {
          width: 100%;
          padding: 10px 12px;
          background: var(--bg-1);
          border: 1px solid var(--border);
          border-radius: 6px;
          color: var(--text-1);
        }
        .loading-state, .success-state, .error-state, .empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          height: 100%;
          min-height: 250px;
          text-align: center;
        }
        .icon {
          font-size: 40px;
          margin-bottom: 15px;
        }
        .spinner {
          width: 40px;
          height: 40px;
          border: 4px solid var(--bg-1);
          border-top-color: var(--primary);
          border-radius: 50%;
          animation: spin 1s linear infinite;
          margin-bottom: 20px;
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
      `}</style>
        </div>
    );
}
