"""Génère les versions anglaise (/en/) et espagnole (/es/) du site à partir des pages françaises.
Usage : python3 _i18n/build.py   (depuis la racine du dépôt)
Les pages françaises restent la source : on corrige le français, puis on relance ce script.
Les traductions sont dans _i18n/tr_en.py et _i18n/tr_es.py (clé = numéro de ligne de keys.json).
"""
import sys, os, re, json, shutil, posixpath
from urllib.parse import urlsplit, urlunsplit, quote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
import tr_en, tr_es

SITE = 'https://cmgestion.do'
KEYS = json.load(open(os.path.join(ROOT, '_i18n', 'keys.json'), encoding='utf-8'))
LOCALE = {'fr': 'fr_FR', 'en': 'en_US', 'es': 'es_DO'}
NAMES = {'fr': 'Français', 'en': 'English', 'es': 'Español'}
SWITCH_LABEL = {'fr': 'Langue', 'en': 'Language', 'es': 'Idioma'}
SKIP_PAGES = {'404.html'}

def dictionary(mod):
    d = {}
    for i, t in mod.T.items():
        d[KEYS[i]] = t
    d.update(mod.EXTRA)
    return d

DICT = {'en': dictionary(tr_en), 'es': dictionary(tr_es)}
MISSING = {'en': set(), 'es': set()}

def page_url(p):
    if p == 'index.html': return '/'
    if p.endswith('/index.html'): return '/' + p[:-len('index.html')]
    return '/' + p

def lang_url(p, lang):
    u = page_url(p)
    return u if lang == 'fr' else '/' + lang + u

PAGES = [p for p in pages() if p not in SKIP_PAGES]
PAGE_SET = set(PAGES)

def is_page_target(path):
    """path : chemin relatif à la racine, sans fragment. Vrai si c'est une page traduite."""
    if path in ('', '.'): return True
    if path.endswith('/'): return (path + 'index.html') in PAGE_SET
    return path in PAGE_SET or (path + '/index.html') in PAGE_SET

def rewrite_url(u, src_page, lang):
    if not u or u.startswith(('#', 'mailto:', 'tel:', 'data:', 'javascript:')): return u
    sp = urlsplit(u)
    if sp.scheme or sp.netloc: return u
    if sp.path.startswith('/'):
        target = sp.path.lstrip('/')
        if is_page_target(target):
            return urlunsplit(('', '', '/' + lang + sp.path, sp.query, sp.fragment))
        return u
    src_dir = posixpath.dirname(src_page)
    target = posixpath.normpath(posixpath.join(src_dir, sp.path)) if sp.path else src_page
    if target == '.': target = ''
    trailing = sp.path.endswith('/') or sp.path in ('', '.', '..') or sp.path.endswith('/..')
    out_dir = posixpath.join(lang, src_dir) if src_dir else lang
    if sp.path == '':
        return u
    if is_page_target(target + ('/' if trailing and target else '')) or target == '':
        new_target = posixpath.join(lang, target) if target else lang
    else:
        new_target = target
    rel = posixpath.relpath(new_target, out_dir)
    if trailing and not rel.endswith('/'): rel = rel + '/' if rel != '.' else './'
    if rel == './' and sp.path in ('', './'): rel = './'
    return urlunsplit(('', '', rel, sp.query, sp.fragment))

def translate_runs(soup, lang):
    d = DICT[lang]
    for r in list(runs(soup.body)):
        if not LETTER.search(text_of(r)): continue
        h, toks = run_html(r)
        if not h: continue
        t = d.get(h)
        if t is None:
            MISSING[lang].add(h); continue
        def back(m):
            return toks[int(m.group(1))]
        t2 = re.sub(r'⟦[AS](\d+)⟧', back, t)
        raw = ''.join(str(n) for n in r)
        lead = ' ' if raw[:1].isspace() else ''
        trail = ' ' if raw[-1:].isspace() else ''
        frag = BeautifulSoup(lead + t2 + trail, 'html.parser')
        first = r[0]
        for n in list(frag.contents):
            first.insert_before(n)
        for n in r:
            n.extract()

