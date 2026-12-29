// Which store a visitor's device uses. Everything here is an extra: without it both stores are on the page.

/** 'ios', 'android', or null on a computer. An iPad says it is a Mac, but no Mac has a touch screen. */
export function storeFor(userAgent = '', maxTouchPoints = 0) {
    if (/iPhone|iPad|iPod/.test(userAgent)) return 'ios';
    if (/Macintosh/.test(userAgent) && maxTouchPoints > 1) return 'ios';
    if (/Android/.test(userAgent)) return 'android';
    return null;
}

export const visitorStore = () => storeFor(navigator.userAgent, navigator.maxTouchPoints);
