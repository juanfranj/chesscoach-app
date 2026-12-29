import { test } from 'node:test';
import assert from 'node:assert/strict';
import { storeClick } from '../src/js/common/measure.js';

const PLAY = 'https://play.google.com/store/apps/details?id=com.app.cheescoach';

test('a store link says which store and which button', () => {
    assert.deepEqual(storeClick(`${PLAY}&referrer=utm_source%3Dchesscoach-app.com%26utm_medium%3Dwebsite%26utm_campaign%3Dweb_index_en%26utm_content%3Dhero`),
        { store: 'play', slot: 'hero' });
    assert.deepEqual(storeClick('https://apps.apple.com/app/apple-store/id6790447113?pt=129140502&ct=web_play_en_result&mt=8'),
        { store: 'ios', slot: 'result' });
});

test('writing a review or moving around the site is not a download', () => {
    for (const other of [`${PLAY}&showAllReviews=true`, 'https://apps.apple.com/app/id6790447113?action=write-review',
        'https://chesscoach-app.com/es/ayuda', 'mailto:juanfrandevs@gmail.com']) {
        assert.equal(storeClick(other), null, other);
    }
});
