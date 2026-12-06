import os, json, base64, hmac, html, urllib.request, urllib.parse, urllib.error, hashlib, time, threading
from datetime import datetime
from zoneinfo import ZoneInfo
from decimal import Decimal
import secrets, struct, re
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
TOKEN = os.getenv("PRINTFUL_API_TOKEN", "")
SOURCE_TOKEN = os.getenv("PRINTFUL_SOURCE_TOKEN", "")
TEMPLATE_TOKEN = os.getenv("PRINTFUL_TEMPLATE_TOKEN", "")
SOURCE_STORE = "14311754"
PASSWORD = os.getenv("MERCH_GOBLIN_PASSWORD", "")
def esc(x): return html.escape(str(x if x is not None else ""), quote=True)
def pf(path, store="", payload=None, token_override=None, method=None):
    token=token_override or TOKEN
    if path.split("?")[0]=="/product-templates" or path.startswith("/product-templates/"):
        if payload is not None or (method and method.upper()!="GET"):
            return {}, "Template archive is read-only."
        token=TEMPLATE_TOKEN or token
        store=""
    if SOURCE_TOKEN and store==SOURCE_STORE:
        if payload is not None: return {}, "The TikTok artwork source is read-only."
        token=SOURCE_TOKEN
    headers = {"Accept":"application/json", "User-Agent":"EMTizzle-Merch-Goblin/3.1"}
    public_catalog=path.split("?")[0]=="/products" or path.startswith("/products/") or path.startswith("/variants/")
    if not public_catalog: headers["Authorization"]="Bearer "+token
    if store and not public_catalog: headers["X-PF-Store-Id"] = store
    try:
        if payload is not None: headers["Content-Type"]="application/json"
        request=urllib.request.Request("https://api.printful.com"+path, headers=headers, data=json.dumps(payload).encode() if payload is not None else None, method=method)
        with urllib.request.urlopen(request, timeout=18) as response:
            data=json.load(response)
            return data, ""
    except urllib.error.HTTPError as e:
        detail=""
        try:
            body=json.loads(e.read(16384))
            err=body.get("error",{})
            detail=str(err.get("message") if isinstance(err,dict) else err or "") 
            if not detail or detail=="None": detail=body.get("result","") if isinstance(body.get("result"),str) else ""
            detail=re.sub(r"https?://\S+|Bearer\s+\S+","[redacted]",detail,flags=re.I)
            for secret in (TOKEN,SOURCE_TOKEN,TEMPLATE_TOKEN):
                if secret: detail=detail.replace(secret,"[redacted]")
            detail=" ".join(detail.split())[:350]
        except Exception: pass
        return {}, "Printful returned HTTP "+str(e.code)+". Endpoint: "+path.split("?")[0]+". "+(detail or "No additional API error message.")
    except Exception: return {}, "Printful could not be reached. Try again."
def connected_stores():
    data,err=pf("/stores")
    if not SOURCE_TOKEN: return data,err
    old,old_err=pf("/stores",token_override=SOURCE_TOKEN)
    primary=data.get("result",[])
    secondary=old.get("result",[])
    if not isinstance(primary,list): primary=[]
    if not isinstance(secondary,list): secondary=[]
    merged={str(x["id"]):x for x in primary}
    for x in secondary:
        if str(x["id"])==SOURCE_STORE: merged[SOURCE_STORE]=x
    return {"result":list(merged.values())}, err or old_err

def preview_candidates(result):
    variants=result.get("sync_variants",[])
    photos=[]; artwork=[]
    for v in variants:
        for f in v.get("files",[]):
            typ=str(f.get("type","")).lower()
            if f.get("status") not in (None,"ok"): continue
            u=f.get("preview_url") or f.get("thumbnail_url")
            if not isinstance(u,str) or not u.startswith("https://"): continue
            if typ in ("preview","mockup"): photos.append(u)
            elif typ in ("front","default","back"): artwork.append(u)
    return photos,artwork

def catalog_preview(result,thumb=""):
    photos,artwork=preview_candidates(result)
    # Printful-generated product mockup, if supplied; otherwise the saved print file.
    if photos: return "<img loading=lazy alt='Printful product mockup' src='"+esc(photos[0])+"'><small>PRODUCT MOCKUP</small>"
    if artwork: return "<img loading=lazy alt='Saved print artwork' src='"+esc(artwork[0])+"'><small>ARTWORK PREVIEW · NOT A FITTED MOCKUP</small>"
    if thumb.startswith("https://"): return "<img loading=lazy alt='Product image unavailable' src='"+esc(thumb)+"'>"
    return "<div class=notice>No preview available yet.</div>"

