import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dailyRedirect } from '../src/js/puzzles/daily.js';
import { dayResult, withResult } from '../src/js/puzzles/daily-result.js';
import { solutionLine } from '../src/js/puzzles/trainer.js';

const D = '2027-01-15';

test('the links the app already shares lead to the new page, with their day', () => {
    assert.equal(dailyRedirect('?daily=2027-01-20', 'en'), '/daily-chess-puzzle?daily=2027-01-20');
    assert.equal(dailyRedirect('?daily=2027-01-20', 'es'), '/es/puzle-del-dia?daily=2027-01-20');
    assert.equal(dailyRedirect('?utm_source=ig&daily=2027-01-20', 'en'), '/daily-chess-puzzle?utm_source=ig&daily=2027-01-20');
    assert.equal(dailyRedirect('', 'en'), null);
    assert.equal(dailyRedirect('?utm_source=ig', 'es'), null);
});

test('a day nobody has touched starts clean', () => {
    assert.deepEqual(dayResult(null, null, D), { done: false, misses: 0, hint: false, solution: false });
    assert.deepEqual(dayResult({ [D]: 'junk' }, null, D), { done: false, misses: 0, hint: false, solution: false });
});

test('the result of the day survives and adds up', () => {
    let all = withResult(null, D, { misses: 1 });
    all = withResult(all, D, { hint: true });
    all = withResult(all, D, { done: true });
    assert.deepEqual(dayResult(all, null, D), { done: true, misses: 1, hint: true, solution: false });
    assert.equal(dayResult(all, null, '2027-01-16').done, false);
});

test('a day already done does not change: another tab may still be playing it', () => {
    const done = withResult(null, D, { done: true });
    assert.deepEqual(dayResult(withResult(done, D, { misses: 1, solution: true }), null, D), { done: true, misses: 0, hint: false, solution: false });
});

test('done on the old puzzles page: done, but we do not know how', () => {
    assert.deepEqual(dayResult(null, { dailyDone: D }, D), { done: true, unknown: true, misses: 0, hint: false, solution: false });
    assert.equal(dayResult(null, { dailyDone: '2027-01-14' }, D).done, false);
    assert.equal(dayResult(withResult(null, D, { done: true }), { dailyDone: D }, D).unknown, undefined);
});

test('only the last days are kept', () => {
    let all = null;
    for (let d = 1; d <= 20; d++) all = withResult(all, `2027-01-${String(d).padStart(2, '0')}`, { done: true });
    assert.equal(Object.keys(all).length, 10);
    assert.ok(all['2027-01-20'] && !all['2027-01-10']);
});

test('the solution is written from move 1, whoever moves', () => {
    const y = JSON.parse(readFileSync(new URL('../src/data/puzzles/daily-2027.json', import.meta.url)));
    assert.equal(solutionLine(y.puzzles[14], (s) => s), '1.Rxh7+ Kxh7 2.Qxf7+ Kh6 3.Rh8#');
    // Black to move: after 1.e4 e5 2.Qh5 Ke7 is the opponent's… here White errs first and Black answers.
    assert.equal(solutionLine(['x', 'rnbqkbnr/pppp1ppp/8/4p3/8/5P2/PPPPP1PP/RNBQKBNR w KQkq - 0 2', 'g2g4 d8h4', 800, ''], (s) => s), '1…Qh4#');
});
