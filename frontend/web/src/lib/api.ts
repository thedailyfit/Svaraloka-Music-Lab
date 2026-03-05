const API_BASE = process.env.NEXT_PUBLIC_API_URL || '';

async function api(path: string, options?: RequestInit) {
    const res = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: { 'Content-Type': 'application/json', ...options?.headers },
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || res.statusText);
    }
    return res.json();
}

/* ── Library ──────────────────────────────────────────── */

export const getTracks = (limit = 50) => api(`/api/tracks?limit=${limit}`);
export const getTrack = (id: string) => api(`/api/tracks/${id}`);

/* ── Upload ───────────────────────────────────────────── */

export async function uploadTrack(file: File, title?: string, category?: string) {
    const form = new FormData();
    form.append('file', file);
    if (title) form.append('title', title);
    if (category) form.append('category', category);

    const res = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: form });
    return res.json();
}

/* ── Generate ─────────────────────────────────────────── */

export interface GenerateParams {
    prompt: string;
    duration?: number;
    frequency?: number;
    style?: string;
}

export const generateMusic = (params: GenerateParams) =>
    api('/api/generate', { method: 'POST', body: JSON.stringify(params) });

export const getStyles = () => api('/api/styles').catch(() => ({
    styles: ['ambient', 'meditation', 'healing', 'chakra', 'nature', 'binaural', 'drone', 'motivational', 'sleep', 'focus'],
}));

/* ── Binaural ─────────────────────────────────────────── */

export interface BinauralParams {
    base_frequency?: number;
    beat_frequency?: number;
    duration?: number;
    wave_type?: string;
}

export const generateBinaural = (params: BinauralParams) =>
    api('/api/generate-binaural', { method: 'POST', body: JSON.stringify(params) });

/* ── Recommend ────────────────────────────────────────── */

export const recommend = (query: string, limit = 5) =>
    api('/api/recommend', { method: 'POST', body: JSON.stringify({ query, limit }) });

/* ── AI Chat ──────────────────────────────────────────── */

export const chat = (message: string, session_id?: string) =>
    api('/api/chat', { method: 'POST', body: JSON.stringify({ message, session_id }) });

/* ── Health ───────────────────────────────────────────── */

export const healthCheck = () => api('/api/health');
