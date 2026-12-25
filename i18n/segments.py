"""Finds the texts of a page. A text is what stands between two block tags; the inline tags in it become {0}...{/0}, {1} and so on."""
import html, re
INLINE = {'a', 'b', 'i', 'em', 'strong', 'span', 'code', 'br', 'kbd', 'small', 'sup'}
TOKEN = re.compile(r'(?s)<!--.*?-->|<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>')

def clean(s): return re.sub(r'[ \t\r\n\u00a0]+', ' ', html.unescape(s)).strip()
def name(t): m = re.match(r'</?([a-zA-Z0-9]+)', t); return m.group(1).lower() if m else ''

def pieces(page):
    """The page as a list of (is_text, [tokens]). Joining all tokens gives the page back."""
    toks = []; pos = 0
    for m in TOKEN.finditer(page):
        if m.start() > pos: toks.append(page[pos:m.start()])
        toks.append(m.group()); pos = m.end()
    if pos < len(page): toks.append(page[pos:])
    out, run = [], []
    def flush():
        stack, bad = [], set()   # an inline tag whose partner is outside this run (a link round a picture) is a border too
        for i, t in enumerate(run):
            if not t.startswith('<') or name(t) == 'br': continue
            if t.startswith('</'):
                if stack and name(run[stack[-1]]) == name(t): stack.pop()
                else: bad.add(i)
            else: stack.append(i)
        bad |= set(stack); part = []
        for i, t in enumerate(run):
            if i in bad:
                if part: split(part); part = []
                out.append((False, [t]))
            else: part.append(t)
        if part: split(part)
        run.clear()
    def split(p):   # tags and spaces round the text stay outside it
        a, b = 0, len(p)
        def partner(i, step):
            d = 0
            while True:
                if p[i].startswith('<') and name(p[i]) != 'br': d += -1 if p[i].startswith('</') else 1
                if d == 0: return i
                i += step
        while a < b:
            if not p[a].strip() or name(p[a]) == 'br' and p[a].startswith('<'): a += 1; continue
            if not p[b - 1].strip() or name(p[b - 1]) == 'br' and p[b - 1].startswith('<'): b -= 1; continue
            if p[a].startswith('<'):
                e = partner(a, 1)
                if not has_text(p[a:e + 1]): a = e + 1; continue
                if e == b - 1: a += 1; b -= 1; continue
            if p[b - 1].startswith('</'):
                e = partner(b - 1, -1)
                if not has_text(p[e:b]): b = e; continue
            break
        if a: out.append((False, p[:a]))
        if a < b:
            i, part, alone = a, [], True   # links side by side with nothing between them are texts of their own
            while i < b:
                if not p[i].startswith('<') or name(p[i]) == 'br': alone = alone and not has_text([p[i]]); part.append([p[i]]); i += 1
                else: e = partner(i, 1); part.append(p[i:e + 1]); i = e + 1
            if alone and len(part) > 1:
                for q in part: split(q)
            else: out.append((has_text(p[a:b]), p[a:b]))
        if b < len(p) and b >= a: out.append((False, p[b:]))
    for t in toks:
        if t.startswith('<') and name(t) not in INLINE: flush(); out.append((False, [t]))
        else: run.append(t)
    flush(); assert ''.join(''.join(p) for _, p in out) == page; return out

def has_text(p): return bool(re.search(r'[A-Za-z]{2}', html.unescape(''.join(t for t in p if not t.startswith('<')))))

def key(p):
    """The text with numbered tags, and what each number stands for."""
    tags, stack, n, s = {}, [], 0, ''
    for t in p:
        if not t.startswith('<'): s += html.unescape(t); continue
        if t.startswith('</'): k = '{/%d}' % stack.pop()
        else:
            k = '{%d}' % n
            if name(t) != 'br': stack.append(n)
            n += 1
        tags[k] = t; s += k
    return re.sub(r'[ \t\r\n\u00a0]+', ' ', s).strip(), tags

# what changes with every release is not part of the text: {v} version, {m} size, {f} file, {n} number
VARS = [('v', r'(?<=version )\d+(?:\.\d+)+'), ('m', r'\d+(?= MB)'), ('f', r'mount-and-craft-[\d.]+-phone\.zip'), ('n', r'\d+(?= held$)')]
def variables(s):
    found = {}
    for k, r in VARS:
        m = re.search(r, s)
        if m: found['{%s}' % k] = m.group(); s = s[:m.start()] + '{%s}' % k + s[m.end():]
    return s, found
ATTR = re.compile(r'(?<=\s)(alt|aria-label|title|placeholder|data-title|data-label)="([^"]+)"')
META = re.compile(r'(?s)(<meta (?:name="description"|property="og:(?:title|description)")[^>]*?content=")([^"]+)(")')
def texts(page):
    for t, p in pieces(page):
        if t: yield variables(key(p)[0])[0]
        for raw in p:
            if raw.startswith('<') and not raw.startswith(('<script', '<style')):
                for x in [m.group(2) for m in ATTR.finditer(raw)] + [m.group(2) for m in META.finditer(raw)]:
                    if re.search('[A-Za-z]{2}', x): yield variables(clean(x))[0]
