import { test } from 'node:test';
import assert from 'node:assert/strict';
import { storeFor } from '../src/js/common/store-link.js';

const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1';
const MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Safari/605.1.15';
const ANDROID = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Mobile Safari/537.36';
const WINDOWS = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36';

test('store: an iPhone goes to the App Store', () => assert.equal(storeFor(IPHONE, 5), 'ios'));
test('store: an iPad says it is a Mac and has a touch screen', () => assert.equal(storeFor(MAC, 5), 'ios'));
test('store: a real Mac has no store of its own', () => assert.equal(storeFor(MAC, 0), null));
test('store: Android goes to Google Play', () => assert.equal(storeFor(ANDROID, 5), 'android'));
test('store: a touch Windows laptop is not a phone', () => assert.equal(storeFor(WINDOWS, 10), null));
test('store: no user agent, no guess', () => assert.equal(storeFor(undefined, undefined), null));
