#!/usr/bin/env python3
"""Builds the static site in docs/ from the bilingual sources in src/.

The pages in src/ are written once, with every translatable element carrying
data-en / data-es (and data-en-alt / data-en-label for alt and aria-label).
Google indexes one language per URL, so instead of swapping text with
JavaScript this writes two plain HTML pages per source page:

    docs/<page>.html      English (x-default)
    docs/es/<page>.html   Spanish

Each one gets its own <title>, description, canonical, hreflang alternates
and Open Graph tags, and the EN/ES toggle becomes a pair of links.
Standard library only. Run it, then check.py, then commit docs/.
"""
import html
import json
import os
import re
import shutil
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'docs')
SITE = 'https://chesscoach-app.com'
DOMAIN = 'chesscoach-app.com'
LANG_KEY = 'cheescoach-lang'   # where a visitor's EN/ES choice is kept, per origin
OG_IMAGE = SITE + '/images/og-card-v2.jpg'

# (title, description) per page and language.
META = {
    'index': {
        'en': ('Chess Coach: AI chess coach app that explains your mistakes',
               'Play, then find out what went wrong: the engine on your phone calculates and an AI coach '
               'explains it. Openings, endgames and calculation training.'),
        'es': ('Chess Coach: entrenador de ajedrez con IA que analiza tus partidas',
               'Juega y descubre qué falló: el motor de tu móvil calcula y un coach con IA te lo explica. '
               'Aperturas, finales y cálculo en iPhone y Android.'),
    },
    'api-setup': {
        'en': ('Set up an AI provider — Chess Coach',
               'Which AI provider to connect to Chess Coach, what it costs per analysis, and how to get an API key.'),
        'es': ('Configura un proveedor de IA — Chess Coach',
               'Qué proveedor de IA conectar a Chess Coach, cuánto cuesta cada análisis y cómo conseguir una API key.'),
    },
    'openai-setup': {
        'en': ('OpenAI API key setup — Chess Coach',
               'Step-by-step guide to create an OpenAI API key and use it in Chess Coach.'),
        'es': ('Cómo crear una API key de OpenAI — Chess Coach',
               'Guía paso a paso para crear una API key de OpenAI y usarla en Chess Coach.'),
    },
    'deepseek-setup': {
        'en': ('DeepSeek API key setup — Chess Coach',
               'Step-by-step guide to create a DeepSeek API key, add funds and use it in Chess Coach.'),
        'es': ('Cómo crear una API key de DeepSeek — Chess Coach',
               'Guía paso a paso para crear una API key de DeepSeek, añadir saldo y usarla en Chess Coach.'),
    },
    'gemini-setup': {
        'en': ('Google Gemini API key setup — Chess Coach',
               'Step-by-step guide to create a Google Gemini API key and use it in Chess Coach.'),
        'es': ('Cómo crear una API key de Google Gemini — Chess Coach',
               'Guía paso a paso para crear una API key de Google Gemini y usarla en Chess Coach.'),
    },
    'claude-setup': {
        'en': ('Anthropic Claude API key setup — Chess Coach',
               'Step-by-step guide to create an Anthropic Claude API key and use it in Chess Coach.'),
        'es': ('Cómo crear una API key de Anthropic Claude — Chess Coach',
               'Guía paso a paso para crear una API key de Anthropic Claude y usarla en Chess Coach.'),
    },
    'qwen-setup': {
        'en': ('Qwen API key setup — Chess Coach',
               'Step-by-step guide to create a Qwen API key in Alibaba Cloud Model Studio and use it in Chess Coach.'),
        'es': ('Cómo crear una API key de Qwen — Chess Coach',
               'Guía paso a paso para crear una API key de Qwen en Alibaba Cloud Model Studio y usarla en Chess Coach.'),
    },
    'terms': {
        'en': ('Terms of use — Chess Coach',
               'The terms for using Chess Coach: purchases, credits, your own API key, online play and your rights.'),
        'es': ('Términos de uso — Chess Coach',
               'Las condiciones de uso de Chess Coach: compras, créditos, tu propia clave de API, juego online y tus derechos.'),
    },
    'privacy-policy': {
        'en': ('Privacy policy — Chess Coach',
               'How Chess Coach handles your data: what stays on your device, what is sent and why, and how to '
               'delete your account.'),
        'es': ('Política de privacidad — Chess Coach',
               'Cómo trata Chess Coach tus datos: qué se queda en tu dispositivo, qué se envía y por qué, y cómo '
               'borrar tu cuenta.'),
    },
    'ai-chess-coach': {
        'slug': {'es': 'analizar-partidas-de-ajedrez'},
        'en': ('AI chess game analysis and review: what went wrong | Chess Coach',
               'Review your chess games: the engine on your phone grades every move and an AI coach explains '
               'each mistake in plain words, for your rating. iPhone, iPad and Android.'),
        'es': ('Analizar partidas de ajedrez con IA: qué falló y por qué',
               'Analiza tus partidas con el motor de tu móvil y un coach con IA que te explica cada error en '
               'palabras claras y para tu nivel. iPhone, iPad y Android.'),
    },
    'chess-opening-trainer': {
        'slug': {'es': 'entrenador-de-aperturas'},
        'en': ('Chess opening trainer app with spaced repetition | Chess Coach',
               'Learn chess openings with spaced repetition, fix the mistakes from your own games and play '
               'your lines against Maia, a human-like rival. The Italian Game is free.'),
        'es': ('App para aprender aperturas de ajedrez con repetición espaciada',
               'Aprende aperturas con repetición espaciada, corrige los errores de tus partidas y juega tus '
               'líneas contra Maia, que juega como una persona. La Italiana es gratis.'),
    },
    'woodpecker-method': {
        'slug': {'es': 'metodo-pajaro-carpintero'},
        'en': ('The Woodpecker method: how to do it, and an app for it',
               'The Woodpecker method explained: the set, the seven cycles from 28 days to one, and an app that '
               'runs them for you with two sets of 150 positions.'),
        'es': ('Método del pájaro carpintero en ajedrez: qué es y cómo hacerlo',
               'El método del pájaro carpintero explicado: el set, los siete ciclos de 28 días a uno y una app '
               'que los lleva por ti con dos sets de 150 posiciones.'),
    },
    'app': {
        'slug': {'en': 'chess-coach-app', 'es': 'app-de-ajedrez'},
        'en': ('Chess app with a coach for iPhone, iPad and Android | Chess Coach',
               'What Chess Coach does, what is free and what is Premium. Play, understand your mistakes and train '
               'your weak spots. No ads, no subscription.'),
        'es': ('App de ajedrez con coach para iPhone y Android | Chess Coach',
               'Qué hace Chess Coach, qué es gratis y qué es Premium. Juega, entiende tus errores y entrena tus '
               'puntos débiles. Sin anuncios ni suscripción.'),
    },
    'play': {
        'slug': {'en': 'play-chess-against-computer', 'es': 'jugar-al-ajedrez-contra-la-maquina'},
        'en': ('Play chess against the computer free | Chess Coach',
               'Play chess against the computer free in your browser, no sign-up. 5 opponents from beginner to '
               'expert and a quick review of your game at the end.'),
        'es': ('Jugar al ajedrez contra la máquina gratis | Chess Coach',
               'Juega al ajedrez contra la máquina gratis en el navegador, sin registro. 5 rivales, de principiante a '
               'experto, y un repaso rápido de tu partida al terminar.'),
    },
    'puzzles': {
        'slug': {'en': 'chess-puzzles', 'es': 'puzzles-de-ajedrez'},
        'en': ('Chess puzzles: free tactics trainer, no sign-up | Chess Coach',
               'Free chess puzzles in your browser, no sign-up: a rating that adapts to you, a puzzle of the '
               'day and real games from beginner to master. 35,000 more in the app.'),
        'es': ('Puzzles de ajedrez gratis, sin registro | Chess Coach',
               'Puzles de ajedrez gratis en el navegador y sin registro: un rating que se adapta a ti, el puzle '
               'del día y partidas reales de principiante a maestro.'),
    },
    'daily': {
        'slug': {'en': 'daily-chess-puzzle', 'es': 'puzle-del-dia'},
        'en': ('Daily chess puzzle: one a day, free | Chess Coach',
               'A new chess puzzle every day, the same one for everyone. Solve it in your browser, without an account, '
               'and share your result.'),
        'es': ('Puzle de ajedrez del día, gratis | Chess Coach',
               'Un puzle de ajedrez nuevo cada día, el mismo para todos. Resuélvelo en el navegador, sin cuenta, y '
               'comparte tu resultado.'),
    },
    'chess-bots': {
        'slug': {'es': 'jugar-contra-bots-de-ajedrez'},
        'en': ('Chess bots to play against, beginner to grandmaster | Chess Coach',
               'Twenty chess bots with a rating and a style, from beginner to grandmaster, including Maia bots '
               'that play like humans. Free, offline, on iPhone and Android.'),
        'es': ('Jugar al ajedrez contra bots por niveles | Chess Coach',
               'Veinte bots de ajedrez con nivel y estilo, de principiante a gran maestro, incluidos bots Maia '
               'que juegan como personas. Gratis y sin conexión en iPhone y Android.'),
    },
    'learn': {
        'slug': {'es': 'aprender'},
        'en': ('Chess guides: openings, tactics and endgames | Chess Coach',
               'Eight short guides to play better chess: from the first rules to openings, pawn structures, endgames, '
               'calculation and how to go over your own games.'),
        'es': ('Guías de ajedrez: aperturas, táctica y finales | Chess Coach',
               'Ocho guías cortas para jugar mejor al ajedrez: de las primeras reglas a las aperturas, las '
               'estructuras de peones, los finales y el cálculo.'),
    },
    'help': {
        'slug': {'es': 'ayuda'},
        'en': ('Help: Premium, credits, accounts and games | Chess Coach',
               'Answers to the questions we get most: a purchase that does not show up, credits for the coach, moving '
               'to another phone and using the app offline.'),
        'es': ('Ayuda: Premium, créditos, cuenta y partidas | Chess Coach',
               'Las dudas que más nos llegan: una compra que no aparece, los créditos del coach, cambiar de móvil y '
               'usar la app sin conexión.'),
    },
    'whats-new': {
        'slug': {'es': 'novedades'},
        'en': ("What's new in the app, version by version | Chess Coach",
               'What each version of Chess Coach brings to iPhone, iPad and Android, newest first.'),
        'es': ('Novedades de la app, versión a versión | Chess Coach',
               'Lo que trae cada versión de Chess Coach para iPhone, iPad y Android, de la más nueva a la más antigua.'),
    },
    'about': {
        'slug': {'es': 'quienes-somos'},
        'en': ('About us: who makes Chess Coach and how | Chess Coach',
               'Chess Coach is made by JuanfranDevs. The engine finds the move, the coach explains it in plain words, '
               'and there are no ads.'),
        'es': ('Quiénes somos: quién hace Chess Coach y cómo | Chess Coach',
               'Chess Coach la hace JuanfranDevs. El motor encuentra la jugada, el coach te la explica con palabras y no '
               'hay anuncios.'),
    },
    'learn-chess': {
        'slug': {'es': 'aprender-ajedrez-desde-cero'},
        'en': ('Learn chess from scratch: a step-by-step course app | Chess Coach',
               'Learn chess on your phone, from how the pieces move to past 2000: five courses with theory, '
               'puzzles, openings and games against bots. The first course is free.'),
        'es': ('Aprender ajedrez desde cero: curso paso a paso | Chess Coach',
               'Aprende ajedrez en el móvil, desde cómo se mueven las piezas hasta más de 2000: cinco cursos '
               'con teoría, puzzles, aperturas y partidas contra bots. El primero es gratis.'),
    },
    'chess-pawn-structures': {
        'slug': {'es': 'estructuras-de-peones'},
        'en': ('Chess pawn structures: the 25 that decide the middlegame',
               'The 25 chess pawn structures to know, from the isolated queen pawn to the Carlsbad and the '
               'Maróczy bind: how to recognise each one and how to practise the plans.'),
        'es': ('Estructuras de peones en ajedrez: las 25 más importantes',
               'Las 25 estructuras de peones que hay que conocer, del peón dama aislado a la Carlsbad y el '
               'ligado de Maróczy: cómo reconocerlas y cómo practicar sus planes.'),
    },
    'how-to-calculate-in-chess': {
        'slug': {'es': 'como-calcular-en-ajedrez'},
        'en': ('How to calculate in chess: a method and how to train it',
               'A simple method to calculate in chess (read the position, candidate moves, forcing lines, the '
               'best reply) and two ways to train it: decisions and the Woodpecker method.'),
        'es': ('Cómo calcular en ajedrez: un método y cómo entrenarlo',
               'Un método sencillo para calcular en ajedrez (leer la posición, candidatas, líneas forzadas, la '
               'mejor respuesta) y dos formas de entrenarlo: decisiones y pájaro carpintero.'),
    },
    'essential-chess-endgames': {
        'slug': {'es': 'finales-de-ajedrez'},
        'en': ('Essential chess endgames: the 100 to know and how to practise',
               'The 100 essential chess endgames by family: king and pawn, rook, queen, bishop and knight. '
               'Which win, which draw, and how to practise them.'),
        'es': ('Finales de ajedrez que hay que saber: los 100 básicos',
               'Los 100 finales básicos de ajedrez por familias: rey y peones, torre, dama, alfil y caballo. '
               'Cuáles ganan, cuáles son tablas y cómo practicarlos.'),
    },
    'hu-chess-rules': {
        'en': ('HU Chess community rules — Chess Coach',
               'The rules for nicknames and behaviour in HU Chess, how to report or block a player, and what '
               'happens after a report.'),
        'es': ('Normas de la comunidad de HU Chess — Chess Coach',
               'Las normas sobre nicknames y comportamiento en HU Chess, cómo denunciar o bloquear a un jugador y '
               'qué pasa después de una denuncia.'),
    },
    'open-source': {
        'en': ('Open source and corresponding source — Chess Coach',
               'Open-source licences and the GPLv3 corresponding-source offer for the chess engines distributed '
               'with Chess Coach.'),
    },
}
BILINGUAL = [p for p in META if 'es' in META[p]]
ENGLISH_ONLY = [p for p in META if 'es' not in META[p]]
ASSETS = ['media', 'css', 'js', 'images', 'data', 'engine-source', 'app_icon_chesscoach.png']
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


