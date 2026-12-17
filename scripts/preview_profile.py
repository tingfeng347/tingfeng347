"""Local README preview. Install Markdown with python -m pip install Markdown."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import json

import markdown
from generate_arcade import SCENES, SLOT

ROOT = Path(__file__).resolve().parents[1]

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>tingfeng347 · README preview</title>
<style>
*{box-sizing:border-box}
html{color-scheme:light;--bg:white;--fg:#1f2328;--line:#d1d9e0;--soft:#f6f8fa;--link:#0969da}
html.dark{color-scheme:dark;--bg:#0d1117;--fg:#f0f6fc;--line:#3d444d;--soft:#151b23;--link:#4493f8}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
nav,article{max-width:918px;margin:auto;padding:16px 32px}
nav{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px}
nav span{margin-right:auto}
select,button{background:var(--soft);color:inherit;border:1px solid var(--line);border-radius:6px;padding:6px 12px;cursor:pointer}
button[aria-pressed=true]{border-color:var(--link);color:var(--link)}
article{border:1px solid var(--line);border-radius:6px;padding-block:28px}
article>:first-child{margin-top:0}
img{max-width:100%;height:auto}
h2{font-size:1.5em;font-weight:600;padding-bottom:.3em;border-bottom:1px solid var(--line)}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
pre{overflow:auto;background:var(--soft);padding:16px;font:13px/1.45 Consolas,monospace}
iframe{display:block;width:390px;max-width:100%;height:844px;border:1px solid var(--line);margin:auto}
[hidden]{display:none}
@media(max-width:640px){article,nav{padding:16px}nav span{display:none}article{border:none}}
</style>
<nav><span>tingfeng347 / README.md</span>
<select id="art" aria-label="Starting artwork"></select>
<button id="theme"></button><button id="phone" aria-pressed="false">Mobile</button></nav>
<article>CONTENT</article>
<script>
const theme=document.querySelector('#theme'), phone=document.querySelector('#phone');
const params=new URLSearchParams(location.search);
const frame=params.has('frame');
const scenes=ARTWORK;
const previous=sessionStorage.getItem('art');
let art=scenes.includes(params.get('art')) ? params.get('art') : scenes[(scenes.indexOf(previous)+1)%scenes.length];
const picker=document.querySelector('#art');
for(const name of scenes) picker.add(new Option(name[0].toUpperCase()+name.slice(1),name));
function choose(name){
  art=picker.value=name;
  if(!frame) sessionStorage.setItem('art',art);
  for(const el of document.querySelectorAll('picture [srcset*="arcade-"],picture img[src*="arcade-"]')){
    const key=el.tagName==='SOURCE'?'srcset':'src';
    el[key]=el[key].split('?')[0]+'?art='+art;
  }
}
choose(art);
picker.onchange=()=>{choose(picker.value);update()};
if(frame) document.querySelector('nav').hidden=true;
const mobile=document.createElement('iframe');
mobile.title='Mobile profile';
mobile.hidden=true;
if(!frame) document.body.append(mobile);
let dark=params.has('dark') ? params.get('dark')==='1' : matchMedia('(prefers-color-scheme:dark)').matches;
function update(){
  document.documentElement.classList.toggle('dark',dark);
  theme.textContent=dark?'Light':'Dark';
  for (const source of document.querySelectorAll('picture source')){
    const rule=source.dataset.rule??=source.media;
    source.media=rule.replace('(prefers-color-scheme: dark)',dark?'(min-width:0px)':'(max-width:0px)')
                     .replace('(prefers-color-scheme: light)',dark?'(max-width:0px)':'(min-width:0px)');
  }
  if(!mobile.hidden) mobile.src='?frame&dark='+Number(dark)+'&art='+art;
}
theme.onclick=()=>{dark=!dark;update()};
phone.onclick=()=>{
  mobile.hidden=!mobile.hidden;
  document.querySelector('article').hidden=!mobile.hidden;
  phone.setAttribute('aria-pressed',String(!mobile.hidden));
  phone.textContent=mobile.hidden?'Mobile':'Desktop';
  update();
};
update();
</script></html>"""


class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            source = (ROOT / "README.md").read_text(encoding="utf-8")
            body = markdown.markdown(source, extensions=["fenced_code"])
            data = PAGE.replace("ARTWORK", json.dumps(list(SCENES))).replace("CONTENT", body).encode()
            mime = "text/html; charset=utf-8"
        elif path.startswith("/assets/") and path.endswith(".svg"):
            asset = ROOT / "assets" / Path(path).name
            if not asset.is_file():
                return self.send_error(404)
            data = asset.read_bytes()
            # Pin only the initial phase so refreshes cycle predictably in this tab.
            art = parse_qs(urlsplit(self.path).query).get("art", [""])[0]
            if art in SCENES and asset.name.startswith("arcade-"):
                phase = f"{-list(SCENES).index(art)*SLOT:g}s"
                rule = "svg{--opening:" + phase + "!important}</style>"
                data = data.replace(b"</style>", rule.encode(), 1)
            mime = "image/svg+xml"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8347), Preview).serve_forever()
