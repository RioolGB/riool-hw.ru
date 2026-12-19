"""Extract and render source-language strings without changing Russian copy."""
import re, json, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
CYR=re.compile(r'[А-Яа-яЁё]')
FILES=sorted(p for p in [*ROOT.glob('*.html'),*(ROOT/'projects').glob('*.html'),*(ROOT/'tools').rglob('*.html')] if not p.name.endswith('.en.html'))
TOKEN=re.compile(r'<!--.*?-->|<script\b[^>]*>.*?</script\s*>|<style\b[^>]*>.*?</style\s*>|<[^>]+>|[^<]+',re.S|re.I)
ATTR=re.compile(r'''\b(?:alt|title|placeholder|aria-label|aria-roledescription|content|data-title)\s*=\s*(["'])(.*?)\1''',re.S|re.I)
JSONSTR=re.compile(r'"(?:\\.|[^"\\])*"')
def key(s): return re.sub(r'\s+',' ',html.unescape(s)).strip()
def spans(src):
    for m in TOKEN.finditer(src):
        t=m.group()
        if t.startswith('<!--') or re.match(r'<style\b',t,re.I): continue
        if re.match(r'<script\b',t,re.I):
            if re.search(r'application/ld\+json',t,re.I):
                for a in JSONSTR.finditer(t):
                    s=json.loads(a.group())
                    if CYR.search(s): yield m.start()+a.start(),m.start()+a.end(),key(s),'json'
            continue
        if t.startswith('<'):
            for a in ATTR.finditer(t):
                if CYR.search(a.group(2)): yield m.start()+a.start(2),m.start()+a.end(2),key(a.group(2)),'attr'
        elif CYR.search(t): yield m.start(),m.end(),key(t),'text'
def read(p): return p.read_text(encoding='utf-8-sig')
if __name__=='__main__':
    catalog=HERE/'strings.json'
    existing=json.loads(read(catalog)) if catalog.exists() else []
    strings={s:[] for s in existing}
    for p in FILES:
        source=HERE/'source'/p.relative_to(ROOT)
        for _,_,s,_ in spans(read(source if source.exists() else p)):
            if s: strings.setdefault(s,[]).append(str(p.relative_to(ROOT)).replace('\\','/'))
    (HERE/'strings.json').write_text(json.dumps(list(strings),ensure_ascii=False,indent=2),encoding='utf8')
    (HERE/'inventory.txt').write_text('\n'.join(f'{i:03d} {s}' for i,s in enumerate(strings)),encoding='utf8')
    print(len(strings),'unique strings in',len(FILES),'pages')
