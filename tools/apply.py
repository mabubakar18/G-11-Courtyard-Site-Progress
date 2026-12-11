import sys
P='/tmp/claude-0/-home-claude/eb435305-cb69-58cd-bc88-67a49e32569e/scratchpad/patch/'
PUB='/home/claude/g-11-courtyard-site-progress/index.html'
PRIV='/tmp/claude-0/-home-claude/eb435305-cb69-58cd-bc88-67a49e32569e/scratchpad/site3/site_private.html'

def port_ui(s):
    def rep(old,new):
        nonlocal s
        n=s.count(old); assert n==1,(n,old[:90]); s=s.replace(old,new)
    rep('animation:splashOut 1.6s cubic-bezier(.4,0,.2,1) 8s forwards;','animation:splashOut 1.6s cubic-bezier(.4,0,.2,1) 3.4s forwards;')
    rep('@media (prefers-reduced-motion:reduce){#splash{animation-duration:.01s;animation-delay:8s}','@media (prefers-reduced-motion:reduce){#splash{animation-duration:.01s;animation-delay:3.4s}')
    a=s.index('/* ---- floating buttons: stacked, same size ---- */'); b=s.index('/* ---- sheets (menus, questions) ---- */')
    s=s[:a]+'''/* ---- floating critical delays button ---- */
.dl-float{position:fixed;right:max(16px,env(safe-area-inset-right,0px));bottom:calc(max(12px,env(safe-area-inset-bottom,0px)) + 84px);z-index:49;width:52px;height:52px;border-radius:50%;border:0;background:var(--green);color:#fff;display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer;box-shadow:0 14px 26px -14px rgba(14,74,54,.8)}
.dl-float svg{width:24px;height:24px;stroke:currentColor;fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.dl-float b{position:absolute;top:-4px;right:-4px;background:var(--gold);color:#13241D;border-radius:999px;min-width:22px;padding:1px 6px;text-align:center;font-size:12px;line-height:18px}
.dl-float:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
'''+s[b:]
    s=s.replace('.sheet button:focus-visible,.fab:focus-visible{','.sheet button:focus-visible{',1)
    rep('.fab-stack .float-btn,.fab{font-size:15.5px}\n','')
    rep('.fab-stack .float-btn{height:52px;border-radius:999px;box-shadow:0 14px 26px -14px rgba(14,74,54,.8)}\n','')
    s=s.replace('body.public #ask[aria-disabled="true"]{display:none!important}\n','')
    a=s.index('.qa{border-top:1px solid var(--line);padding:12px 6px}')
    end='.qa .d{font-size:13px;color:var(--muted);margin-top:4px}\n'
    b=s.index(end)+len(end); s=s[:a]+s[b:]
    a=s.index('<div class="fab-stack" id="fab-stack">'); b=s.index('<div class="scrim" id="scrim"></div>')
    s=s[:a]+'''<button type="button" class="dl-float" id="dl-fab" aria-haspopup="dialog" aria-controls="dl-sheet" aria-label="Critical delays"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4.5"/><circle cx="12" cy="17" r=".6" fill="currentColor" stroke="none"/></svg><b id="dl-count">0</b></button>

'''+s[b:]
    a=s.index('<div class="sheet" id="sheet-qa"'); b=s.index('<button class="refresh-fab"')
    s=s[:a]+s[b:]
    rep("const SHEET = { progress:'sheet-progress', rooms:'sheet-rooms', more:'sheet-more', qa:'sheet-qa' };","const SHEET = { progress:'sheet-progress', rooms:'sheet-rooms', more:'sheet-more' };")
    a=s.index("/* Questions and answers: add each answered question here, newest first. */")
    end="const FORM_URL = '';\n"; b=s.index(end)+len(end); s=s[:a]+s[b:]
    a=s.index('/* ---------- Questions ---------- */'); end='renderQA();\n'; b=s.index(end)+len(end); s=s[:a]+s[b:]
    a=s.index("document.getElementById('fab').addEventListener('click', () => openMenu('qa'));")
    b=s.index('/* Screen size: 100% is the normal view'); s=s[:a]+s[b:]
    return s

def add_viewer(s):
    css=open(P+'lb_css.txt',encoding='utf-8').read(); html=open(P+'lb_html.txt',encoding='utf-8').read(); js=open(P+'lb_js.txt',encoding='utf-8').read()
    def ins_before(s,marker,text):
        assert s.count(marker)==1,(s.count(marker),marker[:60])
        return s.replace(marker,text+marker,1)
    s=ins_before(s,'/* ---- sheets (menus, questions) ---- */',css)
    s=ins_before(s,'<div class="dl-sheet" id="dl-sheet"',html)
    s=ins_before(s,'/* ---------- Navigation ---------- */',js)
    return s

which=sys.argv[1]
if which=='pub':
    s=open(PUB,encoding='utf-8').read(); assert 'dl-float' in s
    s=add_viewer(s); open(PUB,'w',encoding='utf-8').write(s); print('public ok')
elif which=='priv':
    s=open(PRIV,encoding='utf-8').read()
    s=port_ui(s); s=add_viewer(s); open(PRIV,'w',encoding='utf-8').write(s); print('private ok')
