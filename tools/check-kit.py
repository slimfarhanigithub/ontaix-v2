"""Cross-check of the Ontaix V2 kit.

Run from the repository: `python tools/check-kit.py`. It reads the documents of the kit and fails
when one of them stops agreeing with the others:

- a requirement, a story, a page, a decision, an assumption or a trial is named and does not exist;
- a requirement of version 1 is named by no story, or a story names a requirement marked Later;
- a story has no value ("so that"), no acceptance criterion, no Refs line or no Pages line;
- a page has no wave, no story, or no story in the wave where it is first built;
- a story names a page that arrives in a later wave;
- the story list of a wave in the delivery plan differs from the stories of that wave;
- the numbers given in README.md differ from what the documents hold;
- a document names a design or coding tool or its vendor (owner's rule of 3 December 2026);
- a word that the product no longer uses comes back, a percent sign follows a space, or a company
  is named (decisions D-150, D-152 and D-153).

It checks the documents only. The trace of requirements to tests is story US-147.
"""
import re, pathlib, sys, collections
KIT = pathlib.Path(__file__).resolve().parent.parent
files = sorted(list((KIT/'docs').glob('[0-9][0-9]-*.md')) + [KIT/'AGENTS.md', KIT/'README.md', KIT/'docs/prompts/00-launch.md', KIT/'docs/prompts/01-resume.md', KIT/'design/screens/README.md'])
txt = {f: f.read_text(encoding='utf-8') for f in files}
problems = []
req = txt[KIT/'docs/01-product-requirements.md']
ids = re.findall(r'^\| ((?:FR|NFR)-[A-Z0-9]+-\d\d) \|', req, flags=re.M)
dup = [i for i, c in collections.Counter(ids).items() if c > 1]
if dup: problems.append(('duplicate requirement ids', dup))
idset = set(ids)
def expand(text, prefix_re, known):
    out = set()
    for a, b in re.findall(rf'({prefix_re}) to ({prefix_re})', text):
        pa, na = a.rsplit('-', 1); pb, nb = b.rsplit('-', 1)
        if pa == pb:
            for n in range(int(na), int(nb) + 1):
                out.add(f'{pa}-{n:0{len(na)}d}')
    out |= set(re.findall(prefix_re, text))
    return out
RID = r'(?:FR|NFR)-[A-Z0-9]+-\d\d'
for f, t in txt.items():
    for r in sorted(expand(t, RID, idset)):
        if r not in idset: problems.append(('unknown requirement', f.name, r))
# groups
grp = collections.Counter(i.rsplit('-', 1)[0] for i in ids)
# stories
st = txt[KIT/'docs/02-user-stories.md']
stories = re.findall(r'^### (US-\d\d\d) (.*?) — (W\d)', st, flags=re.M)
sid = [s[0] for s in stories]
if len(sid) != len(set(sid)): problems.append(('duplicate story ids',))
wave_of = {s[0]: s[2] for s in stories}
blocks = re.split(r'^### ', st, flags=re.M)[1:]
for b in blocks:
    head = b.split('\n', 1)[0]
    m = re.match(r'(US-\d\d\d)', head)
    if not m: continue
    body = b.split('\n', 1)[1] if '\n' in b else ''
    body = body.split('\n## ')[0]
    if 'Refs:' not in body: problems.append(('story without refs', m.group(1)))
    if not re.search(r'^- ', body, flags=re.M): problems.append(('story without criteria', m.group(1)))
    if not re.search(r'^As ', body, flags=re.M): problems.append(('story without As-a line', m.group(1)))
plan = txt[KIT/'docs/06-delivery-plan.md']
listed = {}
for w, sect in re.findall(r'^### (W\d) — .*?\n(.*?)(?=^### W\d|^## 4\.)', plan, flags=re.M | re.S):
    m = re.search(r'- Stor(?:y|ies): (.*?)(?:\n\n|\n\*\*)', sect, flags=re.S)
    if not m: problems.append(('no story list for', w)); continue
    s = ' '.join(m.group(1).split())
    got = set()
    for a, b in re.findall(r'(US-\d\d\d) to (US-\d\d\d)', s):
        for x in sid:
            if a <= x <= b: got.add(x)
    got |= set(re.findall(r'US-\d\d\d', s))
    listed[w] = got
