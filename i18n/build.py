"""Makes the pages of every language from the English ones: python i18n/build.py
English texts live in index.html, wiki.html, 404.html and guide/index.html; translations in i18n/<language>.json (English text -> translation).
Run it after every change to those pages. It stops when a translation is missing or has lost a link."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segments import ATTR, META, clean, key, pieces, variables
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = 'https://mountandcraft.com'
LANGS = {'en': 'English', 'de': 'Deutsch', 'es': 'Español', 'fr': 'Français', 'it': 'Italiano', 'pt-br': 'Português (Brasil)',
         'pt': 'Português (Portugal)', 'ru': 'Русский', 'tr': 'Türkçe', 'ar': 'العربية'}
CODE = {'pt-br': 'pt-BR', 'pt': 'pt-PT'}
PAGES = {'index.html': '/', 'wiki.html': '/wiki', '404.html': None, 'guide/index.html': '/guide'}
MARK = re.compile(r'(?s)<!--i18n-->.*?<!--/i18n-->')
FONTS = {'ru': ('Ruslan+Display&family=PT+Mono', '--f-display:"Ruslan Display",Georgia,serif;--f-pixel:"PT Mono","Courier New",monospace'),
         'ar': ('Aref+Ruqaa:wght@400;700&family=Amiri:wght@400;700', '--f-display:"Aref Ruqaa",serif;--f-pixel:"Amiri",serif;--f-body:"Amiri",serif')}
# Arabic letters join, so they get no letter spacing; and what is fixed to the left or right in the page changes sides
RTL = ('*{letter-spacing:0!important}h1,h2,h3{line-height:1.35!important}.wordmark,.nav-mark,code{direction:ltr;unicode-bidi:isolate}.wordmark{text-align:right}'
       '.mobile{border-left:0;border-right:6px solid var(--brass)}.ribbon li::before{margin-right:0;margin-left:.7rem}'
       '.kingdom .held,.ledger dd{text-align:end}.manual ol{padding-left:0;padding-right:1.2rem}'
       '.ch ul{padding-left:0;padding-right:22px}.toc li a{border-left:0;border-right:2px solid var(--line);padding:5px 12px 5px 0}.tip{border-left:0;border-right:4px solid var(--banner)}'
       '.ch h2{padding-top:.3em}.steps li{padding-left:0;padding-right:44px}.steps li::before{left:auto;right:0}.logo,kbd{direction:ltr;unicode-bidi:isolate}'
       '.eyebrow,.top nav a,.toc h2,.tabbar button,.tip b,.steps li::before,.req,.kingdom .held,.nav a.nav-link,.label,.btn,.status,.ribbon li,.ledger dt,.copyright,.legal-links a,.install-steps li::before{font-size:1.05rem!important}')
MENU_CSS = ('.langs{position:relative;font:700 1rem/1.3 Alegreya,Georgia,serif}.langs summary{cursor:pointer;list-style:none;padding:.35rem .9rem;border:2px solid #34404a;color:#eadfc4}'
            '.langs summary::-webkit-details-marker{display:none}.langs ul{display:block!important;position:absolute;inset-inline-start:0;top:calc(100% + 4px);z-index:20;margin:0;padding:.3rem 0!important;list-style:none;background:#1c2227;border:2px solid #34404a;min-width:12.5rem}'
            '.langs li{margin:0!important}.langs li a{display:block;padding:.45rem .9rem!important;border:0!important;color:#eadfc4!important;text-decoration:none;font:inherit!important}.langs li a:hover,.langs li a[aria-current]{background:#262e35!important;color:#d8a93f!important}'
            '.langbar .langs ul{inset-inline:auto 0}.langbar{display:flex;justify-content:flex-end;padding:.6rem 1rem 0}')
# A first visit to the English home page opens the visitor's own language; a choice in the menu is remembered
PICK = ("<script>(function(){try{var s=localStorage,l=s.getItem('lang'),h=%s,n=l?[l]:navigator.languages||[navigator.language];"
        "for(var i=0;i<n.length;i++){var c=n[i].toLowerCase(),b=h.indexOf(c)>=0?c:c.split('-')[0];if(b==='en')return;if(h.indexOf(b)>=0){location.replace('/'+b+'/'+location.search+location.hash);return}}}catch(e){}})()</script>"
        % json.dumps([l for l in LANGS if l != 'en']))
KEEP = "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('.langs a');if(a)try{localStorage.setItem('lang',a.getAttribute('data-l'))}catch(x){}})</script>"

def url(lang, path): return path if lang == 'en' else '/' + lang + path

def extras(page, lang, path):
    """The language menu and what search engines need, put in between marks so that a second run replaces them."""
    page = MARK.sub('', page); box = lambda s: '<!--i18n-->' + s + '<!--/i18n-->'
    head = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (CODE.get(l, l), SITE + url(l, path)) for l in LANGS) + \
        '<link rel="alternate" hreflang="x-default" href="%s">' % (SITE + path) if path else ''
    if lang in FONTS: head += '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s&display=swap">' % FONTS[lang][0]
    head += '<style>' + MENU_CSS + '</style>'
    if lang == 'en' and path == '/': head = PICK + head
    page = page.replace('</head>', box(head) + '</head>', 1)
    late = '' if lang == 'en' else '.nav ul{flex-wrap:wrap;gap:.3rem 1.2rem}.nav-mark{white-space:nowrap}.wordmark,.nav-mark,.logo{font-family:"Jacquard 24",Georgia,serif}'   # after the page's own styles
    if lang == 'ru': late += 'h2{font-size:clamp(1.6rem,3.4vw,2.5rem)}'
    if lang in FONTS: late += ':root{' + FONTS[lang][1] + '}'
    if lang == 'ar': late += RTL
    menu = '<details class="langs"><summary><span aria-hidden="true">&#127760; </span>%s</summary><ul>%s</ul></details>' % (LANGS[lang], ''.join(
        '<li><a href="%s" lang="%s" data-l="%s"%s>%s</a></li>' % (url(l, path or '/'), CODE.get(l, l), l, ' aria-current="true"' if l == lang else '', n) for l, n in LANGS.items()))
    if '<div class="topbar">' in page: page = page.replace('<div class="topbar">', '<div class="topbar">' + box(menu), 1)
    else: page = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + box('<div class="langbar">' + menu + '</div>'), page, count=1)
    return page.replace('</body>', box(('<style>' + late + '</style>' if late else '') + KEEP) + '</body>', 1)

def translate(page, lang, words, missing):
    def say(k, tags=None):
        k, var = variables(k); t = words.get(k)
        if t is None: missing.append(k); return html.escape(k, quote=False)
        marks = lambda s: sorted(re.findall(r'\{/?\w+\}', s))
        if marks(t) != marks(k): missing.append('marks differ: ' + t); return ''
        t = html.escape(t, quote=False)
        if lang == 'ar': t = re.sub('Mount &amp; Craft( Launcher)?', lambda m: '\u2066' + m.group().replace(' ', '\u00a0') + '\u2069', t)   # keeps the name whole and left to right
        for n, v in {**var, **(tags or {})}.items(): t = t.replace(n, v)
        return t
    attr = lambda t: t if t.startswith(('<script', '<style', '<!--')) else META.sub(lambda m: m.group(1) + say(clean(m.group(2))).replace('"', '&quot;') + m.group(3),
        ATTR.sub(lambda m: '%s="%s"' % (m.group(1), say(clean(m.group(2))).replace('"', '&quot;') if re.search('[A-Za-z]{2}', m.group(2)) else m.group(2)), t))
    out = ''
    for text, p in pieces(page):
        if text:
            raw = ''.join(p); k, tags = key(p)
            out += re.match(r'\s*', raw).group() + say(k, {n: attr(t) for n, t in tags.items()}) + re.search(r'\s*$', raw).group()
        else: out += ''.join(attr(t) for t in p)
    out = out.replace('content:"Step "', 'content:"%s "' % words['Step'])
    for k in ("'Chapter '", "'aria-label', 'Kingdom'"): w = k.strip("'").split("'")[-1].strip(); out = out.replace(k, k.replace(w, words[w]))   # said by the guide's script
    return re.sub('<title>.*?</title>', lambda m: re.sub('[\u2066\u2069]', '', m.group()), out)

def main():
    pages = {f: MARK.sub('', open(os.path.join(ROOT, f), encoding='utf8').read()) for f in PAGES}; bad = 0
    made = {}
    for lang in LANGS:
        words = {} if lang == 'en' else json.load(open(os.path.join(ROOT, 'i18n', lang + '.json'), encoding='utf8')); missing = []
        for f, path in PAGES.items():
            page = pages[f]
            if lang != 'en':
                page = translate(page, lang, words, missing)
                page = page.replace('<html lang="en">', '<html lang="%s"%s>' % (CODE.get(lang, lang), ' dir="rtl"' if lang == 'ar' else ''), 1)
                page = re.sub(r'((?:src|href)=")(?=(?:img/|legal\.css))', r'\1/' + (os.path.dirname(f) + '/').lstrip('/'), page)
                page = re.sub(r'href="/(wiki|guide)?/?(#[\w-]+)?"', lambda m: 'href="/%s/%s%s"' % (lang, m.group(1) or '', m.group(2) or ''), page)
                if path: page = re.sub(r'(rel="canonical" href="|property="og:url" content=")[^"]*', lambda m: m.group(1) + SITE + url(lang, path), page)
            made[(lang, f)] = extras(page, lang, path)
        for k in dict.fromkeys(missing): print(lang, 'missing:', k); bad += 1
    if bad: sys.exit('%d texts to fix, nothing written' % bad)
    for (lang, f), page in made.items():
        p = os.path.join(ROOT, '' if lang == 'en' else lang, f); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf8', newline='\n').write(page)
    p = os.path.join(ROOT, 'sitemap.xml'); s = open(p, encoding='utf8').read()
    s = re.sub(r'  <url><loc>%s/(?:%s)/.*\n' % (re.escape(SITE), '|'.join(LANGS)), '', s)
    new = ''.join('  <url><loc>%s</loc><priority>0.8</priority></url>\n' % (SITE + url(l, q)) for l in LANGS if l != 'en' for q in PAGES.values() if q)
    open(p, 'w', encoding='utf8', newline='\n').write(s.replace('</urlset>', new + '</urlset>'))
    print(len(made), 'pages in', len(LANGS), 'languages')

if __name__ == '__main__': main()