def page_file(page, lang='en'):
    """The published file name. A page can have its own Spanish slug (META[page]['slug']['es']),
    because the words in a URL are words people search for."""
    return META[page].get('slug', {}).get(lang, page) + '.html'


def abs_url(page, lang):
    path = '' if page == 'index' else page_file(page, lang)
    return f'{SITE}/{"es/" if lang == "es" else ""}{path}'


def rel_link(page, from_lang, to_lang):
    """Relative link from a page in one language to the same page in another."""
    name = '' if page == 'index' else page_file(page, to_lang)
    if from_lang == to_lang:
        return name or './'
    return ('es/' + name) if to_lang == 'es' else ('../' + name)


class Translatables(HTMLParser):
    """Finds the source ranges of every element that carries data-en."""

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.line_starts = [0]
        for m in re.finditer('\n', text):
            self.line_starts.append(m.end())
        self.stack = []      # (tag, is_translatable, start, start_tag_end, attrs)
        self.found = []      # (start, start_tag_end, content_end, attrs)

    def abs_pos(self):
        line, col = self.getpos()
        return self.line_starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        start = self.abs_pos()
        end = start + len(self.get_starttag_text())
        a = dict(attrs)
        if tag in VOID:
            return
        self.stack.append((tag, 'data-en' in a, start, end, a))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        pos = self.abs_pos()
        while self.stack:
            t, translatable, start, end, a = self.stack.pop()
            if t == tag:
                if translatable:
                    self.found.append((start, end, pos, a))
                return
            if translatable:
                # Implicitly closed (<li> or <p> without its end tag): its text would stay in English.
                raise ValueError(f'<{t}> with data-en at offset {start} is never closed')
        raise ValueError(f'unmatched </{tag}> at offset {pos}')


