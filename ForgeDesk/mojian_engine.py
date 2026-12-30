# -*- coding: utf-8 -*-
import re,math
import base64,csv,io,json,os,random,threading,queue,time,uuid,sys,traceback
from pathlib import Path
import urllib.request as url
from urllib.error import HTTPError


from PIL import Image, ImageOps
from PIL.PngImagePlugin import PngInfo
ASSETS=Path(__file__).resolve().parent
FROZEN=getattr(sys,'frozen',False)
HOME=Path(sys.executable).parent if FROZEN else ASSETS
if FROZEN and not (HOME/'poses.csv').exists():
 import shutil
 shutil.copyfile(ASSETS/'poses.csv',HOME/'poses.csv')
CFG=HOME/'settings.json'
ROOT=Path(os.environ.get('FORGE_HOME',str(HOME.parent.parent if HOME.parent.name=="extensions" else HOME.parent)))
DEFAULT=dict(keep_original=True,forge=str(ROOT),actors='',scenes='',angles='',shuffle='',delay='0',subdir='',rotation='每组随机',seedmode='按主界面',port='7860',csv=str(ROOT/'styles.csv'),out=str(ROOT/'outputs'/'ForgeDesk'),fixed=[],pool=[],group='全部姿势',mode='分类随机',prompt='',negative='',amount='2',seed='-1',width='832',height='1000',steps='15',cfg='3.6',sampler='Euler a',scheduler='Karras',factor='1.5',up='Anime6B',refine=False,noise='0.30',hrsteps='7',hrcfg='4.5')
class LocalOnly(url.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
def call(port,path,payload=None):
 if not 1<=int(port)<=65535:raise ValueError('端口应为 1–65535')
 req=url.Request(f'http://127.0.0.1:{int(port)}/sdapi/v1/'+path,None if payload is None else json.dumps(payload).encode(),{'Content-Type':'application/json'})
 try:
  with url.build_opener(url.ProxyHandler({}),LocalOnly()).open(req,timeout=900 if payload else 12) as r:return json.load(r)
 except HTTPError as e:raise RuntimeError(f'{path} HTTP {e.code} '+e.read(500).decode(errors='replace')) from None
def readstyles(p):
 p=Path(p); result={}
 for f in [p]+([p.with_name('styles_integrated.csv'),HOME/'poses.csv'] if p.name=='styles.csv' else []):
  if not f.exists() and (f!=p or p.name=='styles.csv'):continue
  with f.open(encoding='utf-8-sig',newline='') as h:
   reader=csv.DictReader(h)
   if not {'name','prompt'}<=set(reader.fieldnames or []):raise ValueError('CSV 需要 name,prompt,negative_prompt 三列')
   for row in reader:
    name=(row.get('name') or '').strip()
    pair=tuple((row.get(k) or '').strip() for k in ['prompt','negative_prompt'])
    if name and any(pair):result.setdefault(name,pair)
 return result
def merge(base,style):
 if '{prompt}' in style:return style.replace('{prompt}',base)
 return ', '.join(x.strip(' ,') for x in (base,style) if x.strip(' ,'))
def compose(cfg,styles,chosen):
 p,n=cfg['prompt'],cfg['negative']
 names=cfg['fixed']+([chosen] if chosen else [])
 for name in names:
  if name not in styles:raise ValueError('方案已不存在，请移除：'+name)
  a,b=styles[name];p=merge(p,a);n=merge(n,b)
 return p,n,names
def plan(c,s,count,rng=random):
 mode=c['mode']
 if mode=='仅固定':return [None]*count
 if mode=='分类随机':
  prefix='姿势｜'+('' if c['group']=='全部姿势' else c['group']+'·')
  pool=[k for k in s if k.startswith(prefix) and k not in c['fixed']]
 else:pool=[k for k in c['pool'] if k not in c['fixed']]
 if not pool:raise ValueError('没有可用方案，请切换分类、加入自选池或使用仅固定模式')
 result=[]
 while len(result)<count:
  items=pool.copy()
  if mode!='自选顺序':
   rng.shuffle(items)
   if result and len(items)>1 and result[-1]==items[0]:items.reverse()
  result+=items
 return result[:count]
def build(c,s):
 count=int(c['amount'])
 if not 1<=count<=400:raise ValueError('张数请填 1 到 400')
 rng=random.Random(int(c['shuffle']) if c['shuffle'].strip() else None)
 seed=int(c['seed'])
 if not -1<=seed<=4294967295:raise ValueError('种子范围有误')
 if seed==-1 and c['seedmode']!='按主界面':seed=rng.randrange(2**32)
 groups=[[t.strip() for t in c[key].splitlines() if t.strip()] or [''] for key in ('actors','scenes','angles')]
 jobs=[]
 for i,k in enumerate(plan(c,s,count,rng)):
  p,n,names=compose(c,s,k)
  for j,g in enumerate(groups):
   v=rng.choice(g) if c['rotation']=='每组随机' else g[(i//(math.prod(map(len,groups[j+1:])) if c['rotation']=='组合遍历' else 1))%len(g)]
   if v.startswith('@'):
    key=v[1:].strip()
    if key not in s:raise ValueError('词组引用不存在：'+key)
    if key not in names:
     a,b=s[key];p=merge(p,a);n=merge(n,b);names.append(key)
   elif v:p=merge(p,v)
  def pick(t):return re.sub(r'\{([^{}]*\|[^{}]*)\}',lambda m:rng.choice(m[1].split('|')).strip(),t)
  jobs.append((pick(p),pick(n),names,(seed+i)%2**32 if c['seedmode']=='逐张递增' else seed))
 return jobs

def decode(b):
 raw=base64.b64decode(b.split(',')[-1]);im=Image.open(io.BytesIO(raw));im.load();return im
def encode(im):
 b=io.BytesIO();im.save(b,'PNG');return base64.b64encode(b.getvalue()).decode()
def save(im,path,meta):
 info=PngInfo()
 for k,v in meta.items():
  if isinstance(v,str):info.add_text(k,v)
 tmp=path.with_suffix('.part')
 im.save(tmp,format='PNG',pnginfo=info);tmp.replace(path)
def scale(im,c,log):
 f=float(c['factor']);size=tuple(round(z*f) for z in im.size)
 if max(size)>8192 or size[0]*size[1]>24000000:raise ValueError('目标尺寸过大，请降低倍率')
 name=c['up']
 if name!='本机 Lanczos':
  try:
   import tempfile,subprocess
   log('本地分块放大 · '+name)
   model=Path(c['forge'])/('models/ESRGAN/4x-UltraSharp.pth' if name=='4x-UltraSharp' else 'models/RealESRGAN/RealESRGAN_x4plus_anime_6B.pth')
   with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'source.png';dst=Path(tmp)/'up.png'
    im.save(src)
    if FROZEN:
     import ctypes
     if not (Path(c['forge'])/'python/python.exe').exists():raise RuntimeError('请选择包含 python/python.exe 的 Forge 目录')
     ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:proc=subprocess.run([str(Path(c['forge'])/'python/python.exe') if (Path(c['forge'])/'python/python.exe').exists() else sys.executable,'-B',str(ASSETS/'upscale.py'),str(src),str(dst),str(model),str(f)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=600)
    finally:
     if FROZEN:ctypes.windll.kernel32.SetDllDirectoryW(str(ASSETS))
    if proc.returncode:raise RuntimeError(proc.stderr.decode(errors='replace')[-230:])
    with Image.open(dst) as result:large=result.copy()
   if large.size!=size:raise ValueError(f'返回尺寸异常 {large.size}')
   return large,name
  except Exception as e:log('AI 放大未成功，改用本机 Lanczos 插值：'+str(e)[:240])
 return im.resize(size,Image.Resampling.LANCZOS),'Lanczos'
def run(c,s,paths,stop,emit):
 log=lambda t:emit('log',t)
 sub=c['subdir'].strip()
 if sub and (sub in ['.','..'] or any(z in sub for z in '/\\:*?"<>|')):raise ValueError('子目录只填单个名称')
 folder=Path(c['out'])/time.strftime('%Y-%m-%d')/sub;folder.mkdir(parents=True,exist_ok=True)
 delay=float(c['delay'])
 if not 0<=delay<=3600:raise ValueError('间隔应在 0 到 3600 秒之间')
 gen=not paths;port=c['port'];factor=float(c['factor'])
 if not 1<=factor<=4:raise ValueError('倍率范围为 1 到 4')
 if not gen and factor<=1:raise ValueError('请先选择大于 1 的放大倍率')
 if gen:
  if not c['prompt'].strip() and not c['fixed'] and c['mode']=='仅固定':raise ValueError('请先选择方案或填写固定提示词')
  count=int(c['amount']);seed=int(c['seed']);w,h=int(c['width']),int(c['height'])
  if not (1<=count<=400 and -1<=seed<=4294967295 and 256<=min(w,h) and max(w,h)<=2048 and w%8==h%8==0):raise ValueError('张数 1–400；种子 -1 或 32 位非负整数；宽高 256–2048 且为 8 的倍数')
  if not(1<=int(c['steps'])<=100 and 0<float(c['cfg'])<=30):raise ValueError('检查步数与 CFG')
  if c['refine'] and not(0<float(c['noise'])<=1 and 1<=int(c['hrsteps'])<=80 and 0<float(c['hrcfg'])<=30):raise ValueError('检查高清参数')
  jobs=c.get('_jobs') or build(c,s)
  if any(not p for p,n,ns,seed0 in jobs):raise ValueError('请填写固定提示词或选择正向方案')
  log('当前模型 · '+str(call(port,'options').get('sd_model_checkpoint')))
 else:jobs=paths
 for i,job in enumerate(jobs,1):
  if stop.is_set() or (i>1 and stop.wait(delay)):break
  stem=time.strftime('%H%M%S')+'_'+uuid.uuid4().hex[:7]
  log(f'[{i}/{len(jobs)}] '+(' + '.join(job[2]) if gen else Path(job).name))
  def output(im,suffix):
   path=folder/(stem+suffix+'.png');save(im,path,meta);emit('image',str(path));log(f'已保存 {im.width}×{im.height} · {path.name}')
  if gen:
   p,n,names,seed=job
   args=dict(prompt=p,negative_prompt=n,seed=seed,width=w,height=h,steps=int(c['steps']),cfg_scale=float(c['cfg']),sampler_name=c['sampler'],scheduler=c['scheduler'],batch_size=1,n_iter=1,save_images=False,do_not_save_samples=True,do_not_save_grid=True)
   r=call(port,'txt2img',dict(args,enable_hr=False))
   im=decode(r['images'][0]);detail=json.loads(r.get('info') or '{}')
   actual=detail.get('seed',seed)
   meta={'parameters':(detail.get('infotexts') or [im.info.get('parameters',p)])[0],'ForgeDesk':json.dumps(dict(styles=names,seed=actual,prompt=p,negative=n),ensure_ascii=False)}
   deferred=factor>1 and not c.get('keep_original',True)
   if not deferred:output(im,'_原图')
  else:
   with Image.open(job) as src:
    meta={'parameters':src.info.get('parameters',''),'source':Path(job).name}
    im=ImageOps.exif_transpose(src).convert('RGB')
  if factor<=1 or stop.is_set():
   if gen and deferred:output(im,'_原图')
   continue
  try:
   big,method=scale(im,c,log)
   if gen and deferred and method=='Lanczos' and c['up']!='本机 Lanczos':
    output(im,'_原图')
    deferred=False
   meta['upscale']=f'{method} x{factor}'
   output(big,'_'+method+'_'+str(factor)+'x')
  except Exception:
   if gen and deferred:
    meta.pop('upscale',None)
    output(im,'_原图')
   raise
  if gen and c['refine'] and not stop.is_set():
   try:
    log('低降噪二次细化')
    args.update(init_images=[encode(big)],seed=actual,width=big.width//8*8,height=big.height//8*8,steps=int(c['hrsteps']),cfg_scale=float(c['hrcfg']),denoising_strength=float(c['noise']),resize_mode=0)
    r=call(port,'img2img',args);im2=decode(r['images'][0])
    meta['parameters']=(json.loads(r.get('info') or '{}').get('infotexts') or [p])[0]
    output(im2,'_细化')
   except Exception as e:log('细化失败，原图和放大图均已保留：'+str(e)[:200])
 log('已停止' if stop.is_set() else '本轮完成')

BG='#0c121c';PANEL='#16202c';FIELD='#0e1722';TEXT='#e7edf6';MINT='#81e0c4'
SAMPLERS=['DPM++ 2M', 'DPM++ SDE', 'DPM++ 2M SDE', 'DPM++ 2M SDE Heun', 'DPM++ 2S a', 'DPM++ 3M SDE', 'Euler a', 'Euler', 'LMS', 'Heun', 'DPM2', 'DPM2 a', 'DPM fast', 'DPM adaptive', 'Restart', 'HeunPP2', 'IPNDM', 'IPNDM_V', 'DEIS', 'DDIM', 'DDIM CFG++', 'PLMS', 'UniPC', 'LCM', 'DDPM']
SCHEDULES=['Automatic', 'Uniform', 'Karras', 'Exponential', 'Polyexponential', 'SGM Uniform', 'KL Optimal', 'Align Your Steps', 'Simple', 'Normal', 'DDIM', 'Beta', 'Turbo', 'Align Your Steps GITS', 'Align Your Steps 11', 'Align Your Steps 32']
