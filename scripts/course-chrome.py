#!/usr/bin/env python3
"""Puts the site's look around the interactive courses (public/courses/*/index.html and
public/pl/courses/*/index.html). Run it after (re)building a course; it is idempotent.

What it does (layout 1, chosen by Dominik on 2026-12-09):
- the site header: DK logo and "Dominik Kanthak · Process Automation", course search, language link;
- under it a sea-green course strip (accent 1 of the Fiord scheme): back arrow to the Courses
  page, course name, progress bar. No switch between courses: that choice is made on /courses/;
- Fiord colours for light and dark, the site's system font (IBM Plex Mono stays for code);
- the theme follows the site's own setting (localStorage 'starlight-theme').
"""
import glob, os, re, sys

repo = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
logo = open(os.path.join(repo, 'src/assets/logo-dk.svg'), encoding='utf-8').read().strip()
logo = logo.replace('<svg ', '<svg class="dk" aria-hidden="true" ', 1).replace('id="g"', 'id="dkg"').replace('url(#g)', 'url(#dkg)')

BOOK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H2zM22 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z"/></svg>'

CSS = '''
:root{--bg:light-dark(#ffffff,#16191f);--ink:light-dark(#17222d,#e6edf3);--mute:light-dark(#5b6875,#9aa7b4);
--line:light-dark(#dde7f0,#2a3340);--panel:light-dark(#fafcfe,#131b24);--hover:light-dark(#eef5fb,#1c2733);
--acc:light-dark(#2a9d89,#6fcbb9);--accink:light-dark(#1c7464,#a6e3d7);--accsoft:light-dark(#e2f5f1,#15302c);
--code:light-dark(#f3f8fc,#141d27);--c8:light-dark(#e4f1fc,#16324a);--c8ink:light-dark(#1e6aa8,#a9d4f6);
--fp:light-dark(#5ba8e6,#6db4ec);--fptext:light-dark(#1e6aa8,#a9d4f6);--fplow:light-dark(#e4f1fc,#16324a);
--fblow:light-dark(#ededfc,#22243f);--fnav:light-dark(#f5fafe,#141e29);--stripline:light-dark(#bfe6dd,#24504a);
--hh:64px;--sh:46px}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.fig text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:var(--accink)}
.top{background:var(--fnav);color:var(--ink);border-top:3px solid var(--fp);border-bottom:1px solid var(--line);min-height:var(--hh);gap:20px}
.top .sp{flex:1}
.site{display:flex;align-items:center;gap:12px;text-decoration:none;font-size:18px;white-space:nowrap;color:var(--mute)}
.site b{font-weight:600;color:var(--fptext)}
.site .dk{width:34px;height:34px;flex:none}
.top .search{margin-left:0}
.search input{background:var(--bg);color:var(--ink);border:1px solid var(--line)}
.search input::placeholder{color:var(--mute)}
.lang{font-size:15px;color:var(--mute);text-decoration:none;white-space:nowrap}
.lang:hover{color:var(--fptext)}
.menu{color:var(--ink);border-color:var(--line)}
.strip{position:sticky;top:var(--hh);z-index:29;display:flex;align-items:center;gap:20px;min-height:var(--sh);padding:6px max(16px,2vw);background:var(--accsoft);border-bottom:1px solid var(--stripline);color:var(--accink);font-size:14.5px;flex-wrap:wrap}
.strip .back{color:var(--accink);text-decoration:none;white-space:nowrap}
.strip .back:hover{text-decoration:underline}
.strip .brand{display:flex;align-items:center;gap:8px;font-size:16px;font-weight:700;color:var(--accink);text-decoration:none;white-space:nowrap}
.strip .prog{max-width:380px}
.strip .bar{background:light-dark(#c4e9e0,#21423d)}
.strip .bar i{background:linear-gradient(90deg,var(--fp),var(--acc))}
.strip .prog span{color:var(--accink)}
.cta{background:var(--acc);color:light-dark(#fff,#0d1f1b)}
.ls a.on{box-shadow:inset 3px 0 0 var(--acc)}
.track{border-top-color:var(--fp)}
@media(min-width:901px){
.side{background:linear-gradient(180deg,var(--fplow) 0%,var(--panel) 45%,var(--fblow) 100%);top:calc(var(--hh) + var(--sh));height:calc(100vh - var(--hh) - var(--sh))}
}
@media(max-width:900px){.site span{display:none}.strip .back span{display:none}.strip{position:static}}
'''

THEME = "<script id=\"site-theme\">try{const t=localStorage.getItem('starlight-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}</script>"

for path in sorted(glob.glob(os.path.join(repo, 'public/courses/*/index.html')) + glob.glob(os.path.join(repo, 'public/pl/courses/*/index.html'))):
    s = open(path, encoding='utf-8').read()
    pl = '<html lang="pl">' in s
    slug = os.path.basename(os.path.dirname(path))
    home, courses = ('/pl/', '/pl/courses/') if pl else ('/', '/courses/')
    other = f'/courses/{slug}/' if pl else f'/pl/courses/{slug}/'
    m = re.search(r'<!--chrome-->.*?<!--/chrome-->|<header class="top">.*?</header>', s, re.S)
    block = m.group(0)
    menu = re.search(r'<button id="menu".*?</button>', block, re.S).group(0)
    title = re.sub(r'<[^>]+>', '', re.search(r'<a href="#home" class="brand">(.*?)</a>', block, re.S).group(1)).strip()
    prog = re.search(r'<div class="prog".*?</span></div>', block, re.S).group(0)
    search = re.search(r'<div class="search">.*?</div></div>', block, re.S).group(0)
    site = f'<a href="{home}" class="site">{logo}<span><b>Dominik Kanthak</b> · {"Automatyzacja procesów" if pl else "Process Automation"}</span></a>'
    lang = f'<a class="lang" href="{other}" hreflang="{"en" if pl else "pl"}">{"English" if pl else "Polski"}</a>'
    back = f'<a class="back" href="{courses}">← <span>{"Wszystkie kursy" if pl else "All courses"}</span></a>'
    new = (f'<!--chrome-->\n<header class="top">\n  {menu}\n  {site}\n  <div class="sp"></div>\n  {search}\n  {lang}\n</header>\n'
           f'<div class="strip">\n  {back}\n  <a href="#home" class="brand">{BOOK}{title}</a>\n  {prog}\n</div>\n<!--/chrome-->')
    s = s[:m.start()] + new + s[m.end():]
    s = re.sub(r'\n?<style id="site-chrome">.*?</style>', '', s, flags=re.S)
    s = re.sub(r'\n?<script id="site-theme">.*?</script>', '', s, flags=re.S)
    s = s.replace('</head>', f'{THEME}\n<style id="site-chrome">{CSS}</style>\n</head>', 1)
    open(path, 'w', encoding='utf-8').write(s)
    print('ok', os.path.relpath(path, repo), '·', title)
