// One puzzle on the board: tries, hint and solution. Shared by the puzzles page and the puzzle of the day; what each
// one counts, saves and says at the end is its own business.
import { Chess } from '../vendor/chess.js';
import { createBoard } from '../board/board.js';
import { startPuzzle, tryMove, hint as hintOf } from './trainer.js';
import { t, softHint, sanForSpeech } from './i18n.js';

const squares = (uci) => [uci.slice(0, 2), uci.slice(2, 4)];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/**
 * @param on.say(html, tone)  the message to the player
 * @param on.state(finished)  the puzzle starts or ends: the buttons follow it
 * @param on.miss() / on.hint({ from, to }, again) / on.solution()  as they happen
 * @param on.end('solved' | 'shown')
 */
export function createSession(boardEl, on) {
    let puzzle = null;
    let gen = 0;            // bumped on every new puzzle: stale timers and loops check it and stop
    let hintStep = 0;
    let finished = true;
    let lastSquares = null; // the move on the board before the player's try, to restore after a miss

    const board = createBoard(boardEl, {
        legalDests: (from) => (puzzle && !finished ? puzzle.chess.moves({ square: from, verbose: true }).map((m) => m.to) : []),
        onMove,
    });

    function later(ms, fn) { const g = gen; setTimeout(() => { if (g === gen) fn(); }, ms); }

    function setFinished(value) {
        finished = value;
        on.state(finished);
    }

    function place(record) {
        gen += 1;
        puzzle = startPuzzle(record);
        hintStep = 0;
        lastSquares = null;
        board.clearMarks();
        board.setInteractive(false);
        board.setOrientation(puzzle.playerColor);
    }

    function onMove(from, to, promotion) {
        if (!puzzle || finished) return;
        const res = tryMove(puzzle, from + to + (promotion || ''));
        board.clearMarks();
        if (res.result === 'wrong') {
            on.miss();
            on.say(`<strong>${t.wrong}</strong> ${t.tryAgain} <span class="pz-soft">${softHint(puzzle.themes)}</span>`, 'bad');
            // Show the move the player tried, marked wrong, then slide it back.
            const back = puzzle.chess.fen();
            const tried = new Chess(back);
            try { tried.move({ from, to, promotion }); } catch { return; }
            board.setInteractive(false);
            board.setPosition(tried.fen(), [from, to]);
            board.mark([to], 'wrong');
            later(750, () => {
                board.unmark('wrong');
                board.setPosition(back, lastSquares);
                board.setInteractive(true);
            });
            return;
        }
        if (res.result === 'solved') {
            board.setPosition(puzzle.chess.fen(), [from, to]);
            board.mark([to], 'right');
            board.setInteractive(false);
            setFinished(true);
            on.end('solved');
            return;
        }
        // correct: show the player's move, then the opponent's answer
        const reply = puzzle.chess.undo();
        board.setPosition(puzzle.chess.fen(), [from, to]);
        puzzle.chess.move(reply);
        board.setInteractive(false);
        on.say(`<strong>${t.right}</strong>`, 'good');
        hintStep = 0;
        later(450, () => {
            lastSquares = squares(res.reply);
            board.setPosition(puzzle.chess.fen(), lastSquares);
            board.setInteractive(true);
            on.say(`<strong>${t.right}</strong> ${t.opponentPlayed(sanForSpeech(reply.san))} ${t.findAgain}`, 'good');
        });
    }

    return {
        get puzzle() { return puzzle; },

        /** Forget whatever was pending: another puzzle is on its way. */
        stop() { gen += 1; },

        show(record) {
            place(record);
            setFinished(false);
            board.setPosition(record[1], null, { animate: false });
            on.say('');
            later(500, () => {
                lastSquares = squares(puzzle.opponentMove);
                board.setPosition(puzzle.chess.fen(), lastSquares);
                board.setInteractive(true);
                on.say(t.opponentPlayed(sanForSpeech(puzzle.chess.history().at(-1))));
            });
        },

        /** The puzzle as it ends, for whoever comes back to one already done. */
        showSolved(record) {
            place(record);
            puzzle.solution.forEach((uci) => puzzle.chess.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci[4] }));
            board.setPosition(puzzle.chess.fen(), squares(puzzle.solution.at(-1)), { animate: false });
            setFinished(true);
        },

        hint() {
            if (!puzzle || finished) return;
            const h = hintOf(puzzle);
            if (!h) return;
            on.hint(h, hintStep > 0);
            board.clearMarks();
            board.mark([h.from], 'hint');
            if (hintStep > 0) board.arrow(h.from, h.to, 'hint');
            hintStep += 1;
        },

        async solution() {
            if (!puzzle || finished) return;
            const g = ++gen; // cancels a pending slide-back of a wrong move
            board.unmark('wrong');
            if (lastSquares) board.setPosition(puzzle.chess.fen(), lastSquares, { animate: false });
            const p = puzzle;
            on.solution();
            board.setInteractive(false);
            setFinished(true);
            board.clearMarks();
            for (let i = p.step; i < p.solution.length; i++) {
                const [from, to] = squares(p.solution[i]);
                p.chess.move({ from, to, promotion: p.solution[i][4] });
                board.setPosition(p.chess.fen(), [from, to]);
                await wait(650);
                if (g !== gen) return; // the visitor moved on to another puzzle
            }
            on.end('shown');
        },
    };
}
