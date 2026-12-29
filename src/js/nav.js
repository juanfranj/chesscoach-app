/* The phone menu is a <details>, so it opens without this file. This closes it with Escape
   (giving the focus back) and when a link stays on the same page. */
(function () {
    'use strict';
    var menu = document.querySelector('.site-menu');
    if (!menu) return;
    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape' || !menu.open) return;
        menu.open = false;
        menu.querySelector('summary').focus();
    });
    menu.querySelectorAll('a').forEach(function (a) {
        a.addEventListener('click', function () { menu.open = false; });
    });
})();
