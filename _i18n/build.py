import re, json, html, os, shutil
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote
from prepare import ROOT, HERE, spans, key, read

SOURCE=HERE/'source'
def numbered(p):
    return {int(a):b for line in read(p).splitlines() if '|' in line for a,b in [line.split('|',1)]}
strings=json.loads(read(HERE/'strings.json'))
english=numbered(HERE/'en.txt')
for start,end,label in [(145,157,"Doctor's landing page"),(164,168,'Habit tracker'),(171,176,'Nonprofit website'),(179,184,'Nutritionist website'),(187,193,'Mechanized plastering website')]:
    for i in range(start,end+1,2 if start==145 else 1):
        english[i]=f'{label} — screen {int(strings[i].split()[-1])}'
assert len(english)==len(strings),set(range(len(strings)))-set(english)
translation={s:english[i] for i,s in enumerate(strings)}
jsstrings=json.loads(read(HERE/'js_strings.json'))
jsenglish=numbered(HERE/'js-en.txt')
assert len(jsenglish)==len(jsstrings)
jsmap={s:jsenglish[i] for i,s in enumerate(jsstrings)}

pages=[*ROOT.glob('*.html'),*(ROOT/'projects').glob('*.html'),*(ROOT/'tools').rglob('*.html')]
pages=[p for p in pages if not p.name.endswith('.en.html')]
for p in pages:
    dest=SOURCE/p.relative_to(ROOT)
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
page_set=set(p.resolve() for p in pages)
def english_path(p): return p.with_name(p.stem+'.en.html')
def site_info(p):
    tools=p.is_relative_to(ROOT/'tools')
    return (ROOT/'tools','https://tools.riool-hw.ru') if tools else (ROOT,'https://riool-hw.ru')
def public_url(p):
    base,host=site_info(p)
    rel=p.relative_to(base).as_posix()
    if rel=='index.html': rel=''
    elif rel.endswith('/index.html'): rel=rel[:-10]
    return host+'/'+rel
def resolve_href(value,p):
    value=html.unescape(value)
    u=urlsplit(value)
    if u.scheme and u.scheme not in ('http','https'): return value
    base,host=site_info(p)
    if u.netloc:
        roots={'riool-hw.ru':ROOT,'www.riool-hw.ru':ROOT,'tools.riool-hw.ru':ROOT/'tools'}
        if u.netloc not in roots: return value
        b=roots[u.netloc]
        target=b/unquote(u.path.lstrip('/'))
    elif not u.path: return value
    elif u.path.startswith('/'): target=base/unquote(u.path.lstrip('/'))
    else: target=p.parent/unquote(u.path)
    if u.path.endswith('/') or target.is_dir(): target=target/'index.html'
    target=target.resolve()
    if target not in page_set: return value
    if u.netloc: return urlunsplit((u.scheme,u.netloc,urlsplit(public_url(english_path(target))).path,u.query,u.fragment))
    target=english_path(target)
    if u.path.startswith('/'): path='/'+target.relative_to(base).as_posix()
    else: path=os.path.relpath(target,p.parent).replace('\\','/')
    return urlunsplit(('', '',path,u.query,u.fragment))
HREF=re.compile(r'''(?P<pre>\bhref\s*=\s*)(?P<q>["'])(?P<v>.*?)(?P=q)''',re.I|re.S)
def rewrite_links(src,p):
    def sub(m):
        val=resolve_href(m['v'],p)
        return m['pre']+m['q']+html.escape(val,quote=True)+m['q']
    return HREF.sub(sub,src)
def relative(path,p): return os.path.relpath(path,p.parent).replace('\\','/')
def decorate(src,p,en):
    base,_=site_info(p)
    langjs=relative(base/'js/language.js',p)
    langcss=relative(base/'css/language.css',p)
    ru=public_url(p); enurl=public_url(english_path(p))
    # Keep one canonical and explicitly advertise both language variants.
    src=re.sub(r'<link\b[^>]*\brel=["\'](?:canonical|alternate)["\'][^>]*>', '',src,flags=re.I)
    src=re.sub(r'(<html\b[^>]*\blang=)["\'][^"\']*["\']',lambda m:m[1]+'"'+('en' if en else 'ru')+'"',src,count=1,flags=re.I)
    links=f'\n  <link rel="canonical" href="{enurl if en else ru}">\n  <link rel="alternate" hreflang="ru" href="{ru}">\n  <link rel="alternate" hreflang="en" href="{enurl}">\n  <link rel="alternate" hreflang="x-default" href="{ru}">\n  <link rel="stylesheet" href="{langcss}">\n  <script src="{langjs}" data-ru-path="{relative(p,p)}" data-en-path="{relative(english_path(p),p)}"></script>\n'
    if p.name=='useful.html' and p.parent==ROOT:
        src=re.sub(r'<meta[^>]*http-equiv="refresh"[^>]*>', '',src,flags=re.I)
        src=re.sub(r'<script>window.location.replace\(.*?</script>', '',src,flags=re.S)
        dest='https://tools.riool-hw.ru/index.en.html' if en else 'https://tools.riool-hw.ru/'
        links+=f'<script>if (!window.rioolLanguageRedirecting) {{const target=new URL("{dest}");target.search=location.search;target.hash=location.hash;location.replace(target.href);}}</script>'
    src=src.replace('</head>',links+'</head>',1)
    ru_href=relative(p,p)+'?lang=ru'
    en_href=relative(english_path(p),p)+'?lang=en'
    switch=f'<div class="language-switch" role="group" aria-label="Language"><a lang="ru" hreflang="ru" data-language="ru" href="{ru_href}"'+(' aria-current="true"' if not en else '')+f'>RU</a><a lang="en" hreflang="en" data-language="en" href="{en_href}"'+(' aria-current="true"' if en else '')+'>EN</a></div>'
    src=re.sub(r'</nav>',lambda m:m.group()+switch,src,count=1,flags=re.I)
    # Version local CSS and JS so a previous browser cache cannot retain old language logic.
    def version_asset(m):
        url=m.group(2)
        if url.startswith(('http://','https://','//')): return m.group(0)
        return m.group(1)+url.split('?')[0]+'?v=20261220-bilingual'+m.group(3)
    src=re.sub(r'((?:src|href)=["\'])([^"\']+?\.(?:css|js)(?:\?[^"\']*)?)(["\'])',version_asset,src,flags=re.I)
    return src
