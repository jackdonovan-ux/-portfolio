#!/usr/bin/env python3
"""Password-protect a static page for GitHub Pages (which has no host-level passwords).

The plaintext page is encrypted (AES-256-GCM, key from PBKDF2-SHA256, 600k rounds) and
wrapped in a small gate page. Without the password, the published HTML holds only ciphertext,
so the copy can't be read from the page source or from the public repo.

Keep the plaintext source OUT of git (it lives in _private/, which is gitignored): the repo is public.

Usage:  PAGE_PASSWORD='…' python3 tools/encrypt-page.py _private/zepho.src.html zepho.html "Zepho" [hero.json]

hero.json (optional) puts a public hero above the password form, like the Wadi Safar page:
  {"img": "assets/…", "pos": "50% 100%", "logo": "assets/…", "title": "…", "meta": "Client · Sector · Year", "credit": "Photo: …"}
Everything in it is public: use only images and words you're happy for anyone to see.
Needs:  pip install cryptography
"""
import base64, html, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 600_000
src, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
hero = json.load(open(sys.argv[4], encoding='utf-8')) if len(sys.argv) > 4 else None
pw = os.environ.get('PAGE_PASSWORD')
if not pw:
    sys.exit('Set PAGE_PASSWORD')
plain = open(src, 'rb').read()
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
ct = AESGCM(key).encrypt(iv, plain, None)
b64 = lambda b: base64.b64encode(b).decode()
payload = json.dumps({'s': b64(salt), 'i': b64(iv), 'c': b64(ct), 'n': ITER})
slug = os.path.splitext(os.path.basename(out))[0]
N = html.escape(name)

