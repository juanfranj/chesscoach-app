import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { localDate, sharedDate, puzzleOf } from '../src/js/puzzles/daily.js';

const NOW = new Date(2027, 0, 20, 23, 30); // local time, on purpose
const year = (y) => JSON.parse(readFileSync(new URL(`../src/data/puzzles/daily-${y}.json`, import.meta.url)));

test('the day is the local one, whatever the hour', () => {
    assert.equal(localDate(NOW), '2027-01-20');
    assert.equal(localDate(new Date(2027, 0, 20, 0, 5)), '2027-01-20');
    assert.equal(localDate(new Date(2027, 11, 31, 12), 1), '2028-01-01');
});

test('a shared link opens its own day, up to tomorrow', () => {
    assert.equal(sharedDate('?daily=2027-01-19', NOW), '2027-01-19');
    assert.equal(sharedDate('?utm_source=x&daily=2027-01-21', NOW), '2027-01-21');
});

test('too far ahead, too old or badly written: today', () => {
    for (const bad of ['2027-01-22', '2025-12-31', '2027-02-30', '2027-1-5', '2027-13-01', 'hola', '', '2027-01-20x']) {
        assert.equal(sharedDate(`?daily=${bad}`, NOW), '2027-01-20', bad);
    }
});

test('without the parameter there is no shared puzzle', () => {
    assert.equal(sharedDate('', NOW), null);
    assert.equal(sharedDate('?utm_source=x', NOW), null);
});

test('the puzzle of a day is the one the app shows', () => {
    // The same ids as DailyPuzzleTest.kt in the app.
    const known = { '2027-01-20': '6cKj3', '2027-12-31': '9zZ1o', '2028-01-01': 'A06e2', '2028-12-31': 'DlBPV' };
    for (const [date, id] of Object.entries(known)) assert.equal(puzzleOf(year(date.slice(0, 4)), date)[0], id, date);
});