for p in pages:
    src=read(SOURCE/p.relative_to(ROOT))
    changes=[]
    for a,b,s,kind in spans(src):
        tr=translation[s]
        raw=src[a:b]
        if kind=='json': out=json.dumps(tr,ensure_ascii=False)
        elif kind=='attr': out=html.escape(tr,quote=True)
        else:
            left=re.match(r'\s*',raw)[0]; right=re.search(r'\s*$',raw)[0]
            out=left+html.escape(tr,quote=False)+right
        changes.append((a,b,out))
    out=src
    for a,b,v in reversed(changes): out=out[:a]+v+out[b:]
    out=rewrite_links(out,p)
    out=re.sub(r'(<html\b[^>]*\blang=)["\'][^"\']*["\']',r'\1"en"',out,count=1,flags=re.I)
    out=out.replace('»','”').replace('«','“')
    out=out.replace('content="ru_RU"','content="en_US"')
    out=out.replace('site.webmanifest','site.en.webmanifest')
    def localize_schema(m):
        try:
            data=json.loads(m[2])
            if isinstance(data,dict):
                if data.get('@type') in ('Article','WebPage','WebSite'): data['inLanguage']='en-US'
                if 'mainEntityOfPage' in data: data['mainEntityOfPage']=public_url(english_path(p))
            return m[1]+json.dumps(data,ensure_ascii=False)+m[3]
        except (ValueError,TypeError): return m[0]
    out=re.sub(r'(<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>)(.*?)(</script>)',localize_schema,out,flags=re.S|re.I)
    if p.name=='useful.html' and p.parent==ROOT:
        out=out.replace("https://tools.riool-hw.ru/'", "https://tools.riool-hw.ru/index.en.html'")
        out=out.replace('url=https://tools.riool-hw.ru/"','url=https://tools.riool-hw.ru/index.en.html"')
    out=out.replace('/images/og-image.png','/images/og-image-en.png')
    out=re.sub(r'(projects/[^/]+/)poster\.(?:webp|png)',r'\1poster-en.png',out)
    out=re.sub(r'((?:src)=["\'])([^"\']*/)?(main|tools|media|cinema-device)\.js(?:\?[^"\']*)?(["\'])',lambda m:m[1]+(m[2] or '')+m[3]+'.en.js'+m[4],out,flags=re.I)
    # The Open Graph URL must identify the translated page.
    out=re.sub(r'(<meta\b[^>]*property=["\']og:url["\'][^>]*content=["\'])[^"\']*(["\'])',lambda m:m[1]+public_url(english_path(p))+m[2],out,flags=re.I)
    if p.parent.name=='projects' or p.name=='specmanager.html':
        out=out.replace('</main>','<p style="text-align:center;padding:1rem;color:inherit">Project screenshots show the original Russian-language interface.</p></main>',1)
    english_path(p).write_text(decorate(out,p,True),encoding='utf8')
    p.write_text(decorate(src,p,False),encoding='utf8')

literal=re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*" """,re.X)
for p in [ROOT/'js/main.js',*(ROOT/'tools/js').glob('*.js')]:
    if p.name.endswith('.en.js') or p.name=='language.js': continue
    source=read(p)
    lines=[]
    for line in source.splitlines(keepends=True):
        if line.strip().startswith(('//','/*','*')): lines.append(line); continue
        def sub(m):
            s=m.group()[1:-1]
            return json.dumps(jsmap[s],ensure_ascii=False) if s in jsmap else m.group()
        lines.append(literal.sub(sub,line))
    out=''.join(lines).replace('».','”.').replace('»','”')
    out=re.sub(r'(?<![\w.-])(index|media|cinema|specmanager)\.html',r'\1.en.html',out)
    out=out.replace('(result.data && result.data.error) || ', '').replace('(res.data && res.data.error) || ', '').replace('(data && data.error) || ', '')
    # API errors can contain Russian server messages; show a localized fallback.
    out=out.replace("throw new Error((data && data.error) || \"Catalog unavailable\")",'throw new Error("Catalog unavailable")')
    if p.name=='media.js':
        out=out.replace('state.roots = data.roots || [];',"state.roots = (data.roots || []).map(function(root){ if(root.key==='media') root.name='Part 2'; if(root.key==='media-d') root.name='Part 1'; return root; });")
    p.with_name(p.stem+'.en.js').write_text(out,encoding='utf8')

