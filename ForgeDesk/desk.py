# -*- coding: utf-8 -*-
import re,math
import base64,csv,io,json,os,random,threading,queue,time,uuid,sys,traceback
from pathlib import Path
import urllib.request as url
from urllib.error import HTTPError
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import Image, ImageTk,ImageOps
from PIL.PngImagePlugin import PngInfo
HOME=Path(__file__).resolve().parent
CFG=HOME/'settings.json'
ROOT=Path(os.environ.get('FORGE_HOME',str(HOME.parent)))
DEFAULT=dict(forge=str(ROOT),actors='',scenes='',angles='',shuffle='',delay='0',subdir='',rotation='每组随机',seedmode='按主界面',port='7860',csv=str(ROOT/'styles.csv'),out=str(ROOT/'outputs'/'ForgeDesk'),fixed=[],pool=[],group='全部姿势',mode='分类随机',prompt='',negative='',amount='2',seed='-1',width='832',height='1000',steps='15',cfg='3.6',sampler='Euler a',scheduler='Karras',factor='1.5',up='Anime6B',refine=False,noise='0.30',hrsteps='7',hrcfg='4.5')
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
    proc=subprocess.run([str(Path(c['forge'])/'python/python.exe'),'-B',str(HOME/'upscale.py'),str(src),str(dst),str(model),str(f)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=600)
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
   output(im,'_原图')
  else:
   with Image.open(job) as src:
    meta={'parameters':src.info.get('parameters',''),'source':Path(job).name}
    im=ImageOps.exif_transpose(src).convert('RGB')
  if factor<=1 or stop.is_set():continue
  big,method=scale(im,c,log)
  meta['upscale']=f'{method} x{factor}'
  output(big,'_'+method+'_'+str(factor)+'x')
  if gen and c['refine'] and not stop.is_set():
   try:
    log('低降噪二次细化')
    args.update(init_images=[encode(big)],seed=actual,width=big.width//8*8,height=big.height//8*8,steps=int(c['hrsteps']),cfg_scale=float(c['hrcfg']),denoising_strength=float(c['noise']),resize_mode=0)
    r=call(port,'img2img',args);im2=decode(r['images'][0])
    meta['parameters']=(json.loads(r.get('info') or '{}').get('infotexts') or [p])[0]
    output(im2,'_细化')
   except Exception as e:log('细化失败，原图和放大图均已保留：'+str(e)[:200])
 log('已停止' if stop.is_set() else '本轮完成')

BG='#101622';PANEL='#192334';FIELD='#101a2a';TEXT='#e7edf6';MINT='#81e0c4'
class Desk:
 def __init__(self,root):
  global ROOT
  self.root=root
  try:
   import ctypes
   ctypes.windll.shcore.SetProcessDpiAwareness(1)
  except Exception:pass
  root.tk.call('tk','scaling',min(1.35,float(root.tk.call('tk','scaling'))))
  root.title('墨笺  /  Forge 自动出图');root.configure(bg=BG)
  root.geometry(f'{min(1120,root.winfo_screenwidth()-24)}x{min(760,root.winfo_screenheight()-76)}');root.minsize(930,620)
  root.option_add('*Font',('Microsoft YaHei UI',10))
  st=ttk.Style();st.theme_use('clam')
  st.configure('TCombobox',fieldbackground=FIELD,background='#32435a',foreground=TEXT,arrowcolor=MINT,borderwidth=0,padding=4)
  st.map('TCombobox',fieldbackground=[('readonly',FIELD)],foreground=[('readonly',TEXT)])
  self.ev=queue.Queue();self.stop=threading.Event();self.busy=False;self.s={}
  c=DEFAULT.copy()
  try:c.update(json.loads(CFG.read_text('utf8')))
  except (ValueError,OSError):pass
  ROOT=Path(c['forge']);self.pending=None
  self.v={k:(tk.BooleanVar(value=v) if type(v)==bool else tk.StringVar(value=v)) for k,v in c.items() if k not in ('fixed','pool')}
  self.v['search']=tk.StringVar()
  self.lists={};self.box={}
  def frame(parent,side='top',expand=False,color=PANEL):
   z=tk.Frame(parent,bg=color);z.pack(side=side,fill='both' if expand or side=='left' else 'x',expand=expand,padx=4,pady=3);return z
  def label(p,t,side='left',color=TEXT):
   a=tk.Label(p,text=t,bg=p['bg'],fg=color,anchor='w');a.pack(side=side,padx=4,fill='x');return a
  def btn(p,t,fn,hi=False):
   b=tk.Button(p,text=t,command=fn,relief='flat',bd=0,bg=MINT if hi else '#2b3d55',fg=BG if hi else TEXT,activebackground='#59c4ad',cursor='hand2',padx=9,pady=4)
   b.pack(side='left',padx=3);return b
  def field(p,k,w=6,choices=None,grow=False):
   if choices:a=ttk.Combobox(p,textvariable=self.v[k],values=choices,state='readonly',width=w)
   else:a=tk.Entry(p,textvariable=self.v[k],bg=FIELD,fg=TEXT,insertbackground=MINT,relief='flat',width=w)
   a.pack(side='left',padx=3,ipady=4,fill='x',expand=grow);return a
  def listing(parent,key,h):
   row=frame(parent,expand=True)
   a=tk.Listbox(row,height=h,width=25,selectmode='extended',exportselection=False,bg=FIELD,fg=TEXT,selectbackground='#326659',highlightthickness=0,relief='flat')
   sb=tk.Scrollbar(row,command=a.yview);sb.pack(side='right',fill='y');a.config(yscrollcommand=sb.set);a.pack(fill='both',expand=True);self.lists[key]=a
   if key!='all':
    for item in c[key]:a.insert('end',item)
    a.bind('<Double-1>',lambda e:self.remove(key))
   return a
  top=frame(root,color=BG);label(top,'✦  墨笺    /    FORGE',color=MINT);label(top,'端口');field(top,'port',5)
  btn(top,'高级自定义',self.advanced,True);btn(top,'检测连接',self.check);btn(top,'选择 CSV',self.csv);btn(top,'重读方案',self.reload);btn(top,'输出位置',self.out);btn(top,'打开图库',self.folder)
  self.state=label(top,'就绪','right',MINT)
  body=frame(root,expand=True,color=BG)
  for j,weight in enumerate([31,43,26]):body.columnconfigure(j,weight=weight,uniform='cols')
  body.rowconfigure(0,weight=1);cols=[]
  for j in range(3):
   a=tk.Frame(body,bg=PANEL,padx=5,pady=5);a.grid(row=0,column=j,sticky='nsew',padx=4);cols.append(a)
  a,b,d=cols
  self.count=label(a,'01    方案库','top',MINT)
  row=frame(a);label(row,'搜索');field(row,'search',10,grow=True);btn(row,'清空',lambda:self.v['search'].set(''))
  self.v['search'].trace_add('write',lambda *_:self.filter())
  listing(a,'all',9).bind('<Double-1>',lambda e:self.add('fixed'))
  row=frame(a);btn(row,'＋ 固定',lambda:self.add('fixed'),True);btn(row,'＋ 自选池',lambda:self.add('pool'));btn(row,'查看',self.inspect)
  for k,t in [('fixed','固定方案 · 每张叠加'),('pool','自选池 · 每张取一条')]:
   row=frame(a);label(row,t,color=MINT);btn(row,'移除',lambda k=k:self.remove(k))
   listing(a,k,3)
  label(b,'02    固定提示词  /  角色、服装、场景','top',MINT)
  for key,t,h in [('prompt','正向',4),('negative','反向',2)]:
   label(b,t,'top')
   x=tk.Text(b,height=h,width=20,bg=FIELD,fg=TEXT,insertbackground=MINT,relief='flat',wrap='word',padx=7,pady=5,undo=True)
   x.insert('1.0',c[key]);x.pack(fill='both',expand=True,padx=5,pady=2);self.box[key]=x
  row=frame(b);label(row,'模式');field(row,'mode',9,['分类随机','自选随机','自选顺序','仅固定']);self.group=field(row,'group',9,['全部姿势'],True)
  row=frame(b);label(row,'张数');field(row,'amount',4);label(row,'种子');field(row,'seed',11);label(row,'-1 随机')
  row=frame(b);label(row,'宽');field(row,'width',5);label(row,'高');field(row,'height',5);label(row,'步');field(row,'steps',4);label(row,'CFG');field(row,'cfg',4)
  row=frame(b);label(row,'采样');field(row,'sampler',14,['Euler a','Euler','DPM++ 2M','DPM++ 2M SDE','DPM++ SDE']);field(row,'scheduler',9,['Karras','Automatic','Normal'],True)
  label(b,'03    独立放大  /  原图始终保留','top',MINT)
  row=frame(b);field(row,'up',18,['Anime6B','4x-UltraSharp','本机 Lanczos'],True);field(row,'factor',4,['1','1.25','1.5','2','3','4']);label(row,'倍')
  row=frame(b);tk.Checkbutton(row,text='二次细化',variable=self.v['refine'],bg=PANEL,fg=TEXT,selectcolor=FIELD,activebackground=PANEL,activeforeground=MINT).pack(side='left')
  for t,k in [('降噪','noise'),('步','hrsteps'),('CFG','hrcfg')]:label(row,t);field(row,k,4)
  label(d,'04    最近结果','top',MINT)
  self.preview=tk.Label(d,text='等待生成',bg=FIELD,fg='#91a9bd',width=1,height=1);self.preview.pack(fill='both',expand=True,padx=4,pady=5)
  self.preview.bind('<Double-1>',lambda e:os.startfile(self.last) if hasattr(self,'last') else None)
  label(d,'运行记录','top',MINT)
  self.logs=tk.Text(d,width=15,height=10,bg=FIELD,fg='#b7cce1',relief='flat',wrap='char',font=('Microsoft YaHei UI',9));self.logs.pack(fill='both',expand=True,padx=4)
  row=frame(root,color=BG);btn(row,'▶  开始生成',lambda:self.start([]),True);btn(row,'仅放大已有图',self.files);btn(row,'停止后续',self.cancel);btn(row,'预览整批',self.preview_plan);btn(row,'保存设置',self.persist)
  label(row,'1 倍关闭放大  ·  双击结果看原图',color='#93aabe')
  self.reload();root.protocol('WM_DELETE_WINDOW',self.close);root.after(180,self.drain);root.after(350,self.check)
 def settings(self):
  c={k:self.v[k].get() for k in DEFAULT if k in self.v}
  for k,t in self.box.items():c[k]=t.get('1.0','end-1c').strip()
  for k in ['fixed','pool']:c[k]=list(self.lists[k].get(0,'end'))
  return c
 def persist(self):
  c=self.settings();tmp=CFG.with_suffix('.tmp');tmp.write_text(json.dumps(c,ensure_ascii=False,indent=2),'utf8');tmp.replace(CFG);self.log('已保存设置');return c
 def log(self,t):
  self.logs.insert('end',str(t)+'\n');self.logs.see('end')
 def csv(self):
  p=filedialog.askopenfilename(filetypes=[('方案 CSV','*.csv')])
  if p:self.v['csv'].set(p);self.reload()
 def out(self):
  p=filedialog.askdirectory()
  if p:self.v['out'].set(p);self.log(p)
 def folder(self):
  p=Path(self.v['out'].get());p.mkdir(parents=True,exist_ok=True);os.startfile(p)
 def reload(self):
  try:self.s=readstyles(self.v['csv'].get())
  except Exception as e:self.s={};self.log(e)
  groups=['全部姿势']+list(dict.fromkeys(n[3:].split('·')[0] for n in self.s if n.startswith('姿势｜') and '·' in n))
  self.pending=None;self.group['values']=groups
  if self.v['group'].get() not in groups:self.group.current(0)
  self.filter();self.log(f'方案 {len(self.s)} 条 · 姿势分类 {len(groups)-1} 组')
 def filter(self):
  a=self.lists['all'];a.delete(0,'end');q=self.v['search'].get().lower()
  matches=[n for n in self.s if q in n.lower()];a.insert('end',*matches) if matches else None
  self.count.config(text=f'01    方案库   /   {len(matches)}')
 def add(self,k):
  a=self.lists['all'];b=self.lists[k]
  for i in a.curselection():
   name=a.get(i)
   if name not in b.get(0,'end'):b.insert('end',name)
  if k=='pool':self.v['mode'].set('自选随机') if self.v['mode'].get()!='自选顺序' else None
 def remove(self,k):
  a=self.lists[k]
  for i in reversed(a.curselection()):a.delete(i)
 def inspect(self):
  a=self.lists['all']
  if a.curselection():
   name=a.get(a.curselection()[0]);messagebox.showinfo(name,'\n\n'.join(self.s[name]))
 def setroot(self):
  global ROOT
  p=filedialog.askdirectory(title='选择含有 styles.csv、models 和 python 的 Forge 根目录')
  if not p:return
  if not (Path(p)/'styles.csv').is_file():return messagebox.showerror('路径不符','请选择含 styles.csv 的目录')
  ROOT=Path(p);self.v['forge'].set(p);self.v['csv'].set(str(ROOT/'styles.csv'));self.v['out'].set(str(ROOT/'outputs'/'ForgeDesk'))
  self.reload();self.persist()
 def advanced(self):
  win=tk.Toplevel(self.root);win.title('自定义批次  /  配置库');win.configure(bg=BG);win.geometry('850x620');win.transient(self.root);win.grab_set()
  def row():
   r=tk.Frame(win,bg=BG);r.pack(fill='x',padx=12,pady=4);return r
  def lab(r,t):tk.Label(r,text=t,bg=BG,fg=TEXT).pack(side='left',padx=4)
  def button(r,t,f):tk.Button(r,text=t,bg='#30445b',fg=TEXT,relief='flat',command=f).pack(side='left',padx=4)
  def entry(r,k,w):tk.Entry(r,textvariable=self.v[k],bg=PANEL,fg=TEXT,insertbackground=MINT,width=w,relief='flat').pack(side='left',ipady=5,padx=4)
  db=HOME/'profiles.json'
  profiles=json.loads(db.read_text('utf8')) if db.exists() else {}
  r=row();lab(r,'配置名');name=tk.StringVar();sel=ttk.Combobox(r,textvariable=name,values=list(profiles),width=20);sel.pack(side='left')
  if profiles:sel.current(0)
  def saveprofile():
   key=name.get().strip()
   if not key:return messagebox.showinfo('名称','请先输入配置名',parent=win)
   if key in profiles and not messagebox.askyesno('确认','覆盖同名配置？',parent=win):return
   profiles[key]=self.settings();tmp=db.with_suffix('.tmp');tmp.write_text(json.dumps(profiles,ensure_ascii=False,indent=2),'utf8');tmp.replace(db);sel['values']=list(profiles);self.log('已保存配置 · '+key)
  def restore():
   global ROOT
   if name.get() not in profiles:return
   values=profiles[name.get()]
   for k,v in self.v.items():
    if k in values:v.set(values[k])
   ROOT=Path(self.v['forge'].get())
   for k,x in self.box.items():x.delete('1.0','end');x.insert('1.0',values.get(k,''))
   for k in ['fixed','pool']:
    x=self.lists[k];x.delete(0,'end')
    for t in values.get(k,[]):x.insert('end',t)
   self.reload();win.destroy()
  button(r,'保存为配置',saveprofile);button(r,'载入',restore);button(r,'选择 Forge 目录',self.setroot)
  r=row();lab(r,'种子策略');ttk.Combobox(r,textvariable=self.v['seedmode'],width=10,values=['按主界面','逐张递增','整批同种'],state='readonly').pack(side='left')
  lab(r,'抽取编号');entry(r,'shuffle',10);lab(r,'间隔秒');entry(r,'delay',5);lab(r,'子目录');entry(r,'subdir',14)
  r=row();lab(r,'画幅')
  def size(x,y):self.v['width'].set(x);self.v['height'].set(y)
  for a,b in [(832,1000),(832,1216),(1216,832),(1024,1024),(768,1024),(512,768)]:
   button(r,f'{a}×{b}',lambda a=a,b=b:size(a,b))
  r=row();lab(r,'独立词组  ·  每行一个选项，空白不参与；@方案名 可直接引用 CSV，支持反向词。')
  r=row();lab(r,'轮换方式')
  ttk.Combobox(r,textvariable=self.v['rotation'],values=['每组随机','逐行配对','组合遍历'],width=10,state='readonly').pack(side='left')
  lab(r,'组合遍历时最右组先变，按主界面张数截取或循环。')
  r=row()
  for k,title in [('actors','A  角色 / 服装'),('scenes','B  场景 / 道具'),('angles','C  光影 / 镜头')]:
   f=tk.Frame(r,bg=BG);f.pack(side='left',expand=True,fill='both',padx=3)
   tk.Label(f,text=title,bg=BG,fg=MINT).pack(anchor='w')
   x=tk.Text(f,height=10,width=20,bg=PANEL,fg=TEXT,insertbackground=MINT,wrap='word',relief='flat');x.pack(fill='both',expand=True)
   x.insert('1.0',self.v[k].get())
   def sync(e,x=x,k=k):
    if x.edit_modified():self.v[k].set(x.get('1.0','end-1c'));x.edit_modified(False)
   x.edit_modified(False);x.bind('<<Modified>>',sync)
  r=row();lab(r,'固定词中写 {红色|蓝色} 的英文版本如 {red|blue}，每张随机选一项。')
  r=row();lab(r,'抽取编号留空时每轮重新随机。填写同一整数可复现抽取顺序。')
  r=row();button(r,'保存并返回',lambda:(self.persist(),win.destroy()));button(r,'查看本批计划',lambda:(win.destroy(),self.preview_plan()))
 def preview_plan(self):
  try:
   c=self.settings()
   jobs=build(c,self.s)
   win=tk.Toplevel(self.root);win.title('本批计划 · 不改设置时按此生成');win.geometry('820x570')
   text=tk.Text(win,bg=BG,fg=TEXT,wrap='word',padx=12,pady=12);text.pack(expand=True,fill='both')
   for i,(p,n,names,seed) in enumerate(jobs,1):text.insert('end',f'#{i:03}   种子 {seed}   '+ ' + '.join(names)+'\n'+p+'\n反向  '+n+'\n\n')
   text.config(state='disabled');self.pending=(c,jobs)
  except Exception as e:messagebox.showerror('组合失败',str(e))

 def check(self):
  port=self.v['port'].get()
  def task():
   try:self.ev.put(('log','已连接 · '+str(call(port,'options').get('sd_model_checkpoint'))))
   except Exception as e:self.ev.put(('log','连接失败，请启动 Forge 并开启 --api。'+str(e)))
  threading.Thread(target=task,daemon=True).start()
 def files(self):
  paths=filedialog.askopenfilenames(filetypes=[('图片','*.png *.jpg *.jpeg *.webp')])
  if paths:self.start(paths)
 def start(self,paths):
  if self.busy:return self.log('已有任务运行中')
  c=self.persist();s=self.s.copy()
  if not paths:
   if self.pending and self.pending[0]==c:c['_jobs']=self.pending[1]
   self.pending=None
  self.stop.clear();self.busy=True;self.state.config(text='运行中')
  def task():
   try:run(c,s,paths,self.stop,lambda k,t:self.ev.put((k,t)))
   except Exception as e:self.ev.put(('log','任务中止：'+str(e)))
   finally:self.ev.put(('done',''))
  threading.Thread(target=task,daemon=True).start()
 def cancel(self):
  if self.busy:self.stop.set();self.state.config(text='等待当前步骤结束')
 def drain(self):
  try:
   while not self.ev.empty():
    k,t=self.ev.get()
    if k=='done':self.busy=False;self.state.config(text='就绪')
    elif k=='image':
     self.last=t
     with Image.open(t) as im:
      im.thumbnail((max(80,self.preview.winfo_width()-6),max(90,self.preview.winfo_height()-6)));self.photo=ImageTk.PhotoImage(im);self.preview.config(image=self.photo,text='')
    else:self.log(t)
  finally:self.root.after(180,self.drain)
 def close(self):
  if self.busy:self.cancel();self.log('请等当前步骤结束后再关闭');return
  self.persist();self.root.destroy()
if __name__=='__main__':
 try:
  root=tk.Tk();Desk(root);root.mainloop()
 except Exception:
  (HOME/'error.log').write_text(traceback.format_exc(),'utf8');raise