def translate_attrs(soup, lang):
    d = DICT[lang]
    if soup.title:
        t = d.get(norm(soup.title.get_text()))
        if t: soup.title.string = t
        elif LETTER.search(soup.title.get_text()): MISSING[lang].add(norm(soup.title.get_text()))
    for k, v in HEAD_META:
        m = soup.find('meta', attrs={k: v})
        if m and m.get('content') and LETTER.search(m['content']):
            t = d.get(norm(m['content']))
            if t: m['content'] = t
            else: MISSING[lang].add(norm(m['content']))
    for tag in soup.body.find_all(True):
        for a in ATTRS:
            v = tag.get(a)
            if v and LETTER.search(v):
                t = d.get(norm(v))
                if t: tag[a] = t
                else: MISSING[lang].add(norm(v))
        if tag.name == 'a' and tag.get('href', '').startswith('https://wa.me/'):
            sp = urlsplit(tag['href'])
            w = wa_text(tag['href'])
            if w:
                t = d.get(norm(w))
                if t: tag['href'] = urlunsplit((sp.scheme, sp.netloc, sp.path, 'text=' + quote(t, safe=''), sp.fragment))
                else: MISSING[lang].add(norm(w))

def set_lang(soup, p, lang):
    soup.html['lang'] = lang
    wrap = soup.find('div', class_='audit-site')
    if wrap: wrap['lang'] = lang
    url = SITE + lang_url(p, lang)
    c = soup.find('link', rel='canonical')
    if c: c['href'] = url
    m = soup.find('meta', property='og:url')
    if m: m['content'] = url
    m = soup.find('meta', property='og:locale')
    if m: m['content'] = LOCALE[lang]
    for old in soup.find_all('meta', property='og:locale:alternate'): old.decompose()
    for old in soup.head.find_all('link', hreflang=True): old.decompose()
    anchor = c or soup.head.find('meta', attrs={'name': 'robots'})
    new = []
    for l in ['fr', 'en', 'es']:
        new.append(soup.new_tag('link', rel='alternate', hreflang=l, href=SITE + lang_url(p, l)))
    new.append(soup.new_tag('link', rel='alternate', hreflang='x-default', href=SITE + lang_url(p, 'fr')))
    for n in reversed(new): anchor.insert_after(n)
    m = soup.find('meta', property='og:locale')
    for l in reversed([x for x in ['fr', 'en', 'es'] if x != lang]):
        m.insert_after(soup.new_tag('meta', property='og:locale:alternate', content=LOCALE[l]))

def lang_switch(soup, p, lang):
    for old in soup.find_all(class_='lang-switch'): old.decompose()
    box = soup.new_tag('nav', attrs={'class': 'lang-switch', 'aria-label': SWITCH_LABEL[lang]})
    for l in ['fr', 'en', 'es']:
        a = soup.new_tag('a', href=lang_url(p, l), hreflang=l, lang=l, title=NAMES[l])
        a.string = l.upper()
        if l == lang: a['aria-current'] = 'true'
        box.append(a)
    hr = soup.find('div', class_='header-right')
    if hr: hr.insert(0, box)

def rewrite_links(soup, p, lang):
    for tag in soup.find_all(True):
        for a in ('href', 'src', 'poster'):
            v = tag.get(a)
            if v is None: continue
            if tag.name == 'link' and tag.get('hreflang'): continue
            if tag.parent and 'lang-switch' in (tag.parent.get('class') or []): continue
            tag[a] = rewrite_url(v, p, lang)
        if tag.get('srcset'):
            parts = []
            for item in tag['srcset'].split(','):
                bits = item.strip().split()
                bits[0] = rewrite_url(bits[0], p, lang)
                parts.append(' '.join(bits))
            tag['srcset'] = ', '.join(parts)
        if tag.name == 'script' and tag.get('src', '').endswith('croquis.js'):
            tag['src'] = tag['src'][:-len('croquis.js')] + 'croquis.%s.js' % lang
        if tag.name == 'script' and not tag.get('src') and tag.string:
            s = tag.string
            src_dir = posixpath.dirname(p)
            def fix(m):
                q, f = m.group(1), m.group(2)
                target = posixpath.normpath(posixpath.join(src_dir, f))
                return q + posixpath.relpath(target, posixpath.join(lang, src_dir)) + q
            tag.string = re.sub(r"(['\"])([\w./-]+\.(?:mp4|webm|jpg|png|webp|pdf))\1", fix, s)

