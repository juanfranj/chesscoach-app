// What a solved daily puzzle says when it is shared: the app's four results (DailyShare.kt). Never a move or a
// piece: whoever gets it still has to solve it.
const TEXT = {
    en: {
        page: '/daily-chess-puzzle', locale: 'en-GB', title: (day) => `Chess Coach · Daily puzzle, ${day}`,
        solution: 'Solved after seeing the solution', later: (n) => `Solved on attempt ${n}`,
        hint: 'Solved with a hint', first: 'Solved on the first try',
    },
    es: {
        page: '/es/puzle-del-dia', locale: 'es', title: (day) => `Chess Coach · Puzle del ${day}`,
        solution: 'Resuelto después de ver la solución', later: (n) => `Resuelto al ${n}.º intento`,
        hint: 'Resuelto con una pista', first: 'Resuelto a la primera',
    },
};

export function shareText({ date, lang, misses, hint, solution }) {
    const t = TEXT[lang];
    const day = new Date(`${date}T00:00:00Z`).toLocaleDateString(t.locale, { day: 'numeric', month: 'long', timeZone: 'UTC' });
    const result = solution ? t.solution : misses > 0 ? t.later(misses + 1) : hint ? t.hint : t.first;
    return { title: t.title(day), result, url: `https://chesscoach-app.com${t.page}?daily=${date}` };
}

/** The phone's own panel; without one, the clipboard. 'manual': neither worked, the page shows the text to copy. */
export async function share({ title, result, url }, nav = navigator) {
    const text = `${title}\n${result}`;
    if (nav.share) {
        try {
            await nav.share({ text, url });
            return 'shared';
        } catch (e) {
            if (e.name === 'AbortError') return 'cancelled';
        }
    }
    try {
        await nav.clipboard.writeText(`${text}\n${url}`);
        return 'copied';
    } catch {
        return 'manual';
    }
}