def translate(text, lang, name):
    """Puts each data-en element's text in `lang`, like the old applyLang did."""
    parser = Translatables(text)
    parser.feed(text)
    parser.close()
    if parser.stack and any(t[1] for t in parser.stack):
        raise ValueError(f'{name}: a data-en element is never closed')
    found = sorted(parser.found)
    for (s1, _, e1, _), (s2, _, _, _) in zip(found, found[1:]):
        if s2 < e1:
            raise ValueError(f'{name}: nested data-en elements at offset {s2}')
    out, last = [], 0
    for start, tag_end, content_end, attrs in found:
        value = attrs.get('data-' + lang)
        if value is None:
            raise ValueError(f'{name}: element at {start} has no data-{lang}')
        out.append(text[last:start])
        out.append(rebuild_tag(text[start:tag_end], lang))
        out.append(value)
        last = content_end
    out.append(text[last:])
    text = ''.join(out)

    def fix_tag(m):
        return rebuild_tag(m.group(0), lang)

    # Tags left with data-*: images (alt) and landmarks (aria-label). Their values hold no < or >.
    return re.sub(r'<[a-zA-Z][^<>]*\sdata-(?:en|es)[^<>]*>', fix_tag, text)


ATTR = re.compile(r'\s+([^\s=>/]+)(?:\s*=\s*("[^"]*"|\'[^\']*\'|[^\s>]+))?')