GATE = '''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>__N__ — Jack Donovan</title>
<link rel="icon" type="image/png" href="assets/jdux-logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@300..600&amp;display=swap" rel="stylesheet">
<style>
:root{--bg:#eceae4;--stone:#e2dfd7;--fg:#191815;--muted:#66645c;--body:#3d3b36;--line3:rgba(0,0,0,.24);--accent:#0e5a5f;--accent-ink:#0e5a5f}
@media (prefers-color-scheme:dark){:root{--bg:#0c0c0d;--stone:#151514;--fg:#f2efe9;--muted:#9a988f;--body:#c9c6be;--line3:rgba(255,255,255,.28);--accent:#13686d;--accent-ink:#7cc3bd}.logo{filter:none !important}}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:var(--bg);color:var(--fg);font-family:'Geist',system-ui,sans-serif}
header{padding:14px clamp(20px,3vw,40px);border-bottom:1px solid var(--line3)}
main{flex:1;display:flex;align-items:center;background:var(--stone)}
.w{max-width:620px;padding:72px clamp(24px,5vw,80px);display:flex;flex-direction:column;gap:18px}
.lbl{font-size:11px;font-weight:500;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
h1{margin:0;font-weight:400;font-size:clamp(1.7rem,2.4vw,2.3rem);line-height:1.12;letter-spacing:-.015em}
p{margin:0;font-size:17px;line-height:1.6;color:var(--body)}
form{display:flex;flex-wrap:wrap;gap:10px;margin-top:6px}
input{flex:1 1 240px;min-height:46px;padding:0 16px;border-radius:999px;border:1px solid var(--line3);background:var(--bg);color:var(--fg);font:400 15px 'Geist',sans-serif}
button{min-height:46px;padding:0 22px;border:0;border-radius:999px;background:var(--accent);color:#fff;font:500 15px 'Geist',sans-serif;cursor:pointer}
input:focus-visible,button:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
a{color:var(--accent-ink);font-size:15px;font-weight:500;text-decoration:none}
.err{color:#a3332b;font-size:14px;min-height:1.4em}
.hero{position:relative;height:min(66.7vw,calc(100svh - 64px));min-height:440px;max-height:760px;overflow:hidden;background:#141413}
.hero > img.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hero .shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.15) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,.25) 55%,rgba(0,0,0,.78) 100%)}
.hero .cr{position:absolute;right:clamp(24px,5vw,80px);top:14px;font-size:11px;letter-spacing:.04em;color:rgba(255,255,255,.9);text-shadow:0 1px 6px rgba(0,0,0,.6)}
.hero .in{position:absolute;left:0;right:0;bottom:0;max-width:1440px;margin:0 auto;padding:0 clamp(24px,5vw,80px) clamp(36px,6vh,64px);box-sizing:border-box;color:#fff;display:flex;flex-direction:column;gap:18px}
.hero .in img{height:24px;width:auto;align-self:flex-start;opacity:.95}
.hero h1{max-width:760px;font-size:clamp(2.2rem,3.6vw,3.4rem);line-height:1.06;letter-spacing:-.02em}
.hero .m{font-size:11px;font-weight:500;letter-spacing:.1em;text-transform:uppercase;opacity:.9}
.has-hero main{align-items:flex-start}
.has-hero .w h2{margin:0;font-weight:400;font-size:clamp(1.4rem,2vw,1.75rem);line-height:1.15;letter-spacing:-.015em}
</style>
</head>
<body__BODYCLS__>
<header><a href="index.html" aria-label="Home"><img class="logo" src="assets/jdux-logo.png" alt="JDUX" style="height:28px;width:auto;display:block;filter:invert(1)"></a></header>
__HERO__<main><div class="w">
<span class="lbl">__N__ · Private for now</span>
<__HT__>This case study is private until the results are in.</__HT__>
<p>If I've sent you a password, pop it in below.</p>
<form id="f"><label for="pw" class="lbl" style="position:absolute;left:-9999px">Password</label><input id="pw" type="password" autocomplete="current-password" placeholder="Password" required><button type="submit">View case study</button></form>
<div class="err" id="e" role="alert"></div>
<a href="mailto:jack@jackdonovan.co?subject=__N__%20case%20study%20access">Request access →</a>
<a href="index.html#selected-work" style="color:var(--muted)">← All work</a>
</div></main>
<script>
(function(){
  var P = __PAYLOAD__, K = 'pp-__SLUG__';
  function u8(b){ return Uint8Array.from(atob(b), function(c){ return c.charCodeAt(0); }); }
  async function open(key){
    var buf = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u8(P.i) }, key, u8(P.c));
    var page = new TextDecoder().decode(buf);
    document.open(); document.write(page); document.close();
  }
  async function derive(pw){
    var base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
    return crypto.subtle.deriveKey({ name: 'PBKDF2', salt: u8(P.s), iterations: P.n, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['decrypt']);
  }
  // Same tab, same visit: skip the gate again (cleared when the tab closes, like the Wadi Safar gate).
  try { var raw = sessionStorage.getItem(K); if (raw) crypto.subtle.importKey('raw', u8(raw), 'AES-GCM', true, ['decrypt']).then(open).catch(function(){ sessionStorage.removeItem(K); }); } catch (x) {}
  document.getElementById('f').addEventListener('submit', async function(ev){
    ev.preventDefault();
    var e = document.getElementById('e'), b = this.querySelector('button');
    e.textContent = ''; b.disabled = true; b.textContent = 'Checking…';
    try {
      var key = await derive(document.getElementById('pw').value);
      var exp = new Uint8Array(await crypto.subtle.exportKey('raw', key));
      try { sessionStorage.setItem(K, btoa(String.fromCharCode.apply(null, exp))); } catch (x) {}
      await open(key);
    } catch (x) {
      try { sessionStorage.removeItem(K); } catch (z) {}
      e.textContent = "That password didn't work."; b.disabled = false; b.textContent = 'View case study';
    }
  });
})();
</script>
</body>
</html>
'''
E = lambda v: html.escape(str(v), quote=True)
if hero:
    H = '<section class="hero" aria-labelledby="h-t"><img class="bg" src="%s" alt="" style="object-position:%s"><span class="shade" aria-hidden="true"></span>' % (E(hero['img']), E(hero.get('pos', '50% 50%')))
    if hero.get('credit'): H += '<span class="cr">%s</span>' % E(hero['credit'])
    H += '<div class="in">' + ('<img src="%s" alt="">' % E(hero['logo']) if hero.get('logo') else '') + '<h1 id="h-t">%s</h1><span class="m">%s</span></div></section>\n' % (E(hero['title']), E(hero.get('meta', '')))
    GATE = GATE.replace('__BODYCLS__', ' class="has-hero"').replace('__HERO__', H).replace('__HT__', 'h2')
else:
    GATE = GATE.replace('__BODYCLS__', '').replace('__HERO__', '').replace('__HT__', 'h1')
page = GATE.replace('__PAYLOAD__', payload).replace('__SLUG__', slug).replace('__N__', N)
open(out, 'w', encoding='utf-8').write(page)
print('wrote', out, len(page), 'bytes')