def page(body):
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Merch Goblin // EMTizzle AI</title><style>
    *{box-sizing:border-box}body{margin:0;background:#100c19;color:#eee9f8;font:16px system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:22px}header{border-bottom:1px solid #4d315e;padding:24px 0}small,.tag{color:#b6ff73;letter-spacing:.12em}h1{font-size:clamp(36px,8vw,70px);line-height:1;margin:14px 0;color:#ff64d5;text-shadow:0 0 24px #ac247b}h2{color:#c7ff94}p{line-height:1.5;color:#c8bfd8}a{color:#b6ff73}button,input,select,.button{font:inherit;padding:12px;border:1px solid #7e4c8c;border-radius:10px;background:#21162d;color:#fff;max-width:100%}button,.button{background:#beff81;color:#181321;font-weight:bold;text-decoration:none;display:inline-block}form{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0;min-width:0}form>label{min-width:0;max-width:100%;overflow-wrap:anywhere}select,input[type=file]{max-width:100%;min-width:0}fieldset{min-width:0;max-width:100%}h2,h3{overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:14px}.card,.notice{background:#1b1327;border:1px solid #503760;border-radius:15px;padding:14px;overflow-wrap:anywhere}.card img{width:100%;aspect-ratio:1;object-fit:contain;background:#302439;border-radius:9px}.card h3{font-size:16px}footer{padding:26px 0;color:#aa9ab8}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #503760} .nav{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}
    </style><main><header><small>EMTIZZLE AI // GOBLIN HQ</small><h1>MERCH GOBLIN</h1><p>👹 Your mobile merchandise command center.</p><span class="tag">STUDIO MODE · HUMAN CONTROLLED</span></header>"""+body+"""<footer>NO ORDERS OR PAYMENTS · PRODUCT CREATION REQUIRES APPROVAL</footer></main></html>"""
EDITOR_JS = "(()=>{\nconst $=id=>document.getElementById(id), root=$('art-editor'), form=$('editor-form'), canvas=$('editor-preview'), ctx=canvas.getContext('2d'), input=$('original-art'), scale=$('editor-scale'), x=$('editor-x'), y=$('editor-y'), status=$('editor-status'), submit=$('editor-submit');\nconst aw=+root.dataset.width, ah=+root.dataset.height, dpi=+root.dataset.dpi;\nlet art=null,busy=false,drag=null,seq=0;\ncanvas.width=Math.max(1,Math.round(600*aw/Math.max(aw,ah)));canvas.height=Math.max(1,Math.round(600*ah/Math.max(aw,ah)));\nfunction geo(){const f=Math.min(aw/art.width,ah/art.height)*Number(scale.value)/100,w=Math.max(1,Math.min(aw,Math.round(art.width*f))),h=Math.max(1,Math.min(ah,Math.round(art.height*f)));return {w,h,l:Math.round((aw-w)*x.value/100),t:Math.round((ah-h)*y.value/100)};}\nfunction paint(){for(const k of ['scale','x','y'])$(k+'-value').textContent=$('editor-'+k).value+'%';ctx.clearRect(0,0,canvas.width,canvas.height);if(!art)return;const p=geo();ctx.drawImage(art,p.l*canvas.width/aw,p.t*canvas.height/ah,p.w*canvas.width/aw,p.h*canvas.height/ah);const d=Math.floor(dpi*Math.min(art.width/p.w,art.height/p.h));status.textContent=p.w+' × '+p.h+' px; offset '+p.l+', '+p.t+(d?' · estimated source resolution '+d+' DPI'+(d<dpi?' (below target)':''):'');}\ninput.addEventListener('change',async()=>{const id=++seq;if(art)art.close();art=null;submit.disabled=true;paint();const f=input.files[0];if(!f||f.size>10485760||!['image/png','image/jpeg'].includes(f.type)){status.textContent='Choose original PNG/JPEG under 10 MB.';return;}try{const a=await createImageBitmap(f);if(id!==seq){a.close();return;}if(a.width*a.height>40000000){a.close();throw Error();}art=a;scale.value=100;x.value=y.value=50;paint();submit.disabled=false;}catch(e){if(id===seq)status.textContent='Image could not be decoded. Try a smaller PNG/JPEG in Chrome.';}});\nfor(const c of [scale,x,y])c.addEventListener('input',paint);\n$('editor-center').onclick=()=>{x.value=y.value=50;paint();};\n$('editor-reset').onclick=()=>{scale.value=100;x.value=y.value=50;paint();};\ncanvas.onpointerdown=e=>{if(!art||busy)return;const p=geo(),r=canvas.getBoundingClientRect(),px=(e.clientX-r.left)*aw/r.width,py=(e.clientY-r.top)*ah/r.height;if(px<p.l||px>p.l+p.w||py<p.t||py>p.t+p.h)return;drag={id:e.pointerId,dx:px-p.l,dy:py-p.t};canvas.setPointerCapture(e.pointerId);};\ncanvas.onpointermove=e=>{if(!drag||drag.id!==e.pointerId||!art||busy)return;const r=canvas.getBoundingClientRect(),p=geo(),clamp=v=>Math.max(0,Math.min(100,Math.round(v)));if(aw>p.w)x.value=clamp(100*((e.clientX-r.left)*aw/r.width-drag.dx)/(aw-p.w));if(ah>p.h)y.value=clamp(100*((e.clientY-r.top)*ah/r.height-drag.dy)/(ah-p.h));paint();};\nfor(const ev of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(ev,()=>{drag=null;});\nform.addEventListener('submit',e=>{e.preventDefault();if(!art||busy||!form.reportValidity())return;busy=true;submit.disabled=true;input.disabled=true;status.textContent='Preparing print file…';const fail=m=>{busy=false;submit.disabled=false;input.disabled=false;status.textContent=m;};try{const out=document.createElement('canvas');out.width=aw;out.height=ah;const p=geo(),c=out.getContext('2d');c.imageSmoothingQuality='high';c.drawImage(art,p.l,p.t,p.w,p.h);out.toBlob(blob=>{out.width=out.height=1;if(!blob||blob.size>10485760){fail('Composed PNG exceeds 10 MB. Use simpler artwork or Printful Design Maker.');return;}try{const dt=new DataTransfer();dt.items.add(new File([blob],'goblin-positioned-art.png',{type:'image/png'}));$('composed-art').files=dt.files;form.submit();}catch(e){fail('This browser cannot upload the print file. Open in Chrome.');}},'image/png');}catch(e){fail('Could not compose print file on this device.');}});\n})();"
CREATE_LOCK=threading.Lock()
UPLOAD_LOCK=threading.Lock()
TEMP_ART={}
APPROVAL_PLANS={}
def prune_art():
    now=time.time()
    for key in list(TEMP_ART):
        if TEMP_ART[key][0]<now: del TEMP_ART[key]
    for key in list(APPROVAL_PLANS):
        if APPROVAL_PLANS[key]["expires"]<now: del APPROVAL_PLANS[key]
def image_info(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data)>33 and data[12:16]==b"IHDR":
        w,h=struct.unpack(">II",data[16:24])
        return "image/png",w,h
    if data.startswith(b"\xff\xd8"):
        i=2
        while i+4<len(data):
            if data[i]!=255: break
            while i<len(data) and data[i]==255: i+=1
            if i>=len(data): break
            marker=data[i]; i+=1
            if marker in (0xd9,0xda): break
            if marker==1 or 0xd0<=marker<=0xd7: continue
            if i+2>len(data): break
            n=int.from_bytes(data[i:i+2],"big")
            if n<2 or i+n>len(data): break
            if marker in (0xc0,0xc1,0xc2,0xc3) and n>=8:
                h,w=struct.unpack(">HH",data[i+3:i+7])
                return "image/jpeg",w,h
            i+=n
    raise ValueError("Unsupported image")
class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, auth=False):
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src https:; form-action 'self'; base-uri 'none'; frame-src 'self'; frame-ancestors 'self'")
        if auth: self.send_header("WWW-Authenticate",'Basic realm="Merch Goblin", charset="UTF-8"')
        self.end_headers()
        self.wfile.write(page(body).encode())
    def do_GET(self):
        try: return self.route_get()
        except (BrokenPipeError, ConnectionResetError): return
        except Exception as e:
            print("GET route failure:", type(e).__name__, flush=True)
            return self.reply(500,"<div class=notice>Studio encountered an internal error. No catalog changes were made by this request.</div><a href='/'>Return to catalog</a>")
    def route_get(self):
        if self.path.startswith("/temp-art/"):
            key=self.path.removeprefix("/temp-art/")
            with UPLOAD_LOCK:
                prune_art()
                item=TEMP_ART.get(key)
            if not item: return self.reply(404,"<p>Temporary art expired.</p>")
            _,mime,data=item
            self.send_response(200)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path=="/health": return self.reply(200,"<p>Service online.</p>")
        if not PASSWORD: return self.reply(503,"<div class=notice>Studio locked. Set MERCH_GOBLIN_PASSWORD in Render.</div>")
        expected="Basic "+base64.b64encode(("goblin:"+PASSWORD).encode()).decode()
        if not hmac.compare_digest(self.headers.get("Authorization","").encode(),expected.encode()): return self.reply(401,"<p>Private studio. Sign in as goblin.</p>",True)
        if not TOKEN: return self.reply(503,"<div class=notice>Set PRINTFUL_API_TOKEN in Render to connect your catalog.</div>")
        parsed=urllib.parse.urlsplit(self.path)
        if parsed.path=="/placement.js":
            self.send_response(200)
            self.send_header("Content-Type","application/javascript; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(EDITOR_JS.encode())
            return
        if parsed.path=="/catalog-preview": return self.catalog_preview_frame(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/replace-art": return self.replace_art(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/expand": return self.expand_variants(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/templates": return self.templates(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/template": return self.template_detail(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/connection": return self.connection_diagnostics()
        if parsed.path=="/mockup": return self.mockup_status(urllib.parse.parse_qs(parsed.query))
        if parsed.path=="/studio": return self.studio(urllib.parse.parse_qs(parsed.query))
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
            body+="</table><div class=card style='max-width:420px;margin-top:18px'>"+catalog_preview(result,product.get("thumbnail_url") or "")+"</div>"
            if store and store!=SOURCE_STORE: body+="<div class=nav><a class=button href='/expand?"+esc(urllib.parse.urlencode({"store":store,"product":prod}))+"'>Add sizes / colors</a><a class=button href='/replace-art?"+esc(urllib.parse.urlencode({"store":store,"product":prod}))+"'>Replace artwork</a></div>"
            return self.reply(200,body)

        stores_data,stores_error=connected_stores()
        stores=stores_data.get("result",[])
        if not isinstance(stores,list): stores=[]
        if not store and stores: store=str(stores[0].get("id",""))
        body="<div class=nav><a class=button href='/studio?store="+esc(store)+"'>👹 Daily Drop / Studio</a><a class=button href='/templates'>Art templates</a><a href='/connection'>Connection check</a></div><h2>Catalog radar</h2><form method=get><select name=store><option value=''>Token default store</option>"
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
        native=any(str(x.get("id"))==store and str(x.get("type","")).lower() in ("native","api","manual") for x in stores)
        for p in products:
            thumb=p.get("thumbnail_url") or ""
            if native or str(p.get("external_id") or "").startswith("mg-"):
                link="/catalog-preview?"+urllib.parse.urlencode({"store":store,"product":p["id"]})
                img="<iframe loading=lazy title='Product preview' src='"+esc(link)+"' style='border:0;width:100%;height:260px;border-radius:9px'></iframe>"
            else: img=catalog_preview({},thumb)
            body+="<article class=card>"+img+"<h3>"+esc(p.get("name"))+"</h3><p>"+esc(p.get("synced"))+" synced / "+esc(p.get("variants"))+" variants</p><a href='"+esc(url(store=store,product=p.get("id")))+"'>View variants</a></article>"
        body+="</div><div class=nav>"
        if offset: body+="<a class=button href='"+esc(url(store=store,offset=max(0,offset-30)))+"'>Previous</a>"
        if offset+len(products)<total and products: body+="<a class=button href='"+esc(url(store=store,offset=offset+30))+"'>Next</a>"
        if not products: body+="<p>No synced products on this page. Printful product templates may not be exposed here.</p>"
        return self.reply(200,body+"</div>")

    def catalog_preview_frame(self,q):
        store=q.get("store",[""])[0]; pid=q.get("product",[""])[0]
        if not store.isdigit() or not pid.isdigit(): return self.reply(400,"<p>Invalid preview.</p>")
        data,error=pf("/sync/products/"+pid,store)
        result=data.get("result",{})
        if error: return self.reply(200,"<p>Preview unavailable.</p>")
        p=result.get("sync_product",{})
        body=catalog_preview(result,"")
        doc="<!doctype html><html><meta name=viewport content='width=device-width,initial-scale=1'><style>body{margin:0;background:#21162d;color:#d2c5e1;font:12px system-ui;text-align:center}img{width:100%;height:225px;object-fit:contain;display:block}small{display:block;padding:6px}</style>"+body+"</html>"
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; img-src https:; style-src 'unsafe-inline'; frame-ancestors 'self'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(doc.encode())
    def studio(self,q):
        def get(k,default=""): return q.get(k,[default])[0]
        def fail(msg): return self.reply(400,"<div class=notice>"+esc(msg)+"</div><a href='/studio'>Back to Studio</a>")
        store=get("store")
        if store and not store.isdigit(): return fail("Invalid store.")
        sd,_=connected_stores()
        stores=sd.get("result",[])
        if not isinstance(stores,list): stores=[]
        if not store and stores: store=str(next((x for x in stores if str(x.get("type","")).lower()=="tiktok"),stores[0])["id"])
        if not store: return fail("Choose a store in Catalog Radar.")
        if stores and not any(str(x["id"])==store for x in stores): return fail("Artwork source store not accessible.")
        dest=get("dest")
        if not dest:
            candidates=[x for x in stores if str(x.get("type","")).lower() in ("native","api","manual","manual_order","manual orders","manual orders / api")]
            if len(candidates)==1: dest=str(candidates[0]["id"])
        if dest and (not dest.isdigit() or not any(str(x["id"])==dest for x in stores)): return fail("Select an accessible manufacturing destination.")
        data,error=pf("/sync/products?offset=0&limit=30",store)
        source_error=error
        sources=sorted([p for p in data.get("result",[]) if not str(p.get("external_id") or "").startswith("mg-")],key=lambda p:int(p["id"]))
        data,error=pf("/products",store)
        blank_error=error
        blanks=sorted([p for p in data.get("result",[]) if not p.get("is_discontinued") and any(k in str(p.get("type_name","")).lower() for k in ("t-shirt","hoodie","poster","sticker","mug","sweatshirt","tote")) and not any(k in str(p.get("title","")).lower() for k in ("embroidered","all-over","all over"))],key=lambda p:int(p["id"]))

        day=datetime.now(ZoneInfo("America/Los_Angeles")).date()
        seed=day.toordinal()
        source=get("source",str(sources[seed%len(sources)]["id"]) if sources else "upload")
        target=get("target",str(blanks[(seed*7)%len(blanks)]["id"]) if blanks else "")
        selected=next((p for p in sources if str(p["id"])==source),None)
        blank=next((p for p in blanks if str(p["id"])==target),None)
        if source=="upload": selected={"name":"Original artwork"}
        if selected is None: source="upload"; selected={"name":"Original artwork"}
        b="<div class=nav><a href='/?store="+esc(store)+"'>← Catalog radar</a></div><h2>DAILY DROP // "+esc(day)+"</h2><p>One fresh remix suggestion each day you open Studio. This rotates existing art and real Printful blanks, not verified sales trends.</p>"
        b+="<form method=get action='/studio'><label>Artwork source store<br><select name=store>"
        for x in stores:
            sid=str(x["id"])
            b+="<option value='"+esc(sid)+"'"+(" selected" if sid==store else "")+">"+esc(x.get("name"))+" ("+esc(x.get("type"))+")</option>"
        b+="</select></label><label>Manufacturing destination<br><select name=dest required><option value=''>Select API store</option>"
        for x in stores:
            sid=str(x["id"])
            if sid==SOURCE_STORE: continue
            b+="<option value='"+esc(sid)+"'"+(" selected" if sid==dest else "")+">"+esc(x.get("name"))+" ("+esc(x.get("type"))+")</option>"
        b+="</select></label><button name=switch value=yes>Switch stores</button></form><form method=get action='/studio'><input type=hidden name=store value='"+esc(store)+"'><input type=hidden name=dest value='"+esc(dest)+"'><label>Artwork source<br><select name=source>"
        b+="<option value='upload'"+(" selected" if source=="upload" else "")+">Upload new artwork / saved file</option>"
        for p in sources: b+="<option value='"+esc(p["id"])+"'"+(" selected" if str(p["id"])==source else "")+">"+esc(p["name"])+"</option>"
        b+="</select></label><label>New blank<br><select name=target>"
        for p in blanks: b+="<option value='"+esc(p["id"])+"'"+(" selected" if str(p["id"])==target else "")+">"+esc(p["title"])+"</option>"
        b+="</select></label><label>Saved Printful file ID (optional)<br><input name=saved inputmode=numeric value='"+esc(get("saved"))+"'></label><button>Load remix</button></form>"
        if source_error: b+="<p>Source catalog: "+esc(source_error)+"</p>"
        elif not sources: b+="<p>This source store has no existing products. Choose your TikTok store above or upload fresh artwork.</p>"
        if blank_error or not blank: return self.reply(200,b+"<p>Blank catalog: "+esc(blank_error or "No matching blank. Select another product.")+"</p>")
        details={}
        if source!="upload":
            details,error=pf("/sync/products/"+source,store)
            if error: b+="<p>Source art: "+esc(error)+"</p>"
        arts={"upload":{"id":"upload","filename":"Upload original from phone","width":"—","height":"—"}}
        saved=get("saved")
        if saved.isdigit():
            fd,fe=pf("/files/"+saved,store)
            f=fd.get("result",{})
            if not fe and f.get("status")=="ok" and f.get("id") and f.get("width") and f.get("height"):
                arts[str(f["id"])]=f
            else: b+="<p>Saved artwork unavailable for this store: "+esc(fe or f.get("status"))+"</p>"
        for v in details.get("result",{}).get("sync_variants",[]):
            for f in v.get("files",[]):
                if f.get("id") and f.get("status")=="ok" and f.get("type") in ("default","front","back") and f.get("mime_type") in ("image/png","image/jpeg") and f.get("width") and f.get("height"):
                    arts[str(f["id"])]=f
        data,error=pf("/products/"+target,store)
        if error: return self.reply(502,b+"<p>"+esc(error)+"</p>")
        info=data.get("result",{})
        product=info.get("product",{})
        variants=[v for v in info.get("variants",[]) if v.get("in_stock") is not False and v.get("price") is not None]
        files=[f for f in product.get("files",[]) if f.get("id") in ("default","front")]
        if not arts or not variants or not files: return self.reply(200,b+"<p>No reusable PNG/JPEG print art, eligible variants or simple placement for this pair. Try another combination.</p>")
        if get("art"):
            if not dest or dest==SOURCE_STORE: return fail("Choose your new API store as manufacturing destination first. TikTok is read-only.")
            _,access_error=pf("/store/products?offset=0&limit=1",dest)
            if access_error: return fail("Destination does not support direct product creation: "+access_error)
            art=arts.get(get("art"))
            requested=set(q.get("variant",[]))
            if get("all")=="yes": requested={str(v["id"]) for v in variants}
            selected_variants=[v for v in variants if str(v["id"]) in requested]
            if not selected_variants or len(selected_variants)!=len(requested) or len(selected_variants)>50: return fail("Choose 1–50 available variants. For larger selections choose a smaller set.")
            variant=selected_variants[0]
            name=get("name").strip()
            if not art or not variant or not name or len(name)>120: return fail("Choose valid art, variant and name.")
            try:
                price=Decimal(get("price"))
                cost=max(Decimal(str(v["price"])) for v in selected_variants)
                if not price.is_finite() or not cost.is_finite() or price<cost or price>1000 or price<=0: raise ValueError()
                price=price.quantize(Decimal("0.01"))
                if price<cost: raise ValueError()
            except Exception: return fail("Enter a price at or above the blank cost, up to 1000.")
            plan={"target":int(target),"store":dest,"source_store":store,"art":int(art["id"]) if str(art["id"]).isdigit() else "upload","variant":int(variant["id"]),"variants":[int(v["id"]) for v in selected_variants],"placement":files[0]["id"],"name":name,"price":str(price),"exp":int(time.time())+900}
            raw=base64.urlsafe_b64encode(json.dumps(plan,separators=(",",":")).encode()).decode()
            sig=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
            b+="<div class=notice><h2>Review product proposal</h2><p>"+esc(name)+"<br>"+esc(len(selected_variants))+" selected variants<br>Destination: "+esc(next((x.get("name") for x in stores if str(x["id"])==dest),dest))+"<br>Placement: "+esc(plan["placement"])+"<br>Art: "+esc(art.get("filename"))+" ("+esc(art["width"])+" × "+esc(art["height"])+" px)<br>Retail: "+esc(price)+" "+esc(product.get("currency",""))+" · Blank cost: "+esc(cost)+"<br>Difference before shipping, taxes, fees and extra print costs: "+esc(price-cost)+"</p>"
            b+="<table><tr><th>Selected variant</th><th>Blank cost</th><th>Retail</th></tr>"
            for v in selected_variants: b+="<tr><td>"+esc(v["name"])+"</td><td>"+esc(v["price"])+"</td><td>"+esc(price)+"</td></tr>"
            b+="</table><p>Cost shown above is the highest selected blank cost; difference is the minimum before expenses.</p>"
            image=art.get("preview_url") or art.get("thumbnail_url") or ""
            if image.startswith("https://"): b+="<img style='max-width:100%;max-height:300px' src='"+esc(image)+"' alt='Source artwork'>"
            b+="<p>Original art only, not a fitted mockup. Check cropping, resolution, placement and rights. Creation adds a synced product to a compatible Printful API store, not necessarily a private draft or public listing.</p>"
            b+="<h2>Listing copy</h2><p>"+esc(name)+" — original EMTizzle AI artwork on "+esc(variant["name"])+". A little glitchcore for everyday life. Review the actual mockup and product specifications before listing.</p><form method=post action='/studio/mockup'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><button>Generate Printful mockup</button><button formaction='/studio/editor'>Edit size / placement</button></form>"
            b+="</div>"
            return self.reply(200,b)
        b+="<h2>Remix workbench</h2><p>Select sizes and colors for one product. One retail price applies to all selected variants; check the cost of each.</p><div class=grid>"
        for f in list(arts.values())[:24]:
            if f["id"]=="upload": continue
            image=f.get("preview_url") or f.get("thumbnail_url") or ""
            b+="<article class=card>"+("<img src='"+esc(image)+"' alt='Source art'>" if image.startswith("https://") else "")+"<p>"+esc(f.get("filename") or f["id"])+" · File "+esc(f["id"])+"</p></article>"
        b+="</div><form method=get action='/studio'>"
        for k,v in (("store",store),("dest",dest),("source",source),("target",target),("saved",get("saved"))): b+="<input type=hidden name='"+k+"' value='"+esc(v)+"'>"
        b+="<label>Artwork<br><select name=art>"
        for f in arts.values(): b+="<option value='"+esc(f["id"])+"'>"+esc(f.get("filename") or "Art")+" / "+esc(f["id"])+"</option>"
        b+="</select></label><fieldset style='width:100%;min-width:0;border:1px solid #503760;border-radius:12px'><legend>Sizes and colors</legend><label style='display:block;padding:10px'><input type=checkbox name=all value=yes> Select all available variants (max 50)</label>"
        for v in variants: b+="<label style='display:block;padding:9px;border-top:1px solid #503760'><input type=checkbox name=variant value='"+esc(v["id"])+"'> "+esc(v["name"])+" — "+esc(v["price"])+" "+esc(product.get("currency",""))+"</label>"
        name=(str(selected.get("name",""))+" // "+str(blank.get("type_name",""))+" Remix")[:120]
        b+="</fieldset><label>Product name<br><input required maxlength=120 name=name value='"+esc(name)+"'></label><label>Retail price ("+esc(product.get("currency",""))+")<br><input required type=number name=price min=0.01 max=1000 step=0.01></label><button>Review draft proposal</button></form>"
        return self.reply(200,b)
    def do_POST(self):
        if self.path not in ("/studio/create","/studio/mockup","/studio/editor","/studio/mockup-upload","/studio/approve-preview","/expand"): return self.reply(404,"<p>Not found.</p>")
        if not PASSWORD or not TOKEN: return self.reply(503,"<p>Studio locked.</p>")
        expected="Basic "+base64.b64encode(("goblin:"+PASSWORD).encode()).decode()
        if not hmac.compare_digest(self.headers.get("Authorization","").encode(),expected.encode()): return self.reply(401,"<p>Sign in.</p>",True)
        if self.path=="/studio/mockup-upload": return self.upload_mockup()
        if self.path=="/studio/approve-preview": return self.approve_preview()
        if self.path=="/expand": return self.expand_submit()
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length<1 or length>16000: raise ValueError()
            q=urllib.parse.parse_qs(self.rfile.read(length).decode())
            if self.path=="/studio/create" and q.get("approve",[""])[0]!="yes": raise ValueError()
            raw,sig=q["plan"][0].split(".",1)
            expected=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            plan=json.loads(base64.urlsafe_b64decode(raw))
            if plan["exp"]<time.time(): raise ValueError()
        except Exception: return self.reply(400,"<p>Approval missing or expired. Review the proposal again.</p><a href='/studio'>Studio</a>")
        if self.path=="/studio/editor": return self.placement_editor(plan)
        if self.path=="/studio/mockup": return self.start_mockup(plan)
        if self.path=="/studio/create": return self.reply(400,"<p>Use the completed mockup approval workflow to create products.</p><a href='/studio'>Studio</a>")
        store=plan["store"]
        key="mg-"+hashlib.sha256((store+":"+str(plan["art"])+":"+str(plan["variant"])+":"+plan["placement"]).encode()).hexdigest()[:20]
        with CREATE_LOCK:
            existing,error=pf("/sync/products/@"+key,store)
            if not error: return self.reply(200,"<p>This artwork/variant combination already exists. No duplicate created.</p><a href='/'>Catalog</a>")
            if not error.startswith("Printful returned HTTP 404"): return self.reply(502,"<p>Could not verify duplicates or API store support: "+esc(error)+"</p>")
            payload={"sync_product":{"name":plan["name"],"external_id":key},"sync_variants":[{"variant_id":plan["variant"],"retail_price":plan["price"],"files":[{"id":plan["art"],"type":plan["placement"]}]}]}
            result,error=pf("/store/products",store,payload)
        if error: return self.reply(502,"<p>Creation not confirmed: "+esc(error)+"</p><p>Check catalog before retrying. The token may require sync_products scope and a compatible API store.</p><a href='/studio'>Studio</a>")
        return self.reply(200,"<h2>PRODUCT CREATED</h2><p>"+esc(plan["name"])+" · Printful ID "+esc(result.get("result",{}).get("id"))+"</p><p>No order placed. Verify storefront status in Printful.</p><a class=button href='/?store="+esc(store)+"'>View catalog</a>")


    def connection_diagnostics(self):
        data,error=pf("/oauth/scopes")
        b="<div class=nav><a href='/'>← Catalog</a></div><h2>Connection diagnostics</h2>"
        if error: b+="<p>"+esc(error)+"</p>"
        for scope in data.get("result",{}).get("scopes",[]):
            b+="<p>"+esc(scope.get("display_name"))+" · "+esc(scope.get("scope"))+"</p>"
        sd,se=connected_stores()
        b+="<h2>Store access</h2><p>Separate TikTok source token: "+("configured" if SOURCE_TOKEN else "not configured (optional if your main token sees both stores)")+"</p>"
        if se: b+="<p>"+esc(se)+"</p>"
        for store in sd.get("result",[]):
            sid=str(store.get("id",""))
            b+="<p>"+esc(store.get("name"))+" · ID "+esc(sid)+" · Type "+esc(store.get("type"))+"</p>"
            _,err=pf("/sync/products?offset=0&limit=1",sid)
            b+="<p>Synced catalog: "+esc(err or "OK")+"</p>"
            _,err=pf("/store/products?offset=0&limit=1",sid)
            b+="<p>Manual/API product endpoint: "+esc(err or "OK")+"</p>"
        _,err=pf("/products")
        b+="<h2>Public blank catalog</h2><p>"+esc(err or "OK")+"</p>"
        _,err=pf("/product-templates?offset=0&limit=1")
        b+="<h2>Account template access</h2><p>Separate template token: "+("configured" if TEMPLATE_TOKEN else "not configured; using primary token")+"</p><p>"+esc(err or "OK")+"</p><p>Templates require Account (all stores) access, not just store-level permissions. No order or payment permissions needed.</p>"
        return self.reply(200,b)
    def templates(self,q):
        try: offset=max(0,min(10000,int(q.get("offset",["0"])[0])))
        except ValueError: offset=0
        data,error=pf("/product-templates?"+urllib.parse.urlencode({"limit":30,"offset":offset}))
        b="<div class=nav><a href='/'>← Catalog</a></div><h2>Printful template archive</h2><p>Tap a design to inspect its product, sizes, colors and print placements. Your original templates remain unchanged.</p>"
        if error: return self.reply(200,b+"<p>"+esc(error)+"</p><p>Configure PRINTFUL_TEMPLATE_TOKEN in Render with account-level product_templates/read access. Never enter the token into this page.</p>")
        items=data.get("result",{}).get("items",[])
        total=data.get("paging",{}).get("total",len(items))
        b+="<p>"+esc(total)+" templates reported</p><div class=grid>"
        for t in items:
            image=t.get("mockup_file_url") or ""
            tid=str(t.get("id",""))
            card=("<img loading=lazy src='"+esc(image)+"' alt='Template preview'>" if image.startswith("https://") else "")+"<h3>"+esc(t.get("title"))+"</h3><p>Template "+esc(tid)+" · "+esc(len(t.get("available_variant_ids") or []))+" variants</p>"
            if tid.isdigit():
                link="/template?"+urllib.parse.urlencode({"id":tid,"offset":offset})
                b+="<a class=card href='"+esc(link)+"' style='display:block;text-decoration:none;color:inherit'>"+card+"<span class=button style='width:100%;text-align:center'>Open design →</span></a>"
            else: b+="<article class=card>"+card+"</article>"
        b+="</div><div class=nav>"
        if offset: b+="<a class=button href='/templates?offset="+str(max(0,offset-30))+"'>Previous</a>"
        if offset+len(items)<total and items: b+="<a class=button href='/templates?offset="+str(offset+30)+"'>Next</a>"
        return self.reply(200,b+"</div>")
    def template_detail(self,q):
        tid=q.get("id",[""])[0]
        offset=q.get("offset",["0"])[0]
        if not offset.isdigit(): offset="0"
        b="<div class=nav><a href='/templates?offset="+esc(offset)+"'>← Template archive</a></div>"
        if not tid.isdigit(): return self.reply(400,b+"<p>Invalid template ID.</p>")
        data,error=pf("/product-templates/"+tid)
        if error: return self.reply(502,b+"<div class=notice>"+esc(error)+"</div>")
        t=data.get("result",{})
        if not isinstance(t,dict): return self.reply(502,b+"<p>Template details unavailable.</p>")
        target=str(t.get("product_id") or "")
        ids={str(v) for v in (t.get("available_variant_ids") or [])}
        title=t.get("title") or "Printful template"
        b+="<h2>"+esc(title)+"</h2><p>Template "+esc(tid)+" · "+str(len(ids))+" saved variants</p>"
        image=t.get("mockup_file_url") or ""
        if isinstance(image,str) and image.startswith("https://"):
            b+="<div class=card style='max-width:480px'><img src='"+esc(image)+"' alt='Saved template mockup'><small>TEMPLATE MOCKUP · NOT ORIGINAL PRINT ART</small></div>"
        placements=[p for p in (t.get("placements") or []) if isinstance(p,dict)]
        if placements:
            b+="<h3>Print placements</h3><ul>"
            for p in placements:
                b+="<li>"+esc(p.get("display_name") or p.get("placement"))+" · "+esc(p.get("technique_display_name") or p.get("technique_key") or "Technique not specified")+"</li>"
            b+="</ul>"
        if not target.isdigit(): return self.reply(200,b+"<p>No catalog blank ID returned for this template.</p>")
        data,error=pf("/products/"+target)
        if error: return self.reply(200,b+"<p>"+esc(error)+"</p>")
        result=data.get("result",{})
        product=result.get("product",{})
        b+="<h3>Catalog product</h3><p>"+esc(product.get("title") or target)+" · Blank ID "+esc(target)+"</p>"
        variants=[v for v in result.get("variants",[]) if str(v.get("id")) in ids]
        if variants:
            b+="<h3>Saved sizes and colors</h3><table><tr><th>Variant</th><th>Blank cost</th></tr>"
            for v in variants:
                b+="<tr><td>"+esc(v.get("name"))+"</td><td>"+esc(v.get("price"))+" "+esc(product.get("currency",""))+"</td></tr>"
            b+="</table>"
        else: b+="<p>Saved variant details were not returned by the catalog.</p>"
        supported=not product.get("is_discontinued") and any(k in str(product.get("type_name","")).lower() for k in ("t-shirt","hoodie","poster","sticker","mug","sweatshirt","tote")) and not any(k in str(product.get("title","")).lower() for k in ("embroidered","all-over","all over")) and any(f.get("id") in ("default","front") for f in product.get("files",[]))
        b+="<div class=notice><h3>Remix this design</h3><p>Printful's template read API provides the saved mockup and variant metadata, not the editable original artwork. Use your original PNG/JPEG or a saved Printful file ID. The original template will not be modified.</p>"
        if supported:
            link="/studio?"+urllib.parse.urlencode({"source":"upload","target":target})
            b+="<a class=button href='"+esc(link)+"'>Use this blank in Design Studio →</a><p>Select variants and retail price, review the proposal, then tap Edit size / placement to open the artwork editor.</p>"
        else: b+="<p>This blank is outside Goblin's current simple-print editor support. Edit embroidery, all-over print and complex products in Printful Design Maker.</p>"
        return self.reply(200,b+"</div>")

    def placement_editor(self,plan):
        b="<div class=nav><a href='/studio'>← Studio</a></div><h2>Artwork placement editor</h2>"
        def fail(msg): return self.reply(400,b+"<div class=notice>"+esc(msg)+"</div>")
        store=plan["store"]
        if store==SOURCE_STORE: return fail("Choose your manufacturing store.")
        data,error=pf("/mockup-generator/printfiles/"+str(plan["target"]),store)
        if error: return fail(error)
        info=data.get("result",{})
        maps={str(m["variant_id"]):m.get("placements",{}) for m in info.get("variant_printfiles",[])}
        placement=plan["placement"]
        first=maps.get(str(plan["variant"]),{})
        if placement=="default" and placement not in first and "front" in first: placement="front"
        area=first.get(placement)
        if area is None or any(maps.get(str(v),{}).get(placement)!=area for v in plan.get("variants",[plan["variant"]])):
            return fail("Selected variants must share a print area. Select a compatible batch.")
        dims=next((d for d in info.get("printfiles",[]) if str(d.get("printfile_id"))==str(area)),{})
        try:
            aw,ah=int(dims["width"]),int(dims["height"])
            dpi=int(dims.get("dpi") or 0)
            if min(aw,ah)<1 or max(aw,ah)>10000 or aw*ah>24000000: raise ValueError()
        except (TypeError,ValueError,KeyError):
            return fail("Print area unavailable or too large for this mobile editor. Use Printful Design Maker.")
        plan=dict(plan,composed=[aw,ah],exp=int(time.time())+1800)
        raw=base64.urlsafe_b64encode(json.dumps(plan,separators=(",",":")).encode()).decode()
        sig=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
        b+="<p>"+esc(plan["name"])+" · "+esc(placement)+" print area · "+str(aw)+" × "+str(ah)+" px. Upload your original PNG or JPEG. Aspect ratio is preserved. This is the print area, not a garment mockup.</p>"
        b+="<section id=art-editor class=notice data-width='"+str(aw)+"' data-height='"+str(ah)+"' data-dpi='"+str(dpi)+"'>"
        b+="<label>Original artwork<br><input id=original-art type=file accept='image/png,image/jpeg'></label>"
        b+="<div style='margin:16px auto;max-width:460px;width:100%;background:#ddd;background-image:conic-gradient(#aaa 25%,#ddd 0 50%,#aaa 0 75%,#ddd 0);background-size:20px 20px;border:2px dashed #ff64d5'><canvas id=editor-preview aria-label='Artwork preview in print area' style='display:block;width:100%;height:auto;touch-action:none'></canvas></div>"
        b+="<p>Drag the art within the print area or use the sliders. Checkerboard means transparent.</p>"
        for ident,label,low,high,value in (("scale","Size (% of maximum fit)",5,100,100),("x","Horizontal position",0,100,50),("y","Vertical position",0,100,50)):
            b+="<label style='display:block;margin:14px 0'>"+label+" · <output id='"+ident+"-value'>"+str(value)+"%</output><br><input id='editor-"+ident+"' type=range min='"+str(low)+"' max='"+str(high)+"' value='"+str(value)+"' style='width:100%;padding:0;accent-color:#beff81'></label>"
        b+="<div class=nav><button type=button id=editor-center>Center</button><button type=button id=editor-reset>Reset / fit</button></div><p id=editor-status role=status>Choose original artwork.</p>"
        b+="<form id=editor-form method=post action='/studio/mockup-upload' enctype='multipart/form-data'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><input id=composed-art type=file name=image hidden><label><input type=checkbox name=consent value=yes required> Allow Printful to fetch the composed artwork via a temporary, unguessable URL (up to 30 minutes).</label><button id=editor-submit disabled>Generate Printful mockup</button></form><noscript>Enable JavaScript to use the placement editor.</noscript></section><script src='/placement.js' defer></script>"
        b+="<p>The editor creates a full-size transparent PNG with placement baked into the print file. For paper products, unprinted areas depend on the product. Review the finished Printful mockup and design before selling. No product changes until approval.</p>"
        return self.reply(200,b)

    def upload_mockup(self):
        try:
            length=int(self.headers.get("Content-Length","0"))
            ctype=self.headers.get("Content-Type","")
            if length<1 or length>10*1024*1024+16384 or not ctype.startswith("multipart/form-data;") or "\r" in ctype or "\n" in ctype: raise ValueError()
            msg=BytesParser(policy=default).parsebytes(("Content-Type: "+ctype+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+self.rfile.read(length))
            fields={p.get_param("name",header="content-disposition"):p.get_payload(decode=True) for p in msg.iter_parts()}
            if fields.get("consent")!=b"yes": raise ValueError()
            raw,sig=fields["plan"].decode().split(".",1)
            expected=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            plan=json.loads(base64.urlsafe_b64decode(raw))
            if plan["exp"]<time.time(): raise ValueError()
            data=fields["image"]
            if len(data)>10*1024*1024: raise ValueError()
            mime,w,h=image_info(data)
            if not (0<w<=20000 and 0<h<=20000 and w*h<=100000000): raise ValueError()
            if plan.get("composed") and (mime!="image/png" or [w,h]!=plan["composed"]): raise ValueError()
        except Exception: return self.reply(400,"<p>Upload rejected. Choose a PNG or JPEG under 10 MB and approve the temporary transfer. If your proposal expired, review it again.</p><a href='/studio'>Studio</a>")
        key=secrets.token_urlsafe(32)
        with UPLOAD_LOCK:
            prune_art()
            if sum(len(v[2]) for v in TEMP_ART.values())+len(data)>40*1024*1024: return self.reply(503,"<p>Temporary preview storage is full. Try another time.</p><a href='/studio'>Studio</a>")
            TEMP_ART[key]=(time.time()+1800,mime,data)
        url="https://merch-goblin.onrender.com/temp-art/"+key
        return self.start_mockup(plan,{"url":url,"status":"ok","width":w,"height":h})
    def start_mockup(self,plan,uploaded=None):
        store=plan["store"]
        b="<div class=nav><a href='/studio?store="+esc(store)+"'>← Studio</a></div><h2>Mockup generator</h2>"
        if uploaded:
            art=uploaded
            b+="<p>Preview uses your uploaded original. Approval saves this exact file to Printful and "+("updates the existing product artwork." if plan.get("replace_pid") else "creates the product.")+"</p>"
        else:
            data,error=pf("/files/"+str(plan["art"]),plan.get("source_store",store)) if plan["art"]!="upload" else ({}, "Upload original artwork")
            art=data.get("result",{})
            if error or not str(art.get("url") or "").startswith("https://") or art.get("status")!="ok":
                plan=dict(plan,exp=int(time.time())+1800)
                raw=base64.urlsafe_b64encode(json.dumps(plan,separators=(",",":")).encode()).decode()
                sig=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
                b+="<div class=notice><h2>Upload original artwork</h2><p>Printful did not supply a usable source URL. Choose the original PNG or JPEG from your phone (up to 10 MB). Do not upload a product thumbnail. After reviewing the preview, you can approve creation of a new product using this exact file. Your existing product is unchanged.</p>"
                b+="<form method=post action='/studio/mockup-upload' enctype='multipart/form-data'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><input type=file name=image accept='image/png,image/jpeg' required><label><input type=checkbox name=consent value=yes required> Allow Printful to fetch this image through a temporary, unguessable link (up to 30 minutes).</label><button>Upload art and generate mockup</button></form><p>The image is held in temporary server memory, not added to GitHub or a public gallery. Printful may retain its own copy according to its policies.</p></div>"
                return self.reply(200,b)
        url=art.get("url") or ""
        data,error=pf("/mockup-generator/printfiles/"+str(plan["target"]),store)
        if error: return self.reply(502,b+"<p>"+esc(error)+"</p>")
        info=data.get("result",{})
        mapping=next((m for m in info.get("variant_printfiles",[]) if str(m.get("variant_id"))==str(plan["variant"])),{})
        placements=mapping.get("placements",{})
        placement=plan["placement"]
        if placement not in placements and placement=="default" and "front" in placements: placement="front"
        if placement not in placements: return self.reply(400,b+"<p>No matching print area for this variant.</p>")
        dims=next((d for d in info.get("printfiles",[]) if str(d.get("printfile_id"))==str(placements[placement])),{})
        try:
            aw,ah=int(dims["width"]),int(dims["height"])
            w,h=int(art["width"]),int(art["height"])
            if min(aw,ah,w,h)<=0: raise ValueError()
            scale=min(aw/w,ah/h)
            pw,ph=max(1,round(w*scale)),max(1,round(h*scale))
        except Exception: return self.reply(400,b+"<p>Print area or art dimensions unavailable.</p>")
        if plan.get("composed") and ([aw,ah]!=plan["composed"] or [w,h]!=[aw,ah]): return self.reply(400,b+"<p>Print area changed. Reopen the editor.</p>")
        position={"area_width":aw,"area_height":ah,"width":pw,"height":ph,"top":(ah-ph)//2,"left":(aw-pw)//2}
        variant_ids=plan.get("variants",[plan["variant"]])
        for vid in variant_ids:
            vm=next((m for m in info.get("variant_printfiles",[]) if str(m.get("variant_id"))==str(vid)),{})
            area=vm.get("placements",{}).get(placement)
            if area!=placements[placement]: return self.reply(400,b+"<p>Selected variants use different print areas. Choose variants with matching print areas for this batch. No product created.</p>")
        payload={"variant_ids":variant_ids,"format":"jpg","width":1000,"files":[{"placement":placement,"image_url":url,"position":position}]}
        data,error=pf("/mockup-generator/create-task/"+str(plan["target"]),store,payload)
        if error: return self.reply(502,b+"<p>"+esc(error)+"</p>")
        task=data.get("result",{}).get("task_key")
        if not task: return self.reply(502,b+"<p>Printful did not return a mockup task.</p>")
        approval_key=secrets.token_urlsafe(32)
        with UPLOAD_LOCK:
            prune_art()
            if len(APPROVAL_PLANS)<100:
                APPROVAL_PLANS[approval_key]={"expires":time.time()+1750,"plan":dict(plan),"task":task,"url":url,"position":position,"placement":placement,"file_id":None if uploaded or plan.get("source_store",store)!=store else int(plan["art"])}
            else: approval_key=""
        ticket={"store":store,"task":task,"ready":int(time.time())+10,"exp":int(time.time())+86400,"approval":approval_key}
        raw=base64.urlsafe_b64encode(json.dumps(ticket).encode()).decode()
        sig=hmac.new(PASSWORD.encode(),("mockup:"+raw).encode(),hashlib.sha256).hexdigest()
        link="/mockup?"+urllib.parse.urlencode({"ticket":raw+"."+sig})
        return self.reply(200,b+"<p>Printful accepted the mockup request. Check its status when ready. Mockup links are temporary; save the image if you want to keep it.</p><a class=button href='"+esc(link)+"'>Check mockup</a><p>Review the finished mockup before approving creation of the product.</p>")
    def mockup_status(self,q):
        b="<div class=nav><a href='/studio'>← Studio</a></div><h2>Mockup results</h2>"
        try:
            raw,sig=q["ticket"][0].split(".",1)
            expected=hmac.new(PASSWORD.encode(),("mockup:"+raw).encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            ticket=json.loads(base64.urlsafe_b64decode(raw))
            if ticket["exp"]<time.time(): raise ValueError()
        except Exception: return self.reply(400,b+"<p>Invalid or expired mockup ticket.</p>")
        retry="<a class=button href='"+esc(self.path)+"'>Check again</a>"
        if ticket["ready"]>time.time(): return self.reply(200,b+"<p>Printful requires at least 10 seconds before the first check.</p>"+retry)
        data,error=pf("/mockup-generator/task?"+urllib.parse.urlencode({"task_key":ticket["task"]}),ticket["store"])
        if error: return self.reply(502,b+"<p>"+esc(error)+"</p>"+retry)
        result=data.get("result",{})
        status=result.get("status")
        if status!="completed": return self.reply(200,b+"<p>Status: "+esc(status)+" · "+esc(result.get("error"))+"</p>"+retry)
        b+="<p>Temporary mockups from Printful. Long-press an image to save it.</p><div class=grid>"
        for m in result.get("mockups",[]):
            for url in [m.get("mockup_url")]+[e.get("url") for e in m.get("extra",[])]:
                if isinstance(url,str) and url.startswith("https://"): b+="<article class=card><a href='"+esc(url)+"'><img src='"+esc(url)+"' alt='Printful product mockup'></a></article>"
        b+="</div>"
        with UPLOAD_LOCK:
            prune_art()
            entry=APPROVAL_PLANS.get(ticket.get("approval",""))
        if entry and entry["task"]==ticket["task"] and entry["plan"]["store"]==ticket["store"]:
            p=entry["plan"]
            if p.get("replace_pid"):
                b+="<div class=notice><h2>Replace artwork on existing product?</h2><p>"+esc(p["name"])+" · Product "+esc(p["replace_pid"])+" · "+str(len(p["replace_variants"]))+" selected variants. Existing variant IDs, prices and product title are retained. Old mockup images may need refreshing in Printful.</p><form method=post action='/studio/approve-preview'><input type=hidden name=approval value='"+esc(ticket["approval"])+"'><input type=hidden name=approve value=yes><button type=submit>OK — Replace artwork</button></form></div>"
                return self.reply(200,b)
            b+="<div class=notice><h2>Ready for approval?</h2><p>"+esc(p["name"])+" · "+esc(len(p.get("variants",[p["variant"]])))+" variants"+" · Retail "+esc(p["price"])+" (store currency) · Store "+esc(p["store"])+"</p><p>OK saves the exact artwork used for this preview, then creates all selected variants under one product in your Printful catalog. It does not place an order or guarantee a public storefront listing. Confirm final print placement and quality in Printful before offering it for sale.</p><form method=post action='/studio/approve-preview'><input type=hidden name=approval value='"+esc(ticket["approval"])+"'><input type=hidden name=approve value=yes><button type=submit>OK — Create this product</button></form></div>"
        else: b+="<p>This preview predates the approval workflow or its session expired. Generate a new preview to enable creation.</p>"
        return self.reply(200,b)
    def approve_preview(self):
        b="<div class=nav><a href='/studio'>← Studio</a></div><h2>Product approval</h2>"
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: raise ValueError()
            q=urllib.parse.parse_qs(self.rfile.read(n).decode())
            key=q["approval"][0]
        except Exception: return self.reply(400,b+"<p>The approval form was incomplete. Return to your mockup and press OK again.</p>")
        if q.get("approve",[""])[0]!="yes": return self.reply(400,b+"<p>Approval confirmation missing. Return to your mockup and press OK.</p>")
        origin=self.headers.get("Origin","")
        site=self.headers.get("Sec-Fetch-Site","")
        # no-referrer can cause a same-origin mobile POST to carry Origin: null.
        # Require the private, random, expiring approval key as well as the authenticated session.
        if site in ("cross-site","same-site") or (origin not in ("","null","https://merch-goblin.onrender.com")):
            return self.reply(403,b+"<p>Approval must come from Merch Goblin itself. Open the studio in Chrome.</p>")
        if len(key)!=43 or not re.fullmatch(r"[A-Za-z0-9_-]{43}",key):
            return self.reply(400,b+"<p>Approval key is invalid. Generate a new preview.</p>")
        with CREATE_LOCK:
            with UPLOAD_LOCK:
                prune_art()
                entry=APPROVAL_PLANS.get(key)
            if not entry: return self.reply(400,b+"<p>Approval session expired. Generate a fresh mockup.</p>")
            p=entry["plan"]; store=p["store"]
            retry="<form method=post action='/studio/approve-preview'><input type=hidden name=approval value='"+esc(key)+"'><input type=hidden name=approve value=yes><button type=submit>Check and finish approved product</button></form>"
            if entry.get("created"):
                return self.reply(200,b+"<p>Already created. Printful ID "+esc(entry["created"])+"</p><a href='/?store="+esc(store)+"'>Catalog</a>")
            task_data,err=pf("/mockup-generator/task?"+urllib.parse.urlencode({"task_key":entry["task"]}),store)
            if err or task_data.get("result",{}).get("status")!="completed": return self.reply(400,b+"<p>Mockup completion could not be verified. No product created.</p>"+retry)
            if not entry["file_id"]:
                if not entry["url"]: return self.reply(400,b+"<p>Missing original artwork.</p>")
                file_data,err=pf("/files",store,{"url":entry["url"],"visible":True})
                if err: return self.reply(502,b+"<p>Artwork save not confirmed: "+esc(err)+"</p>"+retry)
                entry["file_id"]=file_data.get("result",{}).get("id")
                if not entry["file_id"]: return self.reply(502,b+"<p>Printful did not return a file ID.</p>"+retry)
            file_data,err=pf("/files/"+str(entry["file_id"]),store)
            if err: return self.reply(502,b+"<p>Artwork verification failed: "+esc(err)+"</p>"+retry)
            file=file_data.get("result",{})
            if file.get("status")=="waiting": return self.reply(200,b+"<p>Printful is processing the saved artwork. No product has been created yet.</p>"+retry)
            if file.get("status")!="ok": return self.reply(400,b+"<p>Printful could not validate the saved artwork. No product was created.</p>")
            if p.get("replace_pid"): return self.apply_replacement(entry,retry,b)
            identity=str(file.get("hash") or entry["file_id"])
            vids=sorted(set(p.get("variants",[p["variant"]])))
            external="mg-"+hashlib.sha256((store+":"+identity+":"+",".join(map(str,vids))+":"+entry["placement"]).encode()).hexdigest()[:20]
            existing,err=pf("/store/products/@"+external,store)
            if not err:
                entry["created"]=existing.get("result",{}).get("sync_product",{}).get("id") or existing.get("result",{}).get("id") or "existing"
                return self.reply(200,b+"<p>This artwork and variant already exist. No duplicate created. Printful ID "+esc(entry["created"])+"</p><a href='/?store="+esc(store)+"'>Catalog</a>")
            if not err.startswith("Printful returned HTTP 404"): return self.reply(502,b+"<p>Store product creation access could not be verified: "+esc(err)+"</p><p>Artwork has been saved. Check your store integration before retrying. Direct product creation is supported for Manual orders / API stores.</p>"+retry)
            _,access_error=pf("/store/products?offset=0&limit=1",store)
            if access_error: return self.reply(400,b+"<p>Direct product endpoint unavailable: "+esc(access_error)+"</p><p>Saved artwork file "+esc(entry["file_id"])+". Your catalog remains unchanged. Check <a href='/connection'>store diagnostics</a>.</p>")
            spec={"id":int(entry["file_id"]),"type":entry["placement"]}
            if not p.get("composed"): spec["position"]=entry["position"]
            payload={"sync_product":{"name":p["name"],"external_id":external},"sync_variants":[{"variant_id":vid,"retail_price":p["price"],"files":[spec]} for vid in vids]}
            result,err=pf("/store/products",store,payload)
            if err: return self.reply(502,b+"<p>Creation not confirmed: "+esc(err)+"</p><p>Your artwork is saved as Printful file "+esc(entry["file_id"])+". Check your catalog before retrying. Direct creation is supported for Manual orders / API stores. For other integrations, create the listing in your ecommerce platform.</p>"+retry)
            pid=result.get("result",{}).get("id")
            if not pid: return self.reply(502,b+"<p>Printful did not return a product ID. Check your catalog before retrying.</p>"+retry)
            entry["created"]=pid
        return self.reply(200,b+"<h2>PRODUCT CREATED 👹</h2><p>"+esc(p["name"])+" · Printful product "+esc(pid)+" · Requested variants "+esc(len(vids))+" · Artwork file "+esc(entry["file_id"])+"</p><p>No order placed. Check final print placement and public listing status in Printful.</p><a class=button href='/?store="+esc(store)+"'>View catalog</a>")


    def expand_variants(self,q):
        def get(k,d=""): return q.get(k,[d])[0]
        store,pid=get("store"),get("product")
        b="<div class=nav><a href='/'>← Catalog</a></div><h2>Add sizes / colors</h2>"
        def fail(msg): return self.reply(400,b+"<p>"+esc(msg)+"</p>")
        if not store.isdigit() or store==SOURCE_STORE or not pid.isdigit(): return fail("Choose a product in your manufacturing store.")
        data,err=pf("/store/products/"+pid,store)
        if err: return fail(err)
        result=data.get("result",{})
        existing=result.get("sync_variants",[])
        if not existing: return fail("No existing variant to copy.")
        base=existing[0]
        catalog_id=base.get("variant_id")
        if not catalog_id: return fail("Existing variant has no Printful catalog ID.")
        data,err=pf("/products/variant/"+str(catalog_id))
        if err: return fail(err)
        target=data.get("result",{}).get("product",{}).get("id")
        if not target: return fail("Could not identify blank product.")
        base_files=[f for f in base.get("files",[]) if f.get("type") in ("default","front","back") and f.get("id") and f.get("status")=="ok"]
        other_files=[f for f in base.get("files",[]) if f.get("type") not in ("default","front","back","preview","mockup")]
        if other_files or len(base_files)!=1: return fail("Expansion supports one standard print file. Use Printful for complex products.")
        f=base_files[0]
        data,err=pf("/mockup-generator/printfiles/"+str(target),store)
        if err: return fail(err)
        info=data.get("result",{})
        maps={str(m["variant_id"]):m.get("placements",{}) for m in info.get("variant_printfiles",[])}
        placement=f["type"]
        def area(vid):
            m=maps.get(str(vid),{})
            return m.get(placement,m.get("front") if placement=="default" else None)
        base_area=area(catalog_id)
        if base_area is None: return fail("Cannot verify original print area.")
        data,err=pf("/products/"+str(target))
        if err: return fail(err)
        used={str(v.get("variant_id")) for v in existing}
        eligible=[v for v in data.get("result",{}).get("variants",[]) if str(v["id"]) not in used and v.get("in_stock") is not False and v.get("price") is not None and area(v["id"])==base_area]
        b+="<h3>"+esc(result.get("sync_product",{}).get("name"))+"</h3><p>Existing variants: "+esc(len(existing))+". Add compatible variants using the original saved artwork. Existing variants and prices will not change. Review each color in Printful before selling.</p>"
        if not eligible: return self.reply(200,b+"<p>No additional eligible variants found.</p>")
        if get("review")=="yes":
            ids=set(q.get("variant",[]))
            if get("all")=="yes": ids={str(v["id"]) for v in eligible}
            chosen=[v for v in eligible if str(v["id"]) in ids]
            if not chosen or len(chosen)!=len(ids) or len(chosen)>50: return fail("Select 1–50 available variants.")
            try:
                price=Decimal(get("price")).quantize(Decimal("0.01"))
                cost=max(Decimal(str(v["price"])) for v in chosen)
                if not price.is_finite() or price<cost or price<=0 or price>1000: raise ValueError()
            except Exception: return fail("Set a retail price at least equal to the highest selected blank cost.")
            spec={"id":int(f["id"]),"type":placement}
            if isinstance(f.get("position"),dict): spec["position"]=f["position"]
            plan={"store":store,"pid":pid,"base":str(base.get("id")),"file":spec,"variants":[int(v["id"]) for v in chosen],"price":str(price),"exp":int(time.time())+900}
            raw=base64.urlsafe_b64encode(json.dumps(plan,separators=(",",":")).encode()).decode()
            sig=hmac.new(PASSWORD.encode(),("expand:"+raw).encode(),hashlib.sha256).hexdigest()
            b+="<table><tr><th>New variant</th><th>Blank cost</th><th>Retail</th></tr>"
            for v in chosen: b+="<tr><td>"+esc(v["name"])+"</td><td>"+esc(v["price"])+"</td><td>"+esc(price)+"</td></tr>"
            b+="</table><p>Original placement is reused if returned by Printful; otherwise verify final placement manually. No new mockups generated here.</p><form method=post action='/expand'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><input type=hidden name=approve value=yes><button type=submit>OK — Add "+str(len(chosen))+" variants</button></form>"
            return self.reply(200,b)
        b+="<form method=get action='/expand'><input type=hidden name=store value='"+esc(store)+"'><input type=hidden name=product value='"+esc(pid)+"'><input type=hidden name=review value=yes><fieldset style='width:100%;min-width:0'><legend>Additional variants</legend><label style='display:block'><input type=checkbox name=all value=yes> All compatible variants (max 50)</label>"
        for v in eligible: b+="<label style='display:block;padding:10px'><input type=checkbox name=variant value='"+esc(v["id"])+"'> "+esc(v["name"])+" — "+esc(v["price"])+"</label>"
        b+="</fieldset><label>Retail price for new variants<br><input type=number name=price step=0.01 min=0.01 max=1000 required></label><button>Review additions</button></form>"
        return self.reply(200,b)
    def expand_submit(self):
        b="<h2>Variant expansion</h2>"
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=16000: raise ValueError()
            q=urllib.parse.parse_qs(self.rfile.read(n).decode())
            if q.get("approve",[""])[0]!="yes": raise ValueError()
            if self.headers.get("Sec-Fetch-Site","") in ("cross-site","same-site") or self.headers.get("Origin","") not in ("","null","https://merch-goblin.onrender.com"): raise ValueError()
            raw,sig=q["plan"][0].split(".",1)
            expected=hmac.new(PASSWORD.encode(),("expand:"+raw).encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            p=json.loads(base64.urlsafe_b64decode(raw))
            if p["exp"]<time.time() or p["store"]==SOURCE_STORE: raise ValueError()
        except Exception: return self.reply(400,b+"<p>Invalid or expired approval.</p>")
        store,pid=p["store"],p["pid"]
        link="/?"+urllib.parse.urlencode({"store":store,"product":pid})
        back="<a class=button href='"+esc(link)+"'>View product</a>"
        with CREATE_LOCK:
            data,err=pf("/store/products/"+pid,store)
            if err: return self.reply(502,b+"<p>"+esc(err)+"</p>"+back)
            existing=data.get("result",{}).get("sync_variants",[])
            base=next((v for v in existing if str(v.get("id"))==p["base"]),{})
            if not any(str(f.get("id"))==str(p["file"]["id"]) and f.get("type")==p["file"]["type"] for f in base.get("files",[])): return self.reply(400,b+"<p>Original variant artwork changed. Review again.</p>"+back)
            used={str(v.get("variant_id")) for v in existing}
            added=[]; skipped=[]
            for vid in p["variants"]:
                if str(vid) in used: skipped.append(vid); continue
                payload={"variant_id":vid,"retail_price":p["price"],"files":[p["file"]]}
                res,err=pf("/store/products/"+pid+"/variants",store,payload)
                if err: return self.reply(502,b+"<p>Added "+str(len(added))+" before an error. Remaining variants were not attempted: "+esc(err)+"</p><p>Review product before retrying. Existing variants were not deleted.</p>"+back)
                added.append(vid)
        return self.reply(200,b+"<h2>VARIANTS ADDED 👹</h2><p>"+str(len(added))+" added · "+str(len(skipped))+" already present. No order placed.</p>"+back)


    def replace_art(self,q):
        def get(k,d=""): return q.get(k,[d])[0]
        store,pid=get("store"),get("product")
        b="<h2>Replace artwork</h2>"
        def fail(msg): return self.reply(400,b+"<p>"+esc(msg)+"</p><a href='/'>Catalog</a>")
        if not store.isdigit() or store==SOURCE_STORE or not pid.isdigit(): return fail("Choose a product in your API store.")
        data,err=pf("/store/products/"+pid,store)
        if err: return fail(err)
        result=data.get("result",{})
        vs=result.get("sync_variants",[])
        if not vs: return fail("No variants found.")
        b+="<h3>"+esc(result.get("sync_product",{}).get("name"))+"</h3><p>Replace front artwork while keeping this product and its prices. There are "+str(len(vs))+" existing variants. Choose up to 8 at a time.</p>"
        ids=set(q.get("variant",[]))
        chosen=[v for v in vs if str(v["id"]) in ids]
        reviewing=get("review")=="yes"
        if not reviewing or not 1<=len(chosen)<=8 or len(chosen)!=len(ids):
            if reviewing:
                b+="<div class=notice>Received "+str(len(ids))+" selections; "+str(len(chosen))+" match this product. Choose 1–8 below, then continue. Nothing has been changed.</div>"
            # Preselect a valid first batch on initial load or after an empty/oversized submission.
            checked={str(v["id"]) for v in (chosen[:8] if chosen else vs[:8])}
            b+="<form method=get action='/replace-art' style='display:block'><input type=hidden name=store value='"+esc(store)+"'><input type=hidden name=product value='"+esc(pid)+"'><input type=hidden name=review value=yes><fieldset style='width:100%;min-width:0;border:1px solid #503760;border-radius:10px'><legend>Variants to update (max 8)</legend>"
            for v in vs:
                b+="<label style='display:flex;align-items:flex-start;gap:10px;padding:10px 4px;overflow-wrap:anywhere'><input style='flex:none;margin-top:4px' type=checkbox name=variant value='"+esc(v["id"])+"' "+("checked" if str(v["id"]) in checked else "")+"><span>"+esc(v.get("name"))+" · "+esc(v.get("retail_price"))+"</span></label>"
            b+="</fieldset><p>The first batch is preselected. Uncheck any you do not want. This step only opens the image upload; it does not update the product.</p><button type=submit>Continue to artwork upload</button></form>"
            return self.reply(200,b)
        rows=[]; targets=set(); placements=set()
        for v in chosen:
            files=[f for f in v.get("files",[]) if f.get("type") not in ("preview","mockup")]
            if len(files)!=1 or files[0].get("type") not in ("default","front") or not files[0].get("id") or files[0].get("options"): return fail("This tool supports one standard front print file. Complex print setups must be edited in Printful.")
            f=files[0]
            vid=int(v["variant_id"])
            d,e=pf("/products/variant/"+str(vid))
            if e: return fail(e)
            target=d.get("result",{}).get("product",{}).get("id")
            if not target: return fail("Blank product ID unavailable.")
            targets.add(int(target)); placements.add(f["type"])
            rows.append({"id":int(v["id"]),"vid":vid,"old_file":int(f["id"]),"type":f["type"]})
        if len(targets)!=1 or len(placements)!=1: return fail("Choose variants of the same blank product and print placement.")
        plan={"target":next(iter(targets)),"store":store,"source_store":store,"art":"upload","variant":rows[0]["vid"],"variants":[x["vid"] for x in rows],"placement":next(iter(placements)),"name":result.get("sync_product",{}).get("name","Product"),"price":"","replace_pid":pid,"replace_variants":rows,"exp":int(time.time())+1800}
        raw=base64.urlsafe_b64encode(json.dumps(plan,separators=(",",":")).encode()).decode()
        sig=hmac.new(PASSWORD.encode(),("merch-plan:"+raw).encode(),hashlib.sha256).hexdigest()
        b+="<p>Selected "+str(len(rows))+" variants. Upload the replacement transparent PNG, then review its mockups before approving the change.</p><form method=post action='/studio/mockup-upload' enctype='multipart/form-data'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><input type=file name=image accept='image/png' required><label><input type=checkbox name=consent value=yes required> Allow Printful to fetch this image via a temporary unguessable link (up to 30 minutes).</label><button>Preview replacement artwork</button></form>"
        b+="<form method=post action='/studio/editor'><input type=hidden name=plan value='"+esc(raw+"."+sig)+"'><button>Edit size / placement instead</button></form>"
        return self.reply(200,b)
    def apply_replacement(self,entry,retry,b):
        p=entry["plan"]; store=p["store"]; pid=p["replace_pid"]
        back="<a class=button href='/?"+esc(urllib.parse.urlencode({"store":store,"product":pid}))+"'>View updated product</a>"
        if store==SOURCE_STORE: return self.reply(403,b+"<p>Source store is read-only.</p>")
        data,err=pf("/store/products/"+pid,store)
        if err: return self.reply(502,b+"<p>"+esc(err)+"</p>"+retry)
        current={str(v["id"]):v for v in data.get("result",{}).get("sync_variants",[])}
        new_id=int(entry["file_id"])
        todo=[]; already=[]
        for row in p["replace_variants"]:
            v=current.get(str(row["id"]),{})
            files=[f for f in v.get("files",[]) if f.get("type") not in ("preview","mockup")]
            if len(files)!=1 or files[0].get("type")!=row["type"] or int(v.get("variant_id") or 0)!=row["vid"] or files[0].get("options"):
                return self.reply(409,b+"<p>A selected variant changed. Review the product again before updating.</p>"+back)
            fid=int(files[0].get("id") or 0)
            if fid==new_id: already.append(row["id"]); continue
            if fid!=row["old_file"]: return self.reply(409,b+"<p>Artwork changed since review. No further variants were modified by this request.</p>"+back)
            todo.append(row)
        updated=[]
        for row in todo:
            spec={"id":new_id,"type":row["type"]}
            if not p.get("composed"): spec["position"]=entry["position"]
            _,err=pf("/store/variants/"+str(row["id"]),store,{"files":[spec]},method="PUT")
            if err: return self.reply(502,b+"<p>Updated "+str(len(updated))+" before an error: "+esc(err)+"</p><p>Check the product; retry skips variants already updated.</p>"+retry+back)
            updated.append(row["id"])
        data,err=pf("/store/products/"+pid,store)
        if err: return self.reply(502,b+"<p>Updates submitted, but final verification failed: "+esc(err)+"</p>"+retry+back)
        now={str(v["id"]):v for v in data.get("result",{}).get("sync_variants",[])}
        verified=sum(any(str(f.get("id"))==str(new_id) and f.get("type")==row["type"] for f in now.get(str(row["id"]),{}).get("files",[])) for row in p["replace_variants"])
        if verified!=len(p["replace_variants"]): return self.reply(502,b+"<p>Verified "+str(verified)+" of "+str(len(p["replace_variants"]))+" variants. Review before retrying.</p>"+retry+back)
        return self.reply(200,b+"<h2>ARTWORK REPLACED 👹</h2><p>Product "+esc(pid)+" · "+str(verified)+" variants verified · Printful file "+esc(new_id)+". Existing product ID and retail prices retained. Confirm final placement and refresh listing mockups in Printful.</p>"+back)

    def log_message(self, format, *args): pass
ThreadingHTTPServer(("0.0.0.0",int(os.getenv("PORT","10000"))),Handler).serve_forever()
