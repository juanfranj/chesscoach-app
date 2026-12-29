// Which day's puzzle to show. The day is the visitor's own, as in the app: the same date is the same puzzle in both.

// The first year exported by tools/export_puzzles.py.
const FIRST = '2026-01-01';

const pad = (n, size = 2) => String(n).padStart(size, '0');

/** The local date of [now], plus some days, as YYYY-MM-DD. */
export function localDate(now, plusDays = 0) {
    const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() + plusDays);
    return `${pad(d.getFullYear(), 4)}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/**
 * The day of a shared link (?daily=YYYY-MM-DD), or null without one. Tomorrow is fine: a friend further east is
 * already there. Later than that, or badly written, it is today's.
 */
export function sharedDate(search, now) {
    const asked = new URLSearchParams(search).get('daily');
    if (asked === null) return null;
    const real = /^\d{4}-\d{2}-\d{2}$/.test(asked) && !Number.isNaN(Date.parse(`${asked}T00:00:00Z`))
        && new Date(`${asked}T00:00:00Z`).toISOString().startsWith(asked);
    return real && asked >= FIRST && asked <= localDate(now, 1) ? asked : localDate(now);
}

/** The puzzle of [date] in its year's file: one per day, in order from January 1. */
export function puzzleOf(year, date) {
    const [y, m, d] = date.split('-').map(Number);
    return year.puzzles[Math.round((Date.UTC(y, m - 1, d) - Date.UTC(y, 0, 1)) / 86_400_000)];
}

/** Where a ?daily= link to the puzzles page goes now, or null. The app has been sharing those since 15.6.0. */
export function dailyRedirect(search, lang) {
    if (!new URLSearchParams(search).has('daily')) return null;
    return (lang === 'es' ? '/es/puzle-del-dia' : '/daily-chess-puzzle') + search;
}
