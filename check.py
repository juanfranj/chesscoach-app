#!/usr/bin/env python3
"""Checks the built site in docs/ before it is published.

Run after build.py. Exits 1 and lists every problem it finds; prints OK otherwise.
"""
import datetime
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'docs')
SITE = 'https://chesscoach-app.com'
import build  # the page list and URL scheme live in one place

BILINGUAL = build.BILINGUAL
ENGLISH_ONLY = build.ENGLISH_ONLY
# The App Store listing is the one place the old spelling is still the real name. The structured
# data also names it, as an alias, so search engines tie both spellings together.
ALLOWED_OLD_BRAND = ('CheesCoach: AI Chess Coach', 'CheesCoach: Ajedrez con IA')

problems = []


def fail(msg):
    problems.append(msg)


def url_of(page, lang):
    return build.abs_url(page, lang)


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs, self.alternates, self.canonical, self.lang = [], {}, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a.get('href')
        if tag == 'link' and a.get('rel') == 'alternate' and a.get('hreflang'):
            self.alternates[a['hreflang']] = a.get('href')
        for key in ('href', 'src'):
            if a.get(key):
                self.refs.append(a[key])


def check_page(path, page, lang):
    rel = os.path.relpath(path, OUT)
    if not os.path.exists(path):
        fail(f'{rel}: missing')
        return
    html = open(path, encoding='utf-8').read()
    for bad in ('data-en=', 'data-es=', '{{', '<!--INCLUDE', 'data-en-alt', 'data-es-alt', 'data-en-label', 'data-es-label',
                'setLang(', 'applyLang', 'data-nav=',
                'juanfranj.github.io/cheescoach', '<!--LANG-'):
        if bad in html:
            fail(f'{rel}: still contains {bad!r}')
    # Every page here is in the sitemap; a noindex on one makes Search Console flag it.
    if re.search(r'<meta name="robots" content="[^"]*noindex', html):
        fail(f'{rel}: is in the sitemap but says noindex')
    stripped = re.sub(r'<script type="application/ld\+json">.*?</script>', '', html, flags=re.S)
    for ok in ALLOWED_OLD_BRAND:
        stripped = stripped.replace(ok, '')
    if 'CheesCoach' in stripped:
        fail(f'{rel}: says CheesCoach outside the App Store name')

    p = Links()
    p.feed(html)
    if p.lang != lang:
        fail(f'{rel}: <html lang="{p.lang}">, expected "{lang}"')
    if p.canonical != url_of(page, lang):
        fail(f'{rel}: canonical {p.canonical}, expected {url_of(page, lang)}')
    if page in BILINGUAL:
        expected = {'en': url_of(page, 'en'), 'es': url_of(page, 'es'), 'x-default': url_of(page, 'en')}
        if p.alternates != expected:
            fail(f'{rel}: hreflang {p.alternates}, expected {expected}')
    for ref in p.refs:
        u = urlparse(ref)
        if u.scheme or ref.startswith(('#', 'mailto:', '//', 'data:')):
            continue
        if u.path.startswith('/'):  # root-absolute: the play/puzzles scripts and data
            target = os.path.normpath(os.path.join(OUT, u.path.lstrip('/')))
        else:
            target = os.path.normpath(os.path.join(os.path.dirname(path), u.path))
        if u.path.endswith('/') or u.path == '':
            target = os.path.join(target, 'index.html')
        if not os.path.exists(target):
            fail(f'{rel}: broken link {ref}')


def check_chrome(path, page, lang):
    """One header, one footer and one <main> on every page, the same ones everywhere."""
    if not os.path.exists(path):
        return
    rel = os.path.relpath(path, OUT)
    html = open(path, encoding='utf-8').read()
    once = {'site header': '<header class="site-nav"', 'footer': '<footer class="site-footer"', '<main>': '<main',
            'nav.css': 'css/nav.css"', 'nav.js': 'js/nav.js"', 'visit count': '<script async src="https://cloud.umami.is/script.js"', 'skip link': 'class="skip-link" href="#content"',
            'id="content"': 'id="content"', 'download button': 'class="site-nav-cta"'}
    for what, mark in once.items():
        n = html.count(mark)
        if n != 1:
            fail(f'{rel}: {n} × {what}, expected 1')
    for ct in re.findall(r'[?;&]ct=([^&"]+)', html):  # App Store Connect takes 40 characters at most
        if len(ct) > 40 or not re.fullmatch(rf'web_\w+_{lang}_[a-z]+', ct):
            fail(f'{rel}: App Store campaign {ct}')
    for old in ('class="navbar', 'class="appbar', 'class="footer"', 'id="nav-links"', 'hamburger'):
        if old in html:
            fail(f'{rel}: old menu left behind ({old})')
    nav = re.search(r'<nav class="site-nav-links".*?</nav>', html, re.S)
    base = f'{SITE}/es/' if lang == 'es' else f'{SITE}/'
    got = [urljoin(base, h) for h in re.findall(r'href="([^"]+)"', nav.group(0))] if nav else []
    want = [urljoin(base, h) for h in build.nav_targets(lang)]
    if got != want:
        fail(f'{rel}: menu goes to {got}, expected {want}')
    if build.nav_section(page) and not re.search(r'aria-current="(?:page|true)"', nav.group(0) if nav else ''):
        fail(f'{rel}: the menu does not mark the current section')
    if page in ENGLISH_ONLY and 'data-lang-link' in html:
        fail(f'{rel}: offers a language it does not have')


