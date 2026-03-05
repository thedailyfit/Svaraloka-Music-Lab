'use client'

export default function Home() {
    return (
        <div className="animate-in">
            {/* Hero Section */}
            <section className="hero">
                <h1>Where AI Meets<br />Meditation Through Sound</h1>
                <p>
                    Generate personalized meditation music, explore healing frequencies,
                    and let AI guide your sonic journey to inner peace.
                </p>
                <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
                    <a href="/generator" className="btn btn-primary">✨ Generate Music</a>
                    <a href="/library" className="btn btn-secondary">🎵 Browse Library</a>
                </div>
            </section>

            {/* Feature Cards */}
            <section className="section">
                <h2>🌟 Platform Features</h2>
                <div className="card-grid">
                    <a href="/generator" className="card">
                        <div className="card-icon">🧠</div>
                        <h3>AI Music Generator</h3>
                        <p>Create unique meditation music from text prompts. Powered by MusicGen with intelligent fallback synthesis.</p>
                    </a>

                    <a href="/generator#binaural" className="card">
                        <div className="card-icon">🎧</div>
                        <h3>Binaural Beat Engine</h3>
                        <p>Generate precise binaural beats for Delta, Theta, Alpha, Beta, and Gamma brainwave entrainment.</p>
                    </a>

                    <a href="/advisor" className="card">
                        <div className="card-icon">🤖</div>
                        <h3>AI Meditation Advisor</h3>
                        <p>Chat with an intelligent agent that recommends music based on your mood, goals, and preferences.</p>
                    </a>

                    <a href="/library" className="card">
                        <div className="card-icon">📚</div>
                        <h3>Meditation Library</h3>
                        <p>Browse and search a growing collection of meditation tracks, auto-tagged by mood and frequency analysis.</p>
                    </a>

                    <div className="card">
                        <div className="card-icon">🔮</div>
                        <h3>Session Builder</h3>
                        <p>Create structured meditation sessions with intro, deepening, core meditation, and return phases.</p>
                    </div>

                    <div className="card">
                        <div className="card-icon">📊</div>
                        <h3>Audio Intelligence</h3>
                        <p>Automatic feature extraction — tempo, frequency spectrum, harmonics, and AI-powered mood tagging.</p>
                    </div>
                </div>
            </section>

            {/* Music Categories */}
            <section className="section">
                <h2>🎵 Music Categories</h2>
                <div className="feature-grid">
                    <div className="feature-item">
                        <div className="feature-emoji">🧘</div>
                        <div>
                            <h4>Meditation & Ambient</h4>
                            <p>Calm, expansive soundscapes for deep meditation practice</p>
                        </div>
                    </div>
                    <div className="feature-item">
                        <div className="feature-emoji">🎧</div>
                        <div>
                            <h4>Binaural Beats</h4>
                            <p>Precise frequency differences to guide brainwave states</p>
                        </div>
                    </div>
                    <div className="feature-item">
                        <div className="feature-emoji">💫</div>
                        <div>
                            <h4>Healing Frequencies</h4>
                            <p>Solfeggio tones and sacred frequencies for wellbeing</p>
                        </div>
                    </div>
                    <div className="feature-item">
                        <div className="feature-emoji">🌈</div>
                        <div>
                            <h4>Chakra Music</h4>
                            <p>Frequency-tuned music for each of the seven chakras</p>
                        </div>
                    </div>
                    <div className="feature-item">
                        <div className="feature-emoji">🌿</div>
                        <div>
                            <h4>Nature Ambience</h4>
                            <p>Rain, ocean, forest — natural soundscapes for relaxation</p>
                        </div>
                    </div>
                    <div className="feature-item">
                        <div className="feature-emoji">🔥</div>
                        <div>
                            <h4>Motivational Background</h4>
                            <p>Uplifting instrumental music for focus and productivity</p>
                        </div>
                    </div>
                </div>
            </section>

            {/* Brainwave Reference */}
            <section className="section">
                <h2>🧠 Brainwave Guide</h2>
                <div className="track-list">
                    <div className="track-item">
                        <div className="track-play">δ</div>
                        <div className="track-info">
                            <div className="track-name">Delta Waves (1-4 Hz)</div>
                            <div className="track-tags">
                                <span className="tag delta">deep sleep</span>
                                <span className="tag delta">healing</span>
                                <span className="tag delta">regeneration</span>
                            </div>
                        </div>
                    </div>
                    <div className="track-item">
                        <div className="track-play">θ</div>
                        <div className="track-info">
                            <div className="track-name">Theta Waves (4-8 Hz)</div>
                            <div className="track-tags">
                                <span className="tag theta">meditation</span>
                                <span className="tag theta">creativity</span>
                                <span className="tag theta">intuition</span>
                            </div>
                        </div>
                    </div>
                    <div className="track-item">
                        <div className="track-play">α</div>
                        <div className="track-info">
                            <div className="track-name">Alpha Waves (8-12 Hz)</div>
                            <div className="track-tags">
                                <span className="tag alpha">relaxation</span>
                                <span className="tag alpha">calm focus</span>
                                <span className="tag alpha">flow state</span>
                            </div>
                        </div>
                    </div>
                    <div className="track-item">
                        <div className="track-play">β</div>
                        <div className="track-info">
                            <div className="track-name">Beta Waves (12-30 Hz)</div>
                            <div className="track-tags">
                                <span className="tag beta">concentration</span>
                                <span className="tag beta">problem solving</span>
                                <span className="tag beta">active mind</span>
                            </div>
                        </div>
                    </div>
                    <div className="track-item">
                        <div className="track-play">γ</div>
                        <div className="track-info">
                            <div className="track-name">Gamma Waves (30-80 Hz)</div>
                            <div className="track-tags">
                                <span className="tag gamma">peak awareness</span>
                                <span className="tag gamma">learning</span>
                                <span className="tag gamma">cognition</span>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* Safety Disclaimer */}
            <div className="safety-banner">
                <div className="icon">⚠️</div>
                <div>
                    <p>
                        <strong>Binaural Beat Safety:</strong> Binaural beats can affect brainwave patterns.
                        Do not use if you have epilepsy or seizure disorders. Consult a healthcare professional
                        before use. Headphones are required for binaural beats to be effective.
                        Not a substitute for medical advice.
                    </p>
                </div>
            </div>
        </div>
    )
}