def switch_html(p, lang):
    links = ''.join('<a href="%s" hreflang="%s" lang="%s" title="%s"%s>%s</a>' % (
        lang_url(p, l), l, l, NAMES[l], ' aria-current="true"' if l == lang else '', l.upper()) for l in ['fr', 'en', 'es'])
    return '<nav class="lang-switch" aria-label="%s">%s</nav>' % (SWITCH_LABEL[lang], links)

def fr_patch(src, p):
    """Ajoute hreflang et sélecteur de langue à la page française sans la reformater."""
    src = re.sub(r'\n<link rel="alternate" hreflang="[^"]*" href="[^"]*">', '', src)
    src = re.sub(r'\n<meta property="og:locale:alternate" content="[^"]*">', '', src)
    src = re.sub(r'<nav class="lang-switch".*?</nav>', '', src)
    alts = ''.join('\n<link rel="alternate" hreflang="%s" href="%s">' % (l, SITE + lang_url(p, l)) for l in ['fr', 'en', 'es'])
    alts += '\n<link rel="alternate" hreflang="x-default" href="%s">' % (SITE + lang_url(p, 'fr'))
    src = re.sub(r'(<link rel="canonical" href="[^"]*">)', lambda m: m.group(1) + alts, src, count=1)
    src = re.sub(r'(<meta property="og:locale" content="fr_FR">)', lambda m: m.group(1) + '\n<meta property="og:locale:alternate" content="en_US">\n<meta property="og:locale:alternate" content="es_DO">', src, count=1)
    src = src.replace('<div class="header-right">', '<div class="header-right">' + switch_html(p, 'fr'), 1)
    return src

def write(soup, path):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    out = str(soup)
    if not out.lstrip().lower().startswith('<!doctype'): out = '<!DOCTYPE html>\n' + out
    open(path, 'w', encoding='utf-8').write(out)

# ---------- croquis.js ----------
def build_croquis(lang):
    js = open(os.path.join(ROOT, 'assets', 'croquis.js'), encoding='utf-8').read()
    d = DICT[lang]
    seen = set()
    for s in sorted(set(croquis_segments(js)), key=len, reverse=True):
        t = d.get(s)
        if t is None:
            if not re.search(r'[`${}()=;]', s): MISSING[lang].add('croquis: ' + s)
            continue
        if "'" in t: t = t.replace("'", '’')
        for pat in ['aria-label=\\"%s\\"', '>%s<', "title:'%s'", ":'%s'"]:
            js = js.replace(pat % s, pat % t)
    open(os.path.join(ROOT, 'assets', 'croquis.%s.js' % lang), 'w', encoding='utf-8').write(js)

def main():
    for lang in ['en', 'es']:
        shutil.rmtree(os.path.join(ROOT, lang), ignore_errors=True)
    for p in PAGES:
        src = open(os.path.join(ROOT, p), encoding='utf-8').read()
        # Français : seulement hreflang + sélecteur de langue
        src = fr_patch(src, p)
        open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(src)
        for lang in ['en', 'es']:
            soup = BeautifulSoup(src, 'html.parser')
            for old in soup.find_all(class_='lang-switch'): old.decompose()
            translate_attrs(soup, lang)
            translate_runs(soup, lang)
            set_lang(soup, p, lang)
            rewrite_links(soup, p, lang)
            lang_switch(soup, p, lang)
            write(soup, os.path.join(ROOT, lang, p))
    for lang in ['en', 'es']: build_croquis(lang)
    # sitemap
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for lang in ['fr', 'en', 'es']:
        for p in PAGES:
            alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (l, SITE + lang_url(p, l)) for l in ['fr', 'en', 'es'])
            lines.append('  <url><loc>%s</loc>%s</url>' % (SITE + lang_url(p, lang), alts))
    lines.append('</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    for lang in ['en', 'es']:
        if MISSING[lang]:
            print('--- non traduit (%s) : %d' % (lang, len(MISSING[lang])))
            for m in sorted(MISSING[lang]): print('   ', m[:160])
    print('OK', len(PAGES), 'pages x 2 langues')

if __name__ == '__main__':
    main()