def rebuild_tag(tag, lang):
    """Rewrites one start tag: applies data-<lang>-alt/-label/-src/-poster and drops every data-en*/data-es*.

    Quote-aware, because data-en values can contain markup such as <strong>."""
    m = re.match(r'<([a-zA-Z][\w-]*)', tag)
    name, rest = m.group(1), tag[m.end():]
    closing = '/>' if rest.rstrip().endswith('/>') else '>'
    attrs = [(a.group(1), a.group(2)) for a in ATTR.finditer(rest)]
    values = dict(attrs)
    swaps = {'alt': values.get(f'data-{lang}-alt'), 'aria-label': values.get(f'data-{lang}-label'),
             'src': values.get(f'data-{lang}-src'), 'poster': values.get(f'data-{lang}-poster')}
    kept, seen = [], set()
    for key, val in attrs:
        if re.match(r'data-(?:en|es)(?:-alt|-label|-src|-poster)?$', key):
            continue
        if key in swaps and swaps[key] is not None:
            val = swaps[key]
        seen.add(key)
        kept.append(key if val is None else f'{key}={val}')
    for key, val in swaps.items():
        if val is not None and key not in seen:
            kept.append(f'{key}={val}')
    return '<' + name + ''.join(' ' + k for k in kept) + closing


def rewrite_relative(text):
    """In es/, point bilingual pages at their Spanish file and everything else one level up."""
    spanish = {page_file(p): page_file(p, 'es') for p in BILINGUAL}

    def fix(m):
        attr, value = m.group(1), m.group(2)
        if re.match(r'^(?:[a-z]+:|#|/|//)', value):
            return m.group(0)
        path = re.split(r'[#?]', value)[0]
        if path in spanish:
            return f'{attr}="{spanish[path]}{value[len(path):]}"'
        return f'{attr}="../{value}"'

    return re.sub(r'\b(href|src|poster)="([^"]*)"', fix, text)