for w, got in listed.items():
    real = {k for k, v in wave_of.items() if v == w}
    if got != real: problems.append(('wave list differs', w, 'only in plan', sorted(got - real), 'only in stories', sorted(real - got)))
m = re.search(r'^- \*\*Removed\*\*: (.*?)(?=^- |^\n|\Z)', st, flags=re.M | re.S)
removed = set(re.findall(r'US-\d\d\d', m.group(1))) if m else set()
for f, t in txt.items():
    for u in set(re.findall(r'US-\d\d\d', t)):
        if u in wave_of: continue
        if u in removed and f.name in ('07-decisions-and-assumptions.md', '02-user-stories.md'): continue
        problems.append(('unknown story', f.name, u))
# decisions, assumptions, trials
dec = txt[KIT/'docs/07-decisions-and-assumptions.md']
for pre in ('D', 'A', 'T'):
    got = re.findall(rf'^\| ({pre}-\d\d\d) \|', dec, flags=re.M)
    exp = [f'{pre}-{n:03d}' for n in range(1, len(got) + 1)]
    if got != exp: problems.append((f'{pre} ids not sequential', [g for g in got if g not in exp][:5], len(got)))
    known = set(got)
    for f, t in txt.items():
        for r in set(re.findall(rf'\b{pre}-\d\d\d\b', t)):
            if r not in known: problems.append((f'unknown {pre} id', f.name, r))
# page ids
ux = txt[KIT/'docs/03-ux-specification.md']
PID = r'[CBUGOH]-\d\d'
page_rows = dict(re.findall(rf'^\| ({PID}) \| (.*) \|$', ux, flags=re.M))
pages = set(page_rows)
for f, t in txt.items():
    for r in set(re.findall(rf'(?<![A-Za-z0-9-]){PID}(?![0-9])', t)):
        if r not in pages: problems.append(('unknown page id', f.name, r))
# ---- traceability: requirement <-> story <-> page <-> wave
later = set(re.findall(r'^\| ((?:FR|NFR)-[A-Z0-9]+-\d\d) \| \*\*Later\*\*', req, flags=re.M))
v1req = idset - later
ref_by = collections.defaultdict(set); page_by = collections.defaultdict(set)
wnum = lambda w: int(w[1:])
page_wave = {}
for pid, rowtxt in page_rows.items():
    ws = [int(x) for x in re.findall(r'\bW(\d)\b', rowtxt)]
    if not ws: problems.append(('page without a wave', pid))
    else: page_wave[pid] = min(ws)
for b in blocks:
    m = re.match(r'(US-\d\d\d)', b)
    if not m: continue
    u = m.group(1)
    body = b.split('\n---\n')[0].split('\n## ')[0]
    ls = body.split('\n')
    if len(ls) < 2 or 'so that' not in ls[1]: problems.append(('story without a value (so that)', u))
    rm = re.search(r'^Refs: (.*)$', body, flags=re.M)
    pm = re.search(r'^Pages: (.*)$', body, flags=re.M)
    if not pm: problems.append(('story without a Pages line', u))
    if rm:
        for r in expand(rm.group(1), RID, idset):
            ref_by[r].add(u)
            if r in later: problems.append(('story names a Later requirement', u, r))
    if pm:
        for pg in set(re.findall(PID, pm.group(1))):
            page_by[pg].add(u)
            if pg in page_wave and wnum(wave_of[u]) < page_wave[pg]:
                problems.append(('story names a page of a later wave', u, wave_of[u], pg, f'W{page_wave[pg]}'))
for r in sorted(v1req):
    if not ref_by[r]: problems.append(('requirement of version 1 without a story', r))
