import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
    title: 'Svaraloka Music Lab — AI Meditation Music Platform',
    description: 'Generate, discover, and experience AI-powered instrumental meditation music. Binaural beats, healing frequencies, and personalized sessions.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="en">
            <head>
                <link
                    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
                    rel="stylesheet"
                />
            </head>
            <body>{children}</body>
        </html>
    );
}
