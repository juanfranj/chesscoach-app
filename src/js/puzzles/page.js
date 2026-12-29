// The puzzles page: a local rating picks puzzles from the matching band. No account and no server: the puzzles are
// static JSON and the progress lives in this browser only. The puzzle of the day has its own page (daily-page.js).
import { loadJSON, saveJSON } from '../common/store.js';
import { updateRating, bandFor } from './rating.js';
import { localDate, dailyRedirect } from './daily.js';
import { pickNext } from './trainer.js';
import { createSession } from './session.js';
import { track } from '../common/measure.js';
import { LANG, t, themeNames } from './i18n.js';

const moved = dailyRedirect(location.search, LANG);
if (moved) location.replace(moved);

const $ = (id) => document.getElementById(id);
const TODAY = localDate(new Date());
const CTA_EVERY = 5;

const count0 = (n) => (Number.isFinite(n) && n >= 0 ? Math.floor(n) : 0);
const saved = loadJSON('puzzles', null) || {};
const savedToday = saved.today && saved.today.date === TODAY ? saved.today : {};
const progress = {
    rating: Number.isFinite(saved.rating) ? Math.max(400, Math.round(saved.rating)) : 1200,
    seen: Array.isArray(saved.seen) ? saved.seen.filter((id) => typeof id === 'string').slice(-500) : [],
    today: { date: TODAY, solved: count0(savedToday.solved), failed: count0(savedToday.failed) },
    dailyDone: saved.dailyDone === TODAY ? TODAY : null, // written by the old page; daily-result.js still reads it
};
const bands = new Map();
let gen = 0; // bumped on every load: a slow one that is no longer wanted stops
let counted = false;
let hintUsed = false;

const session = createSession($('pz-board'), {
    say,
    state(finished) {
        $('pz-hint').disabled = $('pz-solution').disabled = finished;
        $('pz-next').classList.toggle('primary', finished);
    },
    miss: () => count(false),
    hint: () => { hintUsed = true; },
    solution: () => count(false),
    end(how) {
        const clean = !counted; // a miss earlier in this puzzle already counted it as failed
        if (how === 'solved') {
            count(true);
            track('puzzle', { page: 'puzzles' });
        }
        const text = how === 'shown' ? t.shown : clean ? t.solved : t.failedSolved;
        const names = themeNames(session.puzzle.themes);
        say(`<strong>${text}</strong>` + (names.length ? ` <span class="pz-theme">${t.theme}: ${names.join(' · ')}</span>` : ''),
            how === 'shown' ? 'bad' : clean ? 'good' : '');
    },
});

function say(html, tone) {
    const box = $('pz-feedback');
    box.className = 'pz-feedback' + (tone ? ' ' + tone : '');
    box.innerHTML = html;
}

function renderStatus() {
    $('pz-rating').textContent = String(progress.rating);
    $('pz-solved').textContent = String(progress.today.solved);
    $('pz-failed').textContent = String(progress.today.failed);
    $('pz-cta').hidden = progress.today.solved === 0 || progress.today.solved % CTA_EVERY !== 0;
}

function count(success) {
    if (counted) return;
    counted = true;
    const { id, rating } = session.puzzle;
    if (!hintUsed) progress.rating = updateRating(progress.rating, rating, success);
    progress.today[success ? 'solved' : 'failed'] += 1;
    if (!progress.seen.includes(id)) progress.seen.push(id);
    saveJSON('puzzles', progress);
    renderStatus();
}

async function loadBand(rating) {
    const band = bandFor(rating);
    if (!bands.has(band)) {
        const res = await fetch(`/data/puzzles/band-${String(band).padStart(4, '0')}.json`);
        if (!res.ok) throw new Error(res.status);
        bands.set(band, await res.json());
    }
    return bands.get(band);
}

async function next() {
    const g = ++gen;
    session.stop();
    try {
        const band = await loadBand(progress.rating);
        if (g !== gen) return;
        counted = hintUsed = false;
        session.show(pickNext(band, progress.rating, new Set(progress.seen), session.puzzle?.id));
        const { playerColor, rating } = session.puzzle;
        $('pz-turn').textContent = t.toMove[playerColor];
        $('pz-turn-piece').setAttribute('href', `/images/pieces/staunty.svg#p-${playerColor}k`);
        $('pz-task').textContent = t.find;
        $('pz-meta').textContent = `~${rating}`;
    } catch {
        if (g === gen) say(t.loadError, 'bad');
    }
}

$('pz-hint').addEventListener('click', session.hint);
$('pz-solution').addEventListener('click', session.solution);
$('pz-next').addEventListener('click', next);

renderStatus();
say(t.loading);
next();
