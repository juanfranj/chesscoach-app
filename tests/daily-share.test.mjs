import { test } from 'node:test';
import assert from 'node:assert/strict';
import { shareText, share } from '../src/js/puzzles/share.js';

const D = '2027-01-15';
const line = (lang, r) => shareText({ date: D, lang, misses: 0, hint: false, solution: false, ...r }).result;

test('the result says the same as the app (DailyShareTest.kt)', () => {
    assert.equal(line('es', {}), 'Resuelto a la primera');
    assert.equal(line('en', {}), 'Solved on the first try');
    assert.equal(line('es', { misses: 1 }), 'Resuelto al 2.º intento');
    assert.equal(line('en', { misses: 1 }), 'Solved on attempt 2');
    assert.equal(line('es', { hint: true }), 'Resuelto con una pista');
    assert.equal(line('en', { hint: true }), 'Solved with a hint');
});

test('misses outrank the hint, and the solution outranks everything', () => {
    assert.equal(line('es', { misses: 3, hint: true }), 'Resuelto al 4.º intento');
    assert.equal(line('es', { misses: 1, hint: true, solution: true }), 'Resuelto después de ver la solución');
    assert.equal(line('en', { solution: true }), 'Solved after seeing the solution');
});

test('the title carries the day of the puzzle and the link opens it', () => {
    const es = shareText({ date: D, lang: 'es', misses: 0, hint: false, solution: false });
    assert.equal(es.title, 'Chess Coach · Puzle del 15 de enero');
    assert.equal(es.url, 'https://chesscoach-app.com/es/puzle-del-dia?daily=2027-01-15');
    const en = shareText({ date: D, lang: 'en', misses: 0, hint: false, solution: false });
    assert.equal(en.title, 'Chess Coach · Daily puzzle, 15 January');
    assert.equal(en.url, 'https://chesscoach-app.com/daily-chess-puzzle?daily=2027-01-15');
});

const what = { title: 'T', result: 'R', url: 'https://x' };

test('share: the phone\'s own panel when there is one', async () => {
    let got;
    assert.equal(await share(what, { share: async (d) => { got = d; } }), 'shared');
    assert.deepEqual(got, { text: 'T\nR', url: 'https://x' });
});

test('share: closing the panel copies nothing', async () => {
    const abort = Object.assign(new Error('x'), { name: 'AbortError' });
    let copied = false;
    const nav = { share: async () => { throw abort; }, clipboard: { writeText: async () => { copied = true; } } };
    assert.equal(await share(what, nav), 'cancelled');
    assert.equal(copied, false);
});

test('share: without a panel, or if it fails, it copies; and if it cannot, it says so', async () => {
    let text;
    const clipboard = { writeText: async (t) => { text = t; } };
    assert.equal(await share(what, { clipboard }), 'copied');
    assert.equal(text, 'T\nR\nhttps://x');
    assert.equal(await share(what, { clipboard, share: async () => { throw new Error('NotAllowed'); } }), 'copied');
    assert.equal(await share(what, { clipboard: { writeText: async () => { throw new Error('denied'); } } }), 'manual');
    assert.equal(await share(what, {}), 'manual');
});
