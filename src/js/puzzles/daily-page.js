// The puzzle of the day: the same one as in the app, one per day. Its result stays in this browser, so whoever comes
// back the same day finds it, and can share it.
import { loadJSON, saveJSON } from '../common/store.js';
import { localDate, sharedDate, puzzleOf } from './daily.js';
import { dayResult, withResult } from './daily-result.js';
import { solutionLine } from './trainer.js';
import { createSession } from './session.js';
import { share, shareText } from './share.js';
import { track } from '../common/measure.js';
import { LANG, t, themeNames, sanForSpeech } from './i18n.js';

const $ = (id) => document.getElementById(id);
const TODAY = localDate(new Date());
// A friend's link opens the puzzle of its own day.
const DATE = sharedDate(location.search, new Date()) ?? TODAY;

let record = null;
let days = loadJSON('daily', null);
let result = dayResult(days, loadJSON('puzzles', null), DATE);

function save(change) {
    // Another tab may have written; with the storage blocked, what this one remembers.
    days = withResult(loadJSON('daily', null) ?? days, DATE, change);
    saveJSON('daily', days);
    result = dayResult(days, null, DATE);
}

function say(html, tone) {
    const box = $('dp-say');
    box.className = tone || '';
    box.innerHTML = html;
}

const session = createSession($('dp-board'), {
    // Before the first move the player also reads what to do.
    say: (html, tone) => say(tone || !html ? html : `${html} ${t.find}.`, tone),
    state: (finished) => { $('dp-hint').disabled = $('dp-solution').disabled = finished; },
    miss: () => save({ misses: result.misses + 1 }),
    hint({ from, to }, again) {
        save({ hint: true });
        say(again ? t.hintMove(from, to) : t.hintPiece(from));
    },
    solution() {
        save({ solution: true });
        say(t.showing);
    },
    end(how) {
        if (how === 'solved') {
            save({ done: true });
            track('puzzle', { page: 'daily' });
        }
        showEnd();
        $('dp-end-title').focus({ preventScroll: true }); // read out, and the button that had the focus is gone
    },
});

function showEnd() {
    const { done, unknown } = result;
    $('dp-end-title').textContent = unknown ? t.dailyDone : done ? shareText({ date: DATE, lang: LANG, ...result }).result : t.shown;
    $('dp-end-title').classList.toggle('shown', !done);
    $('dp-end-img').src = `/media/coach/coach-${done ? 'cheer' : 'explain'}.webp`;
    $('dp-end-theme').textContent = themeNames(record[4].split(' ')).join(' · ');
    $('dp-end-line').textContent = solutionLine(record, sanForSpeech);
    $('dp-share').hidden = !done || Boolean(unknown);
    $('dp-retry').hidden = done;
    $('dp-play').hidden = true;
    $('dp-end').hidden = $('dp-after').hidden = false;
}

function start() {
    $('dp-end').hidden = $('dp-after').hidden = true;
    $('dp-play').hidden = false;
    session.show(record);
    const { playerColor } = session.puzzle;
    $('dp-turn').textContent = t.toMove[playerColor];
    $('dp-turn-piece').setAttribute('href', `/images/pieces/staunty.svg#p-${playerColor}k`);
}

$('dp-hint').addEventListener('click', session.hint);
$('dp-solution').addEventListener('click', session.solution);
$('dp-retry').addEventListener('click', () => {
    start();
    $('dp-hint').focus({ preventScroll: true }); // the button that had the focus is gone
});
$('dp-share').addEventListener('click', async () => {
    const what = shareText({ date: DATE, lang: LANG, ...result });
    const how = await share(what);
    if (how !== 'cancelled') track('share');
    $('dp-shared').textContent = { copied: t.copied, manual: t.copyByHand }[how] ?? '';
    $('dp-manual').hidden = how !== 'manual';
    if (how === 'manual') {
        $('dp-manual').value = `${what.title}\n${what.result}\n${what.url}`;
        $('dp-manual').select();
    }
});

const day = new Date(`${DATE}T00:00:00Z`).toLocaleDateString(LANG === 'es' ? 'es' : 'en-GB',
    { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' });
$('dp-date').textContent = day[0].toUpperCase() + day.slice(1);
$('dp-today').hidden = DATE === TODAY;
// The friend may read another language: the switch keeps the shared puzzle.
document.querySelectorAll('[data-lang-link]').forEach((a) => { a.search = location.search; });

// A tab left open since yesterday: today's puzzle, or the way to it if this one is still being played.
function newDay() {
    if (document.hidden || localDate(new Date()) === TODAY) return;
    if (DATE === TODAY && !$('dp-end').hidden) location.reload();
    else $('dp-today').hidden = false;
}
document.addEventListener('visibilitychange', newDay);
addEventListener('pageshow', newDay);

say(t.loading);
try {
    const res = await fetch(`/data/puzzles/daily-${DATE.slice(0, 4)}.json`);
    if (!res.ok) throw new Error(res.status);
    record = puzzleOf(await res.json(), DATE);
    if (result.done || result.solution) {
        session.showSolved(record);
        showEnd();
    } else {
        start();
    }
} catch {
    say(t.loadError, 'bad');
}