def head_block(page, lang):
    title, desc = META[page][lang]
    e = lambda s: html.escape(s, quote=True)
    lines = [
        f'<title>{e(title)}</title>',
        f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{abs_url(page, lang)}">',
    ]
    if page in BILINGUAL:
        lines += [
            f'<link rel="alternate" hreflang="en" href="{abs_url(page, "en")}">',
            f'<link rel="alternate" hreflang="es" href="{abs_url(page, "es")}">',
            f'<link rel="alternate" hreflang="x-default" href="{abs_url(page, "en")}">',
        ]
    lines += [
        f'<meta property="og:site_name" content="Chess Coach">',
        f'<meta property="og:type" content="{"website" if page == "index" else "article"}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{abs_url(page, lang)}">',
        f'<meta property="og:image" content="{OG_IMAGE}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:locale" content="{"es_ES" if lang == "es" else "en_GB"}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{OG_IMAGE}">',
    ]
    if page in BILINGUAL:
        lines.append(f'<meta property="og:locale:alternate" content="{"en_GB" if lang == "es" else "es_ES"}">')
    if lang == 'en' and page in BILINGUAL:
        # A Spanish reader who arrives on an English URL (an old link, the app) lands on Spanish,
        # unless they picked English on this site. Googlebot crawls without Accept-Language, so it
        # stays on the English page and reaches the Spanish one through hreflang.
        # The one exception is the visitor who just tapped EN on the Spanish page and could not store
        # the choice (storage blocked): the referrer tells us, so they are not sent straight back.
        es = rel_link(page, 'en', 'es')
        lines.append(
            '<script>(function(){var s=null;try{s=localStorage.getItem("' + LANG_KEY + '")}catch(e){}'
            'var es="' + es + '",back=(document.referrer||"").split("#")[0]===new URL(es,location.href).href;'
            'if(s==="es"||(s===null&&!back&&/^es\\b/i.test(navigator.language||"")))'
            '{location.replace(es+location.search+location.hash)}})();</script>')
    if page not in NO_APP_BANNER:
        lines.append('<meta name="apple-itunes-app" content="app-id=6790447113">')
    if page == 'index':
        lines.append('<script type="application/ld+json">' + json.dumps(structured_data(lang), ensure_ascii=False) + '</script>')
    return '\n    '.join(lines)


