#!/usr/bin/env python3
"""Real Tech Fix Lab video hub. Standard library only.
  python build.py build <base_url>   read new videos from the channel feed, write ./site
  python build.py ping  <base_url>   tell IndexNow engines which pages changed (run after deploy)"""
import sys,os,json,re,html,hashlib,time,shutil,datetime,urllib.request,urllib.error,xml.etree.ElementTree as ET
from urllib.parse import urlparse
C=json.load(open('config.json',encoding='utf-8')); E=html.escape; TODAY=datetime.date.today().isoformat()
def load(p,d): return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else d
def save(p,o): json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
def slugify(t): return re.sub(r'[^a-z0-9]+','-',t.lower().replace('%',' percent')).strip('-')[:70].strip('-') or 'video'
def get(url): return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read()
def from_rss():
    url=os.environ.get('FEED_URL') or 'https://www.youtube.com/feeds/videos.xml?channel_id='+C['channel_id']; n={'a':'http://www.w3.org/2005/Atom','y':'http://www.youtube.com/xml/schemas/2015','m':'http://search.yahoo.com/mrss/'}
    for i in range(3):
        try: r=ET.fromstring(get(url)); return [(e.findtext('y:videoId',namespaces=n),e.findtext('a:title',namespaces=n),e.findtext('m:group/m:description',namespaces=n),e.findtext('a:published',namespaces=n)) for e in r.findall('a:entry',n)]
        except Exception as x: print(f'RSS try {i+1}: {x}'); time.sleep(0 if os.environ.get('FEED_URL') else 10)
def from_api():
    key=os.environ.get('YT_API_KEY','').strip()
    if not key: print('No YT_API_KEY secret set, so the official API was not tried.'); return
    try: d=json.loads(get((os.environ.get('API_URL') or 'https://www.googleapis.com/youtube/v3/playlistItems')+'?part=snippet,contentDetails,status&maxResults=50&playlistId=UU'+C['channel_id'][2:]+'&key='+key))
    except urllib.error.HTTPError as x: print('YouTube API answered',x.code); return
    except Exception as x: print('YouTube API failed:',type(x).__name__); return
    return [(i['contentDetails']['videoId'],i['snippet']['title'],i['snippet'].get('description',''),i['contentDetails'].get('videoPublishedAt')) for i in d.get('items',[]) if i.get('status',{}).get('privacyStatus')=='public']
def merge(vs):
    r=from_rss()
    if r is None: r=from_api()
    if r is None: print('::warning::Could not read the channel today. The site keeps its current videos.'); return vs
    if len(r)<15: seen={x[0] for x in r}; vs=[v for v in vs if v.get('section')!='other' or v['id'] in seen]   # hidden on YouTube: drop the page too
    by={v['id']:v for v in vs}; slugs={v['slug'] for v in vs}
    for i,t,d,p in r:
        t,d=(t or '').strip(),(d or '').strip()
        if not i or not t or not p or i in C['exclude_ids']: continue
        if i in by: by[i].update(title=t,published=p); continue
        if i in C.get('include',{}): vs.append({'id':i,'title':t,'published':p,**C['include'][i]}); print('New video:',t); continue
        if not re.search(C['only_if_title_matches'],t,re.I): print('Skipped, off topic:',t); continue
        paras=[x.strip() for x in re.split(r'\n\s*\n',d) if x.strip() and not x.strip().startswith('#')]
        if not paras: print('Skipped, no description yet:',t); continue
        s=slugify(t); s=s if s not in slugs else s+'-'+i.lower().replace('_','-'); slugs.add(s)
        vs.append({'id':i,'title':t,'published':p,'slug':s,'summary':re.sub(r'\s+',' ',paras[0])[:300],'text':paras[1:8]}); print('New video:',t)
    return vs
