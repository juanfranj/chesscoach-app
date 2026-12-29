// Anonymous counts with Umami (no cookies; what is kept is in the privacy policy). If it does not load, or the visitor
// blocks it, nothing else changes.

/** { store, slot } for a link that leads to a download, null for any other. */
export function storeClick(href) {
    const { hostname, searchParams } = new URL(href);
    if (hostname === 'play.google.com') {
        const slot = new URLSearchParams(searchParams.get('referrer') ?? '').get('utm_content');
        return slot && { store: 'play', slot };
    }
    if (hostname === 'apps.apple.com') {
        const slot = searchParams.get('ct')?.split('_').at(-1);
        return slot ? { store: 'ios', slot } : null;
    }
    return null;
}

export function track(name, data) {
    globalThis.umami?.track(name, data);
}