def structured_data(lang):
    # WebSite is what gives the result its site name. A MobileApplication block was left out on
    # purpose: Google only accepts it with store ratings, and those are not on this page.
    return {
        '@context': 'https://schema.org',
        '@type': 'WebSite',
        'name': 'Chess Coach',
        'alternateName': ['CheesCoach', 'Chess Coach AI'],
        'url': SITE + '/',
        'inLanguage': 'es' if lang == 'es' else 'en',
    }


def toggle(page, lang, css='lang-toggle', names=('EN', 'ES')):
    if page in ENGLISH_ONLY:
        return ''
    names = dict(zip(('en', 'es'), names))

    def link(to):
        cur = ' class="active" aria-current="page"' if to == lang else ''
        return (f'<a href="{rel_link(page, lang, to)}" hreflang="{to}" lang="{to}" '
                f'data-lang-link="{to}"{cur}>{names[to]}</a>')
    label = 'Idioma' if lang == 'es' else 'Language'
    return f'<div class="{css}" role="group" aria-label="{label}">{link("en")}{link("es")}</div>'


REMEMBER_CHOICE = (
    '<script>document.querySelectorAll("[data-lang-link]").forEach(function(a){'
    'var k=function(){try{localStorage.setItem("' + LANG_KEY + '",a.getAttribute("data-lang-link"))}catch(e){}};'
    'a.addEventListener("click",k);a.addEventListener("auxclick",k)});</script>')


PLAY_LINK = 'https://play.google.com/store/apps/details?id=com.app.cheescoach'
APP_STORE_LINK = 'https://apps.apple.com/app/id6790447113'
APP_STORE_PROVIDER = '129140502'   # pt, from App Store Connect's campaign link generator


def tag_play_links(text, page, lang):
    """Tags the store buttons so each console can tell the website's installs apart.

    Play reads an install referrer as UTM (utm_campaign web_<page>_<lang>); App Store Connect
    reads pt + ct (ct web_<page>_<lang>_hero, max 40 characters) in the format its generator uses."""
    name = 'home' if page == 'index' else page.replace('-', '_')
    campaign = f'web_{name}_{lang}'
    referrer = ('utm_source%3Dchesscoach-app.com%26utm_medium%3Dwebsite'
                f'%26utm_campaign%3D{campaign}%26utm_content%3Dhero')
    text = text.replace(f'href="{PLAY_LINK}"', f'href="{PLAY_LINK}&amp;referrer={referrer}"')
    apple = (f'https://apps.apple.com/app/apple-store/id6790447113?pt={APP_STORE_PROVIDER}'
             f'&amp;ct={campaign}_hero&amp;mt=8')
    return text.replace(f'href="{APP_STORE_LINK}"', f'href="{apple}"')


# The four entries of the site menu, in order, and the pages each one covers.
NAV = [
    ('play', 'play-chess-against-computer.html', ['play']),
    ('puzzles', 'chess-puzzles.html', ['puzzles', 'daily']),
    ('learn', 'learn.html', ['learn', 'learn-chess', 'ai-chess-coach', 'chess-opening-trainer', 'chess-pawn-structures',
                                   'essential-chess-endgames', 'how-to-calculate-in-chess', 'woodpecker-method',
                                   'chess-bots']),
    ('app', 'chess-coach-app.html', ['app']),
]


def nav_section(page):
    return next((key for key, _, pages in NAV if page in pages), None)


def mark_section(text, page):
    """data-nav="play" becomes aria-current on the pages of that section, and disappears elsewhere."""
    current = nav_section(page)
    own = {pages[0]: key for key, _, pages in NAV if pages}

    def fix(m):
        if m.group(1) != current:
            return ''
        return f' aria-current="{"page" if own.get(page) == current else "true"}"'
    return re.sub(r'\s+data-nav="([a-z]+)"', fix, text)


def nav_targets(lang):
    """Where the menu goes, relative to the language's folder."""
    links = ' '.join(f'href="{target}"' for _, target, _ in NAV)
    links = rewrite_relative(links) if lang == 'es' else links
    return re.findall(r'href="([^"]*)"', links.replace('"index.html', '"./'))