CSS="""*{box-sizing:border-box}body{margin:0;font:18px/1.6 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#14202e;background:#f4f7fa}a{color:#0b5fae}
header{background:#07101c;color:#fff}header div,main,footer{max-width:860px;margin:auto;padding:20px}header a{color:#fff;text-decoration:none;font-weight:800;font-size:21px}header span{display:block;color:#9fc4e6;font-size:15px}
h1{font-size:clamp(26px,5vw,38px);line-height:1.2;margin:12px 0;text-wrap:balance}h2{font-size:22px;margin:32px 0 8px}.p{aspect-ratio:16/9;width:100%;border:0;border-radius:12px;background:#000;display:block}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:22px;padding:0;list-style:none}.g img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px;display:block}.g a{font-weight:700;color:#14202e;text-decoration:none;display:block;line-height:1.35}.g a:hover{text-decoration:underline}.g img+b{display:block;margin-top:8px}
li{margin:8px 0}.b{display:inline-block;background:#0b5fae;color:#fff;padding:11px 18px;border-radius:8px;text-decoration:none;font-weight:700}footer,time{color:#52606d;font-size:15px}p{overflow-wrap:anywhere}"""
def page(title,desc,url,body,head='',lang='en-AU'):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{E(url)}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{E(url)}">{head}<link rel="alternate" type="application/rss+xml" href="{BASE}/feed.xml"><style>{CSS}</style></head><body><header><div><a href="{BASE}/">{E(C['channel_name'])}</a><span>{E(C['tagline'])}</span></div></header><main>{body}</main><footer><p>Independent channel, not affiliated with BYD. <a href="{C['channel_url']}">Watch on YouTube</a></p></footer></body></html>"""
thumb=lambda i:f'https://i.ytimg.com/vi/{i}/hqdefault.jpg'
def card(v): return f'<li><a href="{BASE}/{v["slug"]}/"><img loading="lazy" src="{thumb(v["id"])}" alt=""><b>{E(v["title"])}</b></a></li>'
def build():
    vs=merge(load('videos.json',[])); vs.sort(key=lambda v:v['published'],reverse=True); save('videos.json',vs); st=load('state.json',{}); new={}; changed=[]
    shutil.rmtree('site',ignore_errors=True); os.makedirs('site'); out={}
    for v in vs:
        u=f'{BASE}/{v["slug"]}/'; emb=f'https://www.youtube.com/embed/{v["id"]}'
        ld={'@context':'https://schema.org','@type':'VideoObject','name':v['title'],'description':v['summary'],'thumbnailUrl':[thumb(v['id'])],'uploadDate':v['published'],'embedUrl':emb,'url':u,'publisher':{'@type':'Organization','name':C['channel_name'],'url':C['channel_url']}}
        if v.get('seconds'): ld['duration']=f"PT{v['seconds']//60}M{v['seconds']%60}S"
        how='<h2>The short version</h2><ol>'+''.join(f'<li>{E(x)}</li>' for x in v['guide'])+'</ol>' if v.get('guide') else ''.join(f'<p>{E(x)}</p>'.replace('\n','<br>') for x in v.get('text',[]))
        more=''.join(card(o) for o in vs if o is not v and o.get('section')==v.get('section')); mh='More videos' if v.get('section') else 'More fixes'
        body=f'<h1>{E(v["title"])}</h1><iframe class="p" src="{emb}" title="{E(v["title"])}" allow="encrypted-media; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe><p>{E(v["summary"])}</p>{how}<p><a class="b" href="https://www.youtube.com/watch?v={v["id"]}">Watch on YouTube</a></p><p><time datetime="{E(v["published"])}">Published {E(v["published"][:10])}</time></p>'+(f'<h2>{mh}</h2><ul class="g">{more}</ul>' if more else '')
        out[u]=(f'site/{v["slug"]}/index.html',page(f'{v["title"]} | {C["channel_name"]}',v['summary'],u,body,f'<meta property="og:type" content="video.other"><meta property="og:image" content="{thumb(v["id"])}"><script type="application/ld+json">{json.dumps(ld,ensure_ascii=False).replace("<","\\u003c")}</script>',v.get('lang','en-AU')),json.dumps([v['title'],v['summary'],v.get('guide'),v.get('text')]))
    oth=''.join(card(v) for v in vs if v.get('section'))
    out[BASE+'/']=('site/index.html',page(f'{C["channel_name"]}: BYD Sealion 7 and EV fixes','Short, checked how-to videos for the BYD Sealion 7 and everyday EV charging in Australia.',BASE+'/',f'<h1>BYD Sealion 7 and EV fixes</h1><p>Short, checked how-to videos for Australian owners.</p><ul class="g">{"".join(card(v) for v in vs if not v.get("section"))}</ul>'+(f'<h2>Other videos</h2><ul class="g">{oth}</ul>' if oth else ''),f'<meta name="google-site-verification" content="{E(C["google_site_verification"])}">' if C.get('google_site_verification') else ''),json.dumps([v['title'] for v in vs]))
    for u,(p,h,sig) in out.items():
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8').write(h); k=hashlib.sha256(sig.encode()).hexdigest()[:16]; o=st.get(u)
        if o and o['hash']==k: new[u]=o
        else: new[u]={'hash':k,'lastmod':TODAY,'pinged':False}
        changed+= [u] if not new[u]['pinged'] else []
    vu={f'{BASE}/{v["slug"]}/':v for v in vs}
    sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
    for u,s in new.items():
        v=vu.get(u); sm+=f'<url><loc>{E(u)}</loc><lastmod>{s["lastmod"]}</lastmod>'+(f'<video:video><video:thumbnail_loc>{thumb(v["id"])}</video:thumbnail_loc><video:title>{E(v["title"])}</video:title><video:description>{E(v["summary"])}</video:description><video:player_loc>https://www.youtube.com/embed/{v["id"]}</video:player_loc><video:publication_date>{v["published"]}</video:publication_date></video:video>' if v else '')+'</url>\n'
    open('site/sitemap.xml','w',encoding='utf-8').write(sm+'</urlset>\n'); open('site/robots.txt','w').write(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n'); open(f'site/{C["indexnow_key"]}.txt','w').write(C['indexnow_key'])
    items=''.join(f'<item><title>{E(v["title"])}</title><link>{BASE}/{v["slug"]}/</link><guid>{BASE}/{v["slug"]}/</guid><description>{E(v["summary"])}</description></item>' for v in vs)
    open('site/feed.xml','w',encoding='utf-8').write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{E(C["channel_name"])}</title><link>{BASE}/</link><description>{E(C["tagline"])}</description>{items}</channel></rss>')
    save('state.json',new); print(f'{len(vs)} videos, {len(changed)} pages waiting to be announced')
def ping():
    st=load('state.json',{}); urls=[u for u,s in st.items() if not s['pinged'] and u.startswith(BASE)]
    if not urls: print('Nothing changed, nothing sent.'); return
    data=json.dumps({'host':urlparse(BASE).netloc,'key':C['indexnow_key'],'keyLocation':f'{BASE}/{C["indexnow_key"]}.txt','urlList':urls}).encode()
    try: code=urllib.request.urlopen(urllib.request.Request(C['indexnow_endpoint'],data,{'Content-Type':'application/json; charset=utf-8'}),timeout=30).status
    except urllib.error.HTTPError as e: code=e.code
    except Exception as e: print('IndexNow unreachable, will retry next run:',e); return
    print('IndexNow answered',code,'for',len(urls),'pages')
    if code in(200,202):
        for u in urls: st[u]['pinged']=True
        save('state.json',st)
if __name__=='__main__':
    if len(sys.argv)<3 or sys.argv[1] not in('build','ping'): sys.exit(__doc__)
    BASE=sys.argv[2].rstrip('/'); {'build':build,'ping':ping}[sys.argv[1]]()