for pg in sorted(pages):
    if not page_by[pg]: problems.append(('page without a story', pg))
    elif pg in page_wave and not any(wnum(wave_of[u]) == page_wave[pg] for u in page_by[pg]):
        problems.append(('page with no story in its first wave', pg, f'W{page_wave[pg]}', sorted(page_by[pg])))
# ---- the counts written in the README
readme = txt[KIT/'README.md']
ncrit = sum(len(re.findall(r'(?m)^- ', b.split('\n---\n')[0].split('\n## ')[0])) for b in blocks if re.match(r'US-\d\d\d', b))
want = {'requirements': len(ids), 'user stories': len(sid), 'acceptance criteria': ncrit, 'pages': len(pages),
        'decisions': len(re.findall(r'^\| D-\d\d\d \|', dec, flags=re.M)), 'assumptions': len(re.findall(r'^\| A-\d\d\d \|', dec, flags=re.M))}
flat = ' '.join(readme.split())
for name, n in want.items():
    m = re.search(rf'(\d+) {name}', flat)
    if not m: problems.append(('README does not give the number of', name, n))
    elif int(m.group(1)) != n: problems.append(('README count differs', name, 'README', int(m.group(1)), 'kit', n))
# tables, fences, long lines
for f, t in txt.items():
    if t.count('```') % 2: problems.append(('odd code fences', f.name))
    infence = False; cols = None
    for n, line in enumerate(t.split('\n'), 1):
        if line.startswith('```'): infence = not infence; cols = None; continue
        if infence: continue
        if line.startswith('|'):
            c = len(re.findall(r'(?<!\\)\|', line)) - 1
            if cols is None: cols = c
            elif c != cols: problems.append(('table columns', f.name, n, c, cols))
        else:
            cols = None
            if len(line) > 100 and not line.startswith(('#', '- [', '  http')) and 'http' not in line and not line.startswith('As ') and not line.startswith('- ') and not line.startswith('Refs:') and not line.startswith('Pages:'):
                problems.append(('long line', f.name, n, len(line)))
# docs referenced exist
for f, t in txt.items():
    for d in set(re.findall(r'`(docs/(?:\d\d-[\w-]+|prompts/[\w-]+)\.md)`', t)):
        if not (KIT/d).exists(): problems.append(('missing doc', f.name, d))
# ---- section references between documents must point at a section that exists
SECTION_DOCS = {'UX specification': 'docs/03-ux-specification.md', 'architecture': 'docs/04-architecture.md',
                'test plan': 'docs/05-test-and-quality-plan.md', 'delivery plan': 'docs/06-delivery-plan.md',
                'requirements': 'docs/01-product-requirements.md', 'vision': 'docs/00-vision.md',
                'the first day': 'docs/10-the-first-day.md'}
def _heads(path):
    return set(re.findall(r'^#{2,4} (\d+(?:\.\d+[a-z]?)?)[.\s]', (KIT / path).read_text(encoding='utf-8'), flags=re.M))
_H = {k: _heads(v) for k, v in SECTION_DOCS.items()}
_NUM = r'\d+(?:\.\d+[a-z]?)?'
for f, t in txt.items():
    for k in SECTION_DOCS:
        for pat in (rf'{k} sections? ((?:{_NUM})(?:(?:, | and | to | or ){_NUM})*)',
                    rf'sections? ((?:{_NUM})(?:(?:, | and | to | or ){_NUM})*) of the {k}'):
            for m in re.finditer(pat, t):
                for n in re.findall(_NUM, m.group(1)):
                    if n not in _H[k]:
                        problems.append(('unknown section', f.name, k, n))

# ---- nothing says which tools designed or built the product (AGENTS.md section 6). The words are
# assembled here so that this file does not hold them. A source address is a reference, not a claim.
_TOOLS = re.compile('|'.join(a + b for a, b in (('cl', 'aude'), ('anth', 'ropic'))), re.I)
for f, t in txt.items():
    for n, line in enumerate(t.splitlines(), 1):
        if _TOOLS.search(re.sub(r'https?://\S+', '', line)): problems.append(('names a design or coding tool', f.name, n))