def include_partials(text):
    """<!--INCLUDE:nav--> pastes src/partials/nav.html: pieces several pages share."""
    return re.sub(r'<!--INCLUDE:([a-z0-9-]+)-->',
                  lambda m: open(os.path.join(SRC, 'partials', m.group(1) + '.html'), encoding='utf-8').read(),
                  text)


def store_links(text, page, lang):
    """{{PLAY:slot}} and {{APPSTORE:slot}} become store links tagged with web_<page>_<lang>[_slot],
    the convention the ASO work reads in Play Console and App Store Connect."""
    name = 'home' if page == 'index' else page.replace('-', '_')
    campaign = f'web_{name}_{lang}'

    def play(m):
        return (f'{PLAY_LINK}&amp;referrer=utm_source%3Dchesscoach-app.com%26utm_medium%3Dwebsite'
                f'%26utm_campaign%3D{campaign}%26utm_content%3D{m.group(1)}')

    def apple(m):
        slot = m.group(1)
        short = name[:40 - len(f'web__{lang}_{slot}')]  # App Store Connect takes 40 characters at most
        return (f'https://apps.apple.com/app/apple-store/id6790447113?pt={APP_STORE_PROVIDER}'
                f'&amp;ct=web_{short}_{lang}_{slot}&amp;mt=8')

    text = re.sub(r'\{\{PLAY:([a-z]+)\}\}', play, text)
    return re.sub(r'\{\{APPSTORE:([a-z]+)\}\}', apple, text)


# The rating on the store's own page, copied by hand: check.py asks for a new look every 60 days.
# No structured data for it: Google does not accept ratings taken from another site.
RATING = {'stars': 4.5, 'reviews': 745, 'date': '2026-12-29'}


def rating(lang):
    stars = str(RATING['stars']).replace('.', ',' if lang == 'es' else '.')
    text = f'en Google Play · {RATING["reviews"]} opiniones' if lang == 'es' else f'on Google Play · {RATING["reviews"]} reviews'
    return ('<p class="store-rating"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="currentColor">'
            '<path d="M12 2.6l2.9 6 6.5.9-4.7 4.6 1.1 6.5L12 17.5l-5.8 3.1 1.1-6.5L2.6 9.5l6.5-.9z"/></svg>'
            f'<strong>{stars}</strong> <span>{text}</span></p>')


def board_svg(fen, last='', wrong=''):
    """A small picture of a position, drawn when the site is built: {{BOARD:fen|e2,e4|d5}} in a page. Decorative."""
    rows = fen.split('/')
    if len(rows) != 8:
        raise ValueError(f'FEN with {len(rows)} rows: {fen}')

    def square(name, css):
        x, y = 'abcdefgh'.index(name[0]) * 50, (8 - int(name[1])) * 50
        return f'<path class="{css}" d="M{x} {y}h50v50h-50z"/>'

    dark = ''.join(f'M{f * 50} {r * 50}h50v50h-50z' for r in range(8) for f in range(8) if (r + f) % 2)
    out = [f'<svg class="mini-board" viewBox="0 0 400 400" aria-hidden="true"><path class="dark" d="{dark}"/>']
    out += [square(s, 'last') for s in last.split(',') if s]
    if wrong:
        out.append(square(wrong, 'wrong'))
    for r, row in enumerate(rows):
        f = 0
        for ch in row:
            if ch.isdigit():
                f += int(ch)
                continue
            if ch.lower() not in 'kqrbnp':
                raise ValueError(f'FEN with an unknown piece {ch!r}: {fen}')
            piece = ('w' if ch.isupper() else 'b') + ch.lower()
            out.append(f'<use href="/images/pieces/staunty.svg#p-{piece}" x="{f * 50}" y="{r * 50}" width="50" height="50"/>')
            f += 1
        if f != 8:
            raise ValueError(f'FEN row {row!r} is not 8 squares: {fen}')
    return ''.join(out) + '</svg>'


# Anonymous visits, without cookies (src/js/common/measure.js adds the clicks). Only on the real site.
# async, never defer: a deferred script holds back every module of the page until it answers.
UMAMI = ('<script async src="https://cloud.umami.is/script.js" data-website-id="99c70a95-73ed-42e6-9b14-41df867ac222" '
         'data-domains="chesscoach-app.com"></script>')


# Pages where Safari's App Store banner would push the board down.
NO_APP_BANNER = ('play', 'puzzles', 'daily')


