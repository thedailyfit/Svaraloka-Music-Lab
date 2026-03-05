import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
    title: 'Svaraloka Music Lab | AI Meditation Music Platform',
    description: 'Generate, discover, and experience AI-powered meditation music. Binaural beats, healing frequencies, ambient soundscapes, and personalized recommendations.',
    keywords: 'meditation music, binaural beats, AI music generation, healing frequencies, chakra music, ambient, mindfulness',
}

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="en">
            <body>
                <nav className="nav">
                    <div className="nav-inner">
                        <a href="/" className="nav-logo">
                            <span>🕉️</span> Svaraloka
                        </a>
                        <ul className="nav-links">
                            <li><a href="/">Home</a></li>
                            <li><a href="/library">Library</a></li>
                            <li><a href="/generator">Generator</a></li>
                            <li><a href="/advisor">AI Advisor</a></li>
                            <li><a href="/admin">Admin</a></li>
                        </ul>
                    </div>
                </nav>
                <main className="main-content">
                    {children}
                </main>
            </body>
        </html>
    )
}
