'use client';

import { useState, useEffect } from 'react';

const PATTERNS = {
    '4-7-8': { name: 'Relaxation (4-7-8)', in: 4, hold: 7, out: 8, color: '#3b82f6', bg: 'rgba(59, 130, 246, 0.1)' },
    'box': { name: 'Box Breathing (4-4-4-4)', in: 4, hold: 4, out: 4, holdOut: 4, color: '#10b981', bg: 'rgba(16, 185, 129, 0.1)' },
    'coherent': { name: 'Coherent (5.5 - 5.5)', in: 5.5, out: 5.5, hold: 0, color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.1)' },
    'energize': { name: 'Energizing (6-2)', in: 6, out: 2, hold: 0, color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.1)' }
};

export default function GuidedBreathingPage() {
    const [activePattern, setActivePattern] = useState<keyof typeof PATTERNS>('4-7-8');
    const [isActive, setIsActive] = useState(false);
    const [phase, setPhase] = useState<'Inhale' | 'Hold' | 'Exhale' | 'Hold Out' | 'Ready'>('Ready');
    const [timeLeft, setTimeLeft] = useState(0);
    const p = PATTERNS[activePattern];

    useEffect(() => {
        let timer: NodeJS.Timeout;
        if (!isActive) {
            setPhase('Ready');
            setTimeLeft(0);
            return;
        }

        const runPhase = (currentPhase: 'Inhale' | 'Hold' | 'Exhale' | 'Hold Out', duration: number, nextPhase: 'Inhale' | 'Hold' | 'Exhale' | 'Hold Out') => {
            setPhase(currentPhase);
            setTimeLeft(duration);
            let ticks = duration;

            timer = setInterval(() => {
                ticks -= 1;
                setTimeLeft(Math.max(0, ticks));
                if (ticks <= 0) {
                    clearInterval(timer);
                    // Move to next phase
                    if (nextPhase === 'Hold' && p.hold === 0) runPhase('Exhale', p.out, p.holdOut ? 'Hold Out' : 'Inhale');
                    else if (nextPhase === 'Hold Out' && !p.holdOut) runPhase('Inhale', p.in, 'Hold');
                    else if (nextPhase === 'Hold Out') runPhase('Hold Out', p.holdOut!, 'Inhale');
                    else if (nextPhase === 'Inhale') runPhase('Inhale', p.in, 'Hold');
                    else if (nextPhase === 'Hold') runPhase('Hold', p.hold, 'Exhale');
                    else if (nextPhase === 'Exhale') runPhase('Exhale', p.out, p.holdOut ? 'Hold Out' : 'Inhale');
                }
            }, 1000);
        };

        // Start cycle
        runPhase('Inhale', p.in, 'Hold');

        return () => clearInterval(timer);
    }, [isActive, activePattern]);

    // Circle animation logic
    let scale = 1;
    let transition = `all ${p.in}s ease-in-out`;
    if (phase === 'Inhale') scale = 1.8;
    else if (phase === 'Hold') { scale = 1.8; transition = `all ${p.hold}s linear`; }
    else if (phase === 'Exhale') { scale = 1; transition = `all ${p.out}s ease-in-out`; }
    else if (phase === 'Hold Out') { scale = 1; transition = `all ${p.holdOut}s linear`; }
    else scale = 1;

    // Optional: Auto-start procedural music if desired, but here we just provide the visualizer.

    return (
        <div className="breathing-page" style={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
            <header className="page-header" style={{ marginBottom: '20px' }}>
                <h2>🫁 AI Guided Breathing</h2>
                <p>Synchronize your breath to lower your heart rate and ease anxiety.</p>
            </header>

            <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginBottom: '2rem' }}>
                {Object.entries(PATTERNS).map(([k, v]) => (
                    <button
                        key={k}
                        className={`btn ${activePattern === k ? 'primary' : 'secondary'}`}
                        onClick={() => { setActivePattern(k as any); setIsActive(false); }}
                        style={{ fontSize: '0.8rem' }}
                    >
                        {v.name}
                    </button>
                ))}
            </div>

            <div className="breathing-container" style={{
                flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                background: p.bg, borderRadius: '24px', position: 'relative', overflow: 'hidden'
            }}>
                <div
                    className="breath-circle"
                    style={{
                        width: '150px', height: '150px', borderRadius: '50%',
                        background: `radial-gradient(circle, ${p.color} 0%, transparent 70%)`,
                        transform: `scale(${scale})`,
                        transition: isActive ? transition : 'all 0.5s ease',
                        opacity: isActive ? 0.8 : 0.3,
                        filter: 'blur(10px)',
                        position: 'absolute'
                    }}
                />

                <div style={{ zIndex: 10, textAlign: 'center', textShadow: '0 2px 10px rgba(0,0,0,0.5)' }}>
                    <h1 style={{ fontSize: '3rem', margin: 0, fontWeight: 300 }}>{phase}</h1>
                    <div style={{ fontSize: '2rem', marginTop: '10px', opacity: 0.8, height: '40px' }}>
                        {isActive ? Math.ceil(timeLeft) : ''}
                    </div>
                </div>
            </div>

            <div style={{ textAlign: 'center', marginTop: '2rem' }}>
                <button
                    className={`btn ${isActive ? 'danger' : 'primary'}`}
                    style={{ padding: '15px 40px', fontSize: '1.2rem', borderRadius: '30px' }}
                    onClick={() => setIsActive(!isActive)}
                >
                    {isActive ? 'Stop Session' : 'Begin Breathing'}
                </button>
                <p style={{ marginTop: '15px', color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                    💡 Tip: Play an Infinite Soundscape in the background to enhance this session.
                </p>
            </div>
        </div>
    );
}