def faq_schema(text):
    """FAQPage from the page's own <details class="faq-item"> blocks, so the two never disagree."""
    items = re.findall(r'<details class="faq-item"[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>', text, re.S)
    if not items:
        return ''
    clean = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()
    data = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': clean(q), 'acceptedAnswer': {'@type': 'Answer', 'text': clean(a)}}
        for q, a in items]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'


def build_page(page, lang):
    name = page_file(page)
    text = include_partials(open(os.path.join(SRC, name), encoding='utf-8').read())
    text = store_links(text, page, lang)
    text = mark_section(text, page)
    # The header and footer are on every page, and so are their styles and script.
    text = text.replace('</head>', f'    <link rel="stylesheet" href="css/nav.css">\n    {UMAMI}\n</head>', 1)
    text = text.replace('</body>', '<script type="module" src="/js/nav.js"></script>\n</body>', 1)
    text = text.replace('{{RATING}}', rating(lang))
    text = re.sub(r'\{\{BOARD:([^}|]+)\|([^}|]*)\|([^}]*)\}\}', lambda m: board_svg(*m.groups()), text)
    text = translate(text, lang, name) if 'data-en=' in text else text
    text = re.sub(r'<html lang="[^"]*"', f'<html lang="{lang}"', text, count=1)
    # Drop the old head metadata; head_block writes a complete, consistent set.
    text = re.sub(r'\s*<title>.*?</title>', '', text, count=1, flags=re.S)
    text = re.sub(r'\s*<meta\s+(?:name|property)="(?:description|og:[^"]*|twitter:[^"]*)"[^>]*>', '', text)
    text = re.sub(r'\s*<link rel="(?:canonical|alternate)"[^>]*>', '', text)
    if lang == 'es':
        text = rewrite_relative(text)
    # Link the home page by its folder: Google reports /index.html as a duplicate of the canonical /.
    text = re.sub(r'href="(\.\./)?index\.html', lambda m: f'href="{m.group(1) or "./"}', text)
    text = re.sub(r'(<meta name="viewport"[^>]*>)', lambda m: m.group(1) + '\n    ' + head_block(page, lang), text, count=1)
    if '<!--LANG-TOGGLE-->' in text:
        text = text.replace('<!--LANG-TOGGLE-->', toggle(page, lang))
        text = text.replace('<!--LANG-LINKS-->', toggle(page, lang, 'lang-links', ('English', 'Español')))
        if page in BILINGUAL:
            text = text.replace('</body>', REMEMBER_CHOICE + '\n</body>', 1)
    text = text.replace('https://juanfranj.github.io/cheescoach/', SITE + '/')
    text = tag_play_links(text, page, lang)
    faq = faq_schema(text)
    if faq:
        text = text.replace('</head>', '    ' + faq + '\n</head>', 1)
    dest = os.path.join(OUT, 'es', page_file(page, 'es')) if lang == 'es' else os.path.join(OUT, name)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(text)


def sitemap():
    ns = ('xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml"')
    rows = []
    for page in BILINGUAL:
        alts = ''.join(
            f'\n    <xhtml:link rel="alternate" hreflang="{h}" href="{abs_url(page, l)}"/>'
            for h, l in (('en', 'en'), ('es', 'es'), ('x-default', 'en')))
        for lang in ('en', 'es'):
            rows.append(f'  <url>\n    <loc>{abs_url(page, lang)}</loc>{alts}\n  </url>')
    for page in ENGLISH_ONLY:
        rows.append(f'  <url>\n    <loc>{abs_url(page, "en")}</loc>\n  </url>')
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset {ns}>\n' + '\n'.join(rows) + '\n</urlset>\n'


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for page in BILINGUAL:
        for lang in ('en', 'es'):
            build_page(page, lang)
    for page in ENGLISH_ONLY:
        build_page(page, 'en')
    for item in ASSETS:
        s, d = os.path.join(SRC, item), os.path.join(OUT, item)
        shutil.copytree(s, d, ignore=shutil.ignore_patterns('.DS_Store')) if os.path.isdir(s) else shutil.copy2(s, d)
    for extra in ('404.html', 'get.html', 'robots.txt', '.nojekyll'):
        shutil.copy2(os.path.join(SRC, extra), os.path.join(OUT, extra))
    open(os.path.join(OUT, 'CNAME'), 'w').write(DOMAIN + '\n')
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(sitemap())
    print(f'built {len(BILINGUAL) * 2 + len(ENGLISH_ONLY)} pages into docs/')


if __name__ == '__main__':
    main()
