// How each day's puzzle went, in this browser: { 'YYYY-MM-DD': { done, misses, hint, solution } }. It has its own
// key ('daily'): the puzzles page rewrites 'puzzles' whole on every puzzle.
const DAYS_KEPT = 10;

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/** Before this page existed the daily puzzle only left puzzles.dailyDone: done, without saying how (`unknown`). */
export function dayResult(all, puzzles, date) {
    const r = isObject(all) && isObject(all[date]) ? all[date] : null;
    if (!r && puzzles?.dailyDone === date) return { done: true, unknown: true, misses: 0, hint: false, solution: false };
    return {
        done: r?.done === true,
        misses: Number.isInteger(r?.misses) && r.misses > 0 ? r.misses : 0,
        hint: r?.hint === true,
        solution: r?.solution === true,
    };
}

/** [all] with the change written. A day already done stays as it is: another tab may still be playing it.
 *  The day just touched goes last and the oldest ones fall off. */
export function withResult(all, date, change) {
    if (dayResult(all, null, date).done) return all;
    const { [date]: before, ...others } = isObject(all) ? all : {};
    return Object.fromEntries([...Object.entries(others), [date, { ...dayResult({ [date]: before }, null, date), ...change }]]
        .slice(-DAYS_KEPT));
}