# File names: the files the repository holds, as git lists them (tracked, or new and not ignored),
# so that ignored folders and the local exclude file are left out. Code, infrastructure, tests and
# the reference may name the language model or the platform the product runs on (AGENTS.md
# section 6); every other file name is checked.
_NAMED_IN_CODE = ('apps/', 'packages/', 'infra/', 'tests/', 'reference/', 'contracts/', 'deploy/')
def _repository_files():
    import subprocess
    try:
        out = subprocess.run(['git', '-C', str(KIT), 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
                             capture_output=True, check=True).stdout.decode('utf-8')
        return [p for p in out.split('\0') if p]
    except (OSError, subprocess.CalledProcessError):
        return [p.relative_to(KIT).as_posix() for p in KIT.rglob('*') if p.is_file()]
for rel in _repository_files():
    if rel.startswith(_NAMED_IN_CODE): continue
    if any(_TOOLS.search(part) for part in rel.split('/')): problems.append(('a file is named after a tool', rel))


# ---- the words of the product (D-150), the format (D-152), no company (D-153). The words are
# written in pieces so that this file passes its own check. The owner's own words, quoted in the
# register of his requests, and the "Not" column of UX specification section 10.4 are left alone.
_OLD = [('pl', r'ug(?:s|ged|ging)?\b'), ('attri', r'butes?\b'), ('row sc', r'opes?\b'), ('hypo', r'thes[ei]s\b'),
        ('cannot', r' tell\b'), ('stop', r' switch'), ('tea', r'ch(?:es|ing)?\b'), ('test com', r'pan(?:y|ies)\b'),
        ('north', r'wind'), ('fict', r'ional')]
_OLDRE = re.compile('|'.join(r'\b' + a + b for a, b in _OLD), re.I)
for f, t in txt.items():
    skip = False
    for n, line in enumerate(t.splitlines(), 1):
        if f.name == '03-ux-specification.md':
            if line.startswith('### 10.4'): skip = True
            elif line.startswith('## '): skip = False
        if skip or (f.name == '11-owner-requests.md' and line.startswith('| R-')): continue
        clean = re.sub(r'https?://\S+|`[^`]*`', '', line)
        clean = re.sub(r'(?:column|SQL) attributes?', '', clean)
        m = _OLDRE.search(clean)
        if m: problems.append(('a word the product no longer uses', f.name, n, m.group(0)))
        if re.search(r'\d %', clean): problems.append(('percent sign after a space', f.name, n))
v11 = set(re.findall(r'^\| ((?:FR|NFR)-[A-Z0-9]+-\d\d) \| \*\*Version 1\.1\*\*', req, flags=re.M))
should = set(re.findall(r'^\| ((?:FR|NFR)-[A-Z0-9]+-\d\d) \| \*\*Should\*\*', req, flags=re.M))
m = re.search(r'(\d+) for version 1, (\d+) more if their condition is met, (\d+) for version 1\.1, (\d+) for later', flat)
want4 = (len(idset) - len(later) - len(v11) - len(should), len(should), len(v11), len(later))
if not m or tuple(int(x) for x in m.groups()) != want4: problems.append(('README split of the requirements differs', want4))

print('requirements', len(ids), dict(sorted(grp.items())))
print('stories', len(sid), dict(sorted(collections.Counter(wave_of.values()).items())))
print('acceptance criteria', ncrit, 'version 1', want4[0], 'should', want4[1], 'version 1.1', want4[2], 'later', want4[3])
print('decisions', len(re.findall(r'^\| D-\d\d\d \|', dec, flags=re.M)), 'assumptions', len(re.findall(r'^\| A-\d\d\d \|', dec, flags=re.M)), 'trials', len(re.findall(r'^\| T-\d\d\d \|', dec, flags=re.M)), 'pages', len(pages))
print('PROBLEMS', len(problems))
for p in problems: print(' ', p)

sys.exit(1 if problems else 0)
