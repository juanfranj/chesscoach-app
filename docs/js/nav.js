/* The header, on every page. The phone menu is a <details>, so it opens without this file: this closes it
   with Escape (giving the focus back) and when a link stays on the same page. It also takes the Download
   button straight to the store of the phone, and counts the clicks that lead to a store. */
import { visitorStore } from '/js/common/store-link.js';
import { storeClick, track } from '/js/common/measure.js';

const store = visitorStore();
if (store) {
    document.documentElement.dataset.store = store;
    document.querySelectorAll('[data-ios][data-android]').forEach((a) => { a.href = a.dataset[store]; });
}

function countStore(e) {
    const link = e.target.closest('a[href]');
    const click = link && storeClick(link.href);
    if (click) track('store', click);
}
document.addEventListener('click', countStore);
document.addEventListener('auxclick', (e) => { if (e.button === 1) countStore(e); });

document.querySelector('[data-today]').textContent = new Date().toLocaleDateString(
    document.documentElement.lang === 'es' ? 'es' : 'en-GB', { day: 'numeric', month: 'long' });

const menu = document.querySelector('.site-menu');
document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || !menu.open) return;
    menu.open = false;
    menu.querySelector('summary').focus();
});
// The panel covers the page: when the focus goes on to it, the menu closes.
menu.addEventListener('focusout', (e) => { if (e.relatedTarget && !menu.contains(e.relatedTarget)) menu.open = false; });
menu.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => { menu.open = false; }));