def check_loose_pages():
    """404 and get are copied as they are, so nothing above looks at their links."""
    for name in ('404.html', 'get.html'):
        html = open(os.path.join(OUT, name), encoding='utf-8').read()
        if '<meta name="robots" content="noindex">' not in html:
            fail(f'{name}: must say noindex')
        for ref in re.findall(r'(?:href|src)="(/[^"#?]*)', html):
            path = os.path.join(OUT, ref.lstrip('/'))
            if not any(os.path.exists(p) for p in (path, path + '.html')):
                fail(f'{name}: broken link {ref}')


def check_script_paths():
    """fetch() and new Worker() in our JS must use root-absolute paths: the same file runs
    under /es/, where a relative path would point at /es/data/... and 404."""
    for folder, _, files in os.walk(os.path.join(OUT, 'js')):
        if 'vendor' in folder or 'engine' in folder:
            continue
        for name in files:
            if not name.endswith('.js'):
                continue
            text = open(os.path.join(folder, name), encoding='utf-8').read()
            for call in re.findall(r'(?:fetch|new Worker)\(\s*[`\'"]([^`\'"]+)', text):
                if not call.startswith('/'):
                    fail(f'{os.path.relpath(os.path.join(folder, name), OUT)}: relative path {call!r}; use /...')


def check_module_scripts():
    """The interactive pages exist in both languages and load their modules from the root."""
    for page in ('puzzles', 'daily', 'play'):
        if page not in build.META:
            continue
        for lang in ('en', 'es'):
            path = os.path.join(OUT, 'es', build.page_file(page, 'es')) if lang == 'es' else os.path.join(OUT, build.page_file(page))
            if not os.path.exists(path):
                fail(f'{page} ({lang}): missing')
                continue
            for src in re.findall(r'<script type="module" src="([^"]+)"', open(path, encoding='utf-8').read()):
                if not src.startswith('/'):
                    fail(f'{os.path.relpath(path, OUT)}: module script {src!r} must start with /')


def main():
    if not os.path.isdir(OUT):
        print('FAIL: docs/ does not exist; run build.py first')
        return 1
    for page in BILINGUAL:
        check_page(os.path.join(OUT, build.page_file(page)), page, 'en')
        check_page(os.path.join(OUT, 'es', build.page_file(page, 'es')), page, 'es')
    for page in ENGLISH_ONLY:
        check_page(os.path.join(OUT, build.page_file(page)), page, 'en')
    for page in build.META:
        check_chrome(os.path.join(OUT, build.page_file(page)), page, 'en')
        if page in BILINGUAL:
            check_chrome(os.path.join(OUT, 'es', build.page_file(page, 'es')), page, 'es')
    check_loose_pages()
    check_script_paths()
    check_module_scripts()
    for extra in ('CNAME', 'robots.txt', 'sitemap.xml', '404.html', 'get.html', '.nojekyll'):
        if not os.path.exists(os.path.join(OUT, extra)):
            fail(f'{extra}: missing')
    if os.path.exists(os.path.join(OUT, 'CNAME')):
        if open(os.path.join(OUT, 'CNAME')).read().strip() != 'chesscoach-app.com':
            fail('CNAME: wrong domain')
    if os.path.exists(os.path.join(OUT, 'sitemap.xml')):
        locs = re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(OUT, 'sitemap.xml')).read())
        want = sorted([url_of(p, l) for p in BILINGUAL for l in ('en', 'es')] +
                      [url_of(p, 'en') for p in ENGLISH_ONLY])
        if sorted(locs) != want:
            fail(f'sitemap.xml: {len(locs)} URLs, expected {len(want)}')
        alts = re.findall(r'<xhtml:link rel="alternate" hreflang="[^"]+" href="([^"]+)"/>',
                          open(os.path.join(OUT, 'sitemap.xml')).read())
        if len(alts) != 3 * 2 * len(BILINGUAL) or any(a not in want for a in alts):
            fail(f'sitemap.xml: {len(alts)} alternates, expected {3 * 2 * len(BILINGUAL)} pointing at listed URLs')
    age = (datetime.date.today() - datetime.date.fromisoformat(build.RATING['date'])).days
    if age > 60:
        print(f'NOTE: the Google Play rating is {age} days old; look it up and update RATING in build.py')
    if problems:
        print('FAIL')
        for p in problems:
            print(' -', p)
        return 1
    print(f'OK: {len(BILINGUAL) * 2 + len(ENGLISH_ONLY)} pages')
    return 0


if __name__ == '__main__':
    sys.exit(main())
