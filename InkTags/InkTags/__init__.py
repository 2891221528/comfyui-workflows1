import os,asyncio,io,json,re,ipaddress
from pathlib import Path
from aiohttp import web
from PIL import Image
from server import PromptServer

WEB_DIRECTORY="./web"
NODE_CLASS_MAPPINGS={}
root=Path(os.environ["INKTAGS_FORGE_ROOT"]) if os.environ.get("INKTAGS_FORGE_ROOT") else None
routes=PromptServer.instance.routes
files={}
def local(req):
    if not ipaddress.ip_address(req.remote).is_loopback or req.url.host not in ('127.0.0.1','localhost','::1'):
        raise web.HTTPForbidden()
    if req.headers.get('Sec-Fetch-Site','same-origin')!='same-origin':
        raise web.HTTPForbidden()

@routes.get('/inktags/tags')
async def tags(req):
    return web.Response(body=Path(__file__).with_name('tags.gz').read_bytes(),content_type='application/json',headers={'Content-Encoding':'gzip'})

def scan():
    if root is None or not root.is_dir():return []
    import hashlib
    result=[]
    fav=root/'extensions/sd-webui-prompt-all-in-one/storage/favorite.txt2img.json'
    if fav.exists():
        for row in json.loads(fav.read_text('utf-8-sig')):
            if isinstance(row.get('prompt'),str):
                result.append(['收藏',str(row.get('name') or 'Forge 收藏'),row['prompt'],'',''])
    for kind,base,pattern in [('出图',root/'outputs','*.png'),('模型',root/'models','*.jpeg')]:
        for p in sorted(base.rglob(pattern),reverse=True):
            try:
                if not p.resolve().is_relative_to(base.resolve()):continue
                neg=''
                if kind=='出图':
                    with Image.open(p) as im:data=im.info.get('parameters','')
                    pos,_,neg=re.split(r'\nSteps: ',data,1)[0].partition('\nNegative prompt: ')
                else:
                    info=p.with_suffix('.safetensors.weilin-info.json')
                    words=json.loads(info.read_text('utf-8-sig')).get('trainedWords') if info.exists() else []
                    pos=', '.join(map(str,words)) if isinstance(words,list) else str(words or '')
                k=hashlib.sha256(str(p).encode()).hexdigest()[:24]
                files[k]=p
                result.append([kind,p.stem,pos,neg,k])
            except (OSError,ValueError,TypeError):continue
    return result

@routes.get('/inktags/library')
async def library(req):
    local(req)
    return web.json_response(await asyncio.to_thread(scan),headers={'Cache-Control':'no-store'})

def thumb(k):
    with Image.open(files[k]) as im:
        im.thumbnail((360,360))
        b=io.BytesIO()
        im.convert('RGB').save(b,'JPEG',quality=84)
        return b.getvalue()

@routes.get('/inktags/image/{key}')
async def image(req):
    local(req)
    k=req.match_info['key']
    if k not in files:raise web.HTTPNotFound()
    return web.Response(body=await asyncio.to_thread(thumb,k),content_type='image/jpeg',headers={'Cache-Control':'private, max-age=600'})
