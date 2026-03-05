'use client';

import { useState, useRef, useEffect, useCallback, ReactNode } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

/* ── Navigation items ──────────────────────────────────── */
const NAV = [
    { href: '/', icon: '🏠', label: 'Home' },
    { href: '/library', icon: '📚', label: 'Library' },
    { href: '/generate', icon: '✨', label: 'Generate Music' },
    { href: '/infinite', icon: '♾️', label: 'Infinite Player' },
    { href: '/breathing', icon: '🫁', label: 'Guided Breathing' },
    { href: '/advisor', icon: '🧘', label: 'AI Advisor' },
];

/* ── Player Context ────────────────────────────────────── */
interface Track {
    title: string;
    file_url?: string;
    duration?: number;
}

let _playerTrack: Track | null = null;
let _setPlayerTrack: ((t: Track) => void) | null = null;

export function playTrack(t: Track) {
    if (_setPlayerTrack) _setPlayerTrack(t);
    else _playerTrack = t;
}

/* ── Shell Component ───────────────────────────────────── */
export default function AppShell({ children }: { children: ReactNode }) {
    const path = usePathname();
    const [currentTrack, setCurrentTrack] = useState<Track | null>(_playerTrack);
    const [isPlaying, setIsPlaying] = useState(false);
    const [progress, setProgress] = useState(0);
    const [volume, setVolume] = useState(0.75);
    const [currentTime, setCurrentTime] = useState(0);
    const [totalDuration, setTotalDuration] = useState(0);
    const audioRef = useRef<HTMLAudioElement>(null);

    _setPlayerTrack = (t) => {
        setCurrentTrack(t);
        setIsPlaying(true);
        setProgress(0);
    };

    useEffect(() => {
        const audio = audioRef.current;
        if (!audio || !currentTrack?.file_url) return;
        audio.src = currentTrack.file_url;
        audio.volume = volume;
        if (isPlaying) audio.play().catch(() => { });
    }, [currentTrack]);

    useEffect(() => {
        if (audioRef.current) audioRef.current.volume = volume;
    }, [volume]);

    const togglePlay = () => {
        const audio = audioRef.current;
        if (!audio) return;
        if (isPlaying) { audio.pause(); } else { audio.play().catch(() => { }); }
        setIsPlaying(!isPlaying);
    };

    const onTimeUpdate = () => {
        const audio = audioRef.current;
        if (!audio || !audio.duration) return;
        setProgress((audio.currentTime / audio.duration) * 100);
        setCurrentTime(audio.currentTime);
        setTotalDuration(audio.duration);
    };

    const seekTo = (e: React.MouseEvent<HTMLDivElement>) => {
        const audio = audioRef.current;
        if (!audio || !audio.duration) return;
        const rect = e.currentTarget.getBoundingClientRect();
        const pct = (e.clientX - rect.left) / rect.width;
        audio.currentTime = pct * audio.duration;
    };

    const fmt = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

    return (
        <div className="app-layout">
            {/* Sidebar */}
            <aside className="sidebar">
                <div className="sidebar-brand">
                    <h1>Svaraloka</h1>
                    <span>Music Lab</span>
                </div>
                <nav>
                    {NAV.map((n) => (
                        <Link
                            key={n.href}
                            href={n.href}
                            className={`nav-link ${path === n.href ? 'active' : ''}`}
                        >
                            <span className="nav-icon">{n.icon}</span>
                            {n.label}
                        </Link>
                    ))}
                </nav>
            </aside>

            {/* Content */}
            <main className="main-content">{children}</main>

            {/* Audio element */}
            <audio ref={audioRef} onTimeUpdate={onTimeUpdate} onEnded={() => setIsPlaying(false)} />

            {/* Player bar */}
            {currentTrack && (
                <div className="player-bar">
                    <div className="player-track-info">
                        <h4>{currentTrack.title || 'Untitled'}</h4>
                        <span>{isPlaying ? '▶ Playing' : '⏸ Paused'}</span>
                    </div>

                    <div className="player-controls">
                        <button onClick={togglePlay} className="play-btn">
                            {isPlaying ? '⏸' : '▶'}
                        </button>
                    </div>

                    <div className="player-progress">
                        <span className="player-time">{fmt(currentTime)}</span>
                        <div className="progress-bar" onClick={seekTo}>
                            <div className="progress-fill" style={{ width: `${progress}%` }} />
                        </div>
                        <span className="player-time">{fmt(totalDuration)}</span>
                    </div>

                    <div className="volume-control">
                        <span>🔊</span>
                        <input
                            type="range"
                            className="volume-slider"
                            min={0}
                            max={1}
                            step={0.05}
                            value={volume}
                            onChange={(e) => setVolume(parseFloat(e.target.value))}
                        />
                    </div>
                </div>
            )}
        </div>
    );
}
