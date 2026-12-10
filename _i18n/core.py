"""Outils de traduction du site CM Gestión (FR -> EN / ES).
extract : liste les segments de texte français des pages et de croquis.js
build   : génère /en/ et /es/ à partir des pages françaises et des dictionnaires.
"""
import re, json, os, html, copy, posixpath
from urllib.parse import urlsplit, parse_qs, quote, unquote
from bs4 import BeautifulSoup, NavigableString, Tag, Comment

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ['en', 'es']
INLINE = {'span','strong','b','em','i','a','small','br','sup','sub','abbr','code','time','u','mark','svg','img'}
SKIP = {'script','style','noscript','template'}
ATTRS = ['alt','aria-label','title','placeholder']
LETTER = re.compile(r'[A-Za-zÀ-ÿ]{2,}')

def pages():
    out = []
    for d, ds, fs in os.walk(ROOT):
        rel = os.path.relpath(d, ROOT)
        parts = rel.split(os.sep)
        if parts[0] in ('.git', '_i18n', 'en', 'es'): ds[:] = []; continue
        for f in fs:
            if f.endswith('.html'):
                out.append(os.path.normpath(os.path.join(rel, f)).replace(os.sep, '/').lstrip('./') if rel != '.' else f)
    return sorted(out)

def is_inline(node):
    if isinstance(node, NavigableString): return True
    if not isinstance(node, Tag): return True
    if node.name == 'svg': return True
    if node.name not in INLINE: return False
    return all(is_inline(c) for c in node.children)

def norm(s):
    return re.sub(r'\s+', ' ', s).strip()

def run_html(nodes):
    """HTML d'une suite de nœuds en ligne. svg/img -> ⟦S#⟧, balise ouvrante <a ...> -> ⟦A#⟧."""
    toks = []
    parts = []
    for n in nodes:
        if isinstance(n, Comment): continue
        if isinstance(n, NavigableString):
            parts.append(html.escape(str(n), quote=False)); continue
        parts.append(str(n))
    h = ''.join(parts)
    def sub_svg(m):
        toks.append(m.group(0)); return '⟦S%d⟧' % (len(toks) - 1)
    h = re.sub(r'<svg[\s\S]*?</svg>|<img[^>]*>', sub_svg, h)
    def sub_a(m):
        toks.append(m.group(0)); return '⟦A%d⟧' % (len(toks) - 1)
    h = re.sub(r'<a\s[^>]*>', sub_a, h)
    return norm(h), toks

def runs(el):
    """Suites maximales de nœuds en ligne contenant du texte, dans l'ordre du document."""
    group = []
    for c in list(el.children):
        if isinstance(c, Comment): continue
        if isinstance(c, Tag) and c.name in SKIP: 
            if group: yield group; group = []
            continue
        if is_inline(c): group.append(c)
        else:
            if group: yield group; group = []
            yield from runs(c)
    if group: yield group

def text_of(nodes):
    t = ''
    for n in nodes:
        if isinstance(n, NavigableString) and not isinstance(n, Comment): t += str(n)
        elif isinstance(n, Tag) and n.name != 'svg': t += n.get_text()
    return t

def wa_text(href):
    u = urlsplit(href)
    q = parse_qs(u.query)
    return q.get('text', [None])[0]

HEAD_META = [('name','description'),('property','og:title'),('property','og:description'),('property','og:image'),('property','og:image:alt'),('property','og:site_name')]

def segments_of(soup):
    segs = []
    if soup.title and LETTER.search(soup.title.get_text()): segs.append(norm(soup.title.get_text()))
    for k, v in HEAD_META:
        m = soup.find('meta', attrs={k: v})
        if m and m.get('content') and LETTER.search(m['content']): segs.append(norm(m['content']))
    body = soup.body
    for r in runs(body):
        if LETTER.search(text_of(r)):
            h, _ = run_html(r)
            if h: segs.append(h)
    for t in body.find_all(True):
        if t.find_parent('svg') and t.name not in ('svg',): pass
        for a in ATTRS:
            v = t.get(a)
            if v and LETTER.search(v): segs.append(norm(v))
        if t.name == 'a' and t.get('href', '').startswith('https://wa.me/'):
            w = wa_text(t['href'])
            if w: segs.append(norm(w))
    return segs

# ---------- croquis.js ----------
def croquis_segments(js):
    segs = []
    for m in re.finditer(r'aria-label=\\"(.*?)\\"', js): segs.append(norm(m.group(1)))
    for m in re.finditer(r'>([^<>\\]*[A-Za-zÀ-ÿ]{2,}[^<>\\]*)<', js): segs.append(norm(m.group(1)))
    for m in re.finditer(r"title:'([^']+)'", js): segs.append(norm(m.group(1)))
    m = re.search(r"var CM_PRI=\{(.*?)\}", js)
    if m:
        for v in re.findall(r":'([^']+)'", m.group(1)): segs.append(v)
    return [s for s in segs if LETTER.search(s)]