for base in [ROOT,ROOT/'tools']:
    (base/'css').mkdir(exist_ok=True)
    (base/'css/language.css').write_text(''' .language-switch{display:inline-flex;align-items:center;gap:2px;border:1px solid rgba(125,240,196,.35);border-radius:999px;padding:3px;flex-shrink:0;font:600 12px/1.2 system-ui,sans-serif}
.language-switch a{display:block;color:var(--text-muted,#a9c4bb);padding:6px 8px;border-radius:999px;text-decoration:none}
.language-switch a[aria-current]{background:rgba(52,211,153,.22);color:#eafff5}
.language-switch a:focus-visible{outline:2px solid #7df0c4;outline-offset:2px}
.site-header .nav{margin-left:auto}
@media(max-width:860px){.site-header .language-switch{margin-left:auto}.site-header .header__inner{gap:10px}}
''',encoding='utf8')
    (base/'js/language.js').write_text('''(function(){
  var u=new URL(location.href), explicit=u.searchParams.get('lang'), key='riool-language';
  function read(){try{var c=document.cookie.split('; ').find(function(v){return v.indexOf(key+'=')===0});return (c&&c.split('=')[1])||localStorage.getItem(key)}catch(e){return null}}
  function save(v){try{localStorage.setItem(key,v)}catch(e){};try{var domain=/(^|\\.)riool-hw\\.ru$/.test(location.hostname)?'; Domain=.riool-hw.ru; Secure':'';document.cookie=key+'='+v+'; Path=/; Max-Age=31536000; SameSite=Lax'+domain}catch(e){}}
  var current=document.documentElement.lang;
  var preferred=read();
  var requested=(explicit==='ru'||explicit==='en')?explicit:null;
  if(requested) save(requested);
  var chosen=requested||(current==='en'?'en':(preferred||(/^ru(?:-|$)/i.test(navigator.language||'')?'ru':'en')));
  if(chosen!=='en'&&chosen!=='ru') chosen=current;
  u.searchParams.delete('lang');
  if(chosen!==current){
    var target=document.currentScript.dataset[chosen+'Path'];
    if(target){var dest=new URL(target,location.href);dest.search=u.search;dest.hash=u.hash;window.rioolLanguageRedirecting=true;location.replace(dest.href);return;}
  } else if(requested) history.replaceState(null,'',u.href);
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('[data-language]');
    if(a){var dest=new URL(a.href);dest.search=location.search;dest.searchParams.set('lang',a.dataset.language);dest.hash=location.hash;a.href=dest.href;save(a.dataset.language);}
  },true);
})();\n''',encoding='utf8')

report=['# Riool — English copy for review','', 'Page-by-page copy generated from the Russian source. Repeated navigation and accessibility labels are included.','']
for p in pages:
    report+=['## '+p.relative_to(ROOT).as_posix(),'']
    seen=set()
    for _,_,s,_ in spans(read(SOURCE/p.relative_to(ROOT))):
        if s not in seen: report+=['- '+translation[s]];seen.add(s)
    report+=['']
report+=['## Interactive interface messages','']+['- '+jsmap[s] for s in jsstrings]
(ROOT/'EN_COPY_REVIEW.md').write_text('\n'.join(report),encoding='utf8')
for base,host in [(ROOT,'https://riool-hw.ru'),(ROOT/'tools','https://tools.riool-hw.ru')]:
    manifest=json.loads(read(base/'site.webmanifest'))
    manifest.update(lang='en-US',start_url='/index.en.html',
        name='Riool Tools — Web Tools' if base!=ROOT else 'Riool — riool-hw.ru',
        description='Riool web tools, including a personal cinema and other projects.' if base!=ROOT else 'Web developer building practical digital tools for businesses.')
    (base/'site.en.webmanifest').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    eligible=[p for p in pages if site_info(p)[0]==base and p.name!='useful.html' and 'noindex' not in read(SOURCE/p.relative_to(ROOT))]
    entries=[]
    for p in eligible:
        ru,en=public_url(p),public_url(english_path(p))
        for loc in (ru,en):
            entries.append(f'  <url><loc>{html.escape(loc)}</loc><xhtml:link rel="alternate" hreflang="ru" href="{html.escape(ru)}"/><xhtml:link rel="alternate" hreflang="en" href="{html.escape(en)}"/></url>')
    (base/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'+'\n'.join(entries)+'\n</urlset>\n',encoding='utf8')
    (base/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+host+'/sitemap.xml\n',encoding='utf8')
print('Built',len(pages),'English pages and',len(jsstrings),'interface translations')
