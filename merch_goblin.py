import os, json, base64, hmac, html, urllib.request, urllib.parse, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
TOKEN = os.getenv("PRINTFUL_API_TOKEN", "")
PASSWORD = os.getenv("MERCH_GOBLIN_PASSWORD", "")
def esc(x): return html.escape(str(x if x is not None else ""), quote=True)
def pf(path, store=""):
    headers = {"Authorization": "Bearer "+TOKEN, "Accept":"application/json"}
    if store: headers["X-PF-Store-Id"] = store
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.printful.com"+path, headers=headers), timeout=15) as response:
            data=json.load(response)
            return data, ""
    except urllib.error.HTTPError as e: return {}, "Printful returned HTTP "+str(e.code)+". Check token permissions and store selection."
    except Exception: return {}, "Printful could not be reached. Try again."
def page(body):
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Merch Goblin // EMTizzle AI</title><style>
    *{box-sizing:border-box}body{margin:0;background:#100c19;color:#eee9f8;font:16px system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:22px}header{border-bottom:1px solid #4d315e;padding:24px 0}small,.tag{color:#b6ff73;letter-spacing:.12em}h1{font-size:clamp(36px,8vw,70px);line-height:1;margin:14px 0;color:#ff64d5;text-shadow:0 0 24px #ac247b}h2{color:#c7ff94}p{line-height:1.5;color:#c8bfd8}a{color:#b6ff73}button,input,select,.button{font:inherit;padding:12px;border:1px solid #7e4c8c;border-radius:10px;background:#21162d;color:#fff;max-width:100%}button,.button{background:#beff81;color:#181321;font-weight:bold;text-decoration:none;display:inline-block}form{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:14px}.card,.notice{background:#1b1327;border:1px solid #503760;border-radius:15px;padding:14px;overflow-wrap:anywhere}.card img{width:100%;aspect-ratio:1;object-fit:contain;background:#302439;border-radius:9px}.card h3{font-size:16px}footer{padding:26px 0;color:#aa9ab8}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #503760} .nav{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}
    </style><main><header><small>EMTIZZLE AI // GOBLIN HQ</small><h1>MERCH GOBLIN</h1><p>👹 Your mobile merchandise command center.</p><span class="tag">READ ONLY · HUMAN CONTROLLED</span></header>"""+body+"""<footer>NO ORDERS. NO CHARGES. NO CATALOG CHANGES.</footer></main></html>"""
class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, auth=False):
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; img-src https:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        if auth: self.send_header("WWW-Authenticate",'Basic realm="Merch Goblin", charset="UTF-8"')
        self.end_headers()
        self.wfile.write(page(body).encode())
    def do_GET(self):
        if self.path=="/health": return self.reply(200,"<p>Service online.</p>")
        if not PASSWORD: return self.reply(503,"<div class=notice>Studio locked. Set MERCH_GOBLIN_PASSWORD in Render.</div>")
        expected="Basic "+base64.b64encode(("goblin:"+PASSWORD).encode()).decode()
        if not hmac.compare_digest(self.headers.get("Authorization","").encode(),expected.encode()): return self.reply(401,"<p>Private studio. Sign in as goblin.</p>",True)
        if not TOKEN: return self.reply(503,"<div class=notice>Set PRINTFUL_API_TOKEN in Render to connect your catalog.</div>")
        parsed=urllib.parse.urlsplit(self.path)
        if parsed.path!="/": return self.reply(404,"<p>Not found.</p>")
        q=urllib.parse.parse_qs(parsed.query)
        store=q.get("store",[""])[0]
        if store and not store.isdigit(): return self.reply(400,"<p>Invalid store ID.</p>")
        prod=q.get("product",[""])[0]
        try: offset=max(0,min(100000,int(q.get("offset",["0"])[0])))
        except ValueError: offset=0
        def url(**kw): return "/?"+urllib.parse.urlencode(kw)
        if prod:
            if not prod.isdigit(): return self.reply(400,"<p>Invalid product ID.</p>")
            data,error=pf("/sync/products/"+prod,store)
            if error: return self.reply(502,"<p>"+esc(error)+"</p><a href='/'>Back</a>")
            result=data.get("result",{})
            product=result.get("sync_product",{})
            body="<div class=nav><a href='"+esc(url(store=store))+"'>← Catalog</a></div><h2>"+esc(product.get("name"))+"</h2><table><tr><th>Variant</th><th>Retail price</th></tr>"
            for v in result.get("sync_variants",[]): body+="<tr><td>"+esc(v.get("name"))+"</td><td>"+esc(v.get("currency"))+" "+esc(v.get("retail_price") or "Not set")+"</td></tr>"
            return self.reply(200,body+"</table>")
        stores_data,stores_error=pf("/stores")
        stores=stores_data.get("result",[])
        if not isinstance(stores,list): stores=[]
        if not store and stores: store=str(stores[0].get("id",""))
        body="<h2>Catalog radar</h2><form method=get><select name=store><option value=''>Token default store</option>"
        for s in stores:
            sid=str(s.get("id",""))
            body+="<option value='"+esc(sid)+"'"+(" selected" if sid==store else "")+">"+esc(s.get("name") or sid)+"</option>"
        body+="</select><button>Load catalog</button></form>"
        if stores_error: body+="<p>Store discovery unavailable; using token default or manually selected ID.</p><form><input name=store placeholder='Store ID' inputmode=numeric><button>Load store</button></form>"
        data,error=pf("/sync/products?"+urllib.parse.urlencode({"offset":offset,"limit":30}),store)
        if error: return self.reply(502,body+"<div class=notice>"+esc(error)+"</div>")
        products=data.get("result",[])
        total=data.get("paging",{}).get("total",len(products))
        body+="<p>"+esc(total)+" products reported · page "+str(offset//30+1)+"</p><div class=grid>"
        for p in products:
            thumb=p.get("thumbnail_url") or ""
            img="<img loading=lazy alt='' src='"+esc(thumb)+"'>" if thumb.startswith("https://") else ""
            body+="<article class=card>"+img+"<h3>"+esc(p.get("name"))+"</h3><p>"+esc(p.get("synced"))+" synced / "+esc(p.get("variants"))+" variants</p><a href='"+esc(url(store=store,product=p.get("id")))+"'>View variants</a></article>"
        body+="</div><div class=nav>"
        if offset: body+="<a class=button href='"+esc(url(store=store,offset=max(0,offset-30)))+"'>Previous</a>"
        if offset+len(products)<total and products: body+="<a class=button href='"+esc(url(store=store,offset=offset+30))+"'>Next</a>"
        if not products: body+="<p>No synced products on this page. Printful product templates may not be exposed here.</p>"
        return self.reply(200,body+"</div>")
    def log_message(self, format, *args): pass
ThreadingHTTPServer(("0.0.0.0",int(os.getenv("PORT","10000"))),Handler).serve_forever()
