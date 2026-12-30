from mojian_engine import *
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import ImageTk
class Desk:
 def __init__(self,root):
  global ROOT
  self.root=root
  try:
   import ctypes
   ctypes.windll.shcore.SetProcessDpiAwareness(1)
  except Exception:pass
  root.tk.call('tk','scaling',min(1.35,float(root.tk.call('tk','scaling'))))
  import tkinter.font as tf
  root.title('墨笺   /   ForgeDesk');root.configure(bg=BG)
  root.geometry(f'{min(1230,root.winfo_screenwidth()-24)}x{min(814,root.winfo_screenheight()-74)}');root.minsize(990,666)
  self.font=('Microsoft YaHei UI',-14)
  root.option_add('*Font',self.font)
  root.option_add('*Listbox.background',FIELD);root.option_add('*Listbox.foreground',TEXT)
  root.option_add('*Listbox.selectBackground','#33534f')
  st=ttk.Style();st.theme_use('clam')
  st.configure('TCombobox',fieldbackground=FIELD,background=FIELD,foreground=TEXT,arrowcolor=MINT,arrowsize=12,borderwidth=0,padding=5,relief='flat',lightcolor=FIELD,darkcolor=FIELD,bordercolor=FIELD)
  st.map('TCombobox',fieldbackground=[('readonly',FIELD)],foreground=[('readonly',TEXT)],background=[('active','#283d42')],bordercolor=[('focus',MINT)])
  st.configure('Vertical.TScrollbar',background='#3a4858',troughcolor=FIELD,arrowcolor='#627583',arrowsize=10,borderwidth=0,gripcount=0,lightcolor=FIELD,darkcolor=FIELD,bordercolor=FIELD)
  st.map('Vertical.TScrollbar',background=[('disabled',FIELD),('active','#52857e')],arrowcolor=[('disabled',FIELD)])
  self.gallery=[];self.index=-1
  self.ev=queue.Queue();self.stop=threading.Event();self.busy=False;self.s={}
  c=DEFAULT.copy()
  session={}
  self._backup=CFG.with_suffix('.previous.json')
  self._valid=False
  for source in (CFG,self._backup):
   try:
    values=json.loads(source.read_text('utf-8-sig'))
    if not isinstance(values,dict):continue
    session=values.pop('_session',{})
    c.update({k:v for k,v in values.items() if k in DEFAULT})
    self._valid=source==CFG
    break
   except (ValueError,OSError):pass
  self.drafts=session.get('drafts',{})
  self._picker=None
  self._last=None
  self._error=False
  self._geometry=session.get('geometry','')
  if re.fullmatch(r'\d+x\d+[+-]\d+[+-]\d+',self._geometry):
   width,height,x,y=map(int,re.findall(r'[+-]?\d+',self._geometry))
   sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
   width=min(width,sw);height=min(height,sh-60)
   root.geometry(f'{width}x{height}+{max(0,min(x,sw-width))}+{max(0,min(y,sh-height-42))}')
  if session.get('zoom'):root.state('zoomed')
  ROOT=Path(c['forge']);self.pending=None
  self.v={k:(tk.BooleanVar(value=v) if type(v)==bool else tk.StringVar(value=v)) for k,v in c.items() if k not in ('fixed','pool')}
  self.v['search']=tk.StringVar()
  self.lists={};self.box={};self.badges={}
  self.batchbar=tk.DoubleVar()
  muted='#9daaba';gold='#efbd8a';rose='#f49fa5'
  def line(parent,space=3):
   a=tk.Frame(parent,bg=parent['bg']);a.pack(fill='x',pady=space);return a
  def label(p,t,color=TEXT,size=13,bold=False,side='left'):
   a=tk.Label(p,text=t,bg=p['bg'],fg=color,font=('Microsoft YaHei UI',-size,'bold' if bold else 'normal'),anchor='w',bd=0,padx=0,pady=0)
   a.pack(side=side,padx=3);return a
  def btn(p,t,fn,hi=False,side='left',size=13):
   font=tf.Font(family='Microsoft YaHei UI',size=-size,weight='bold' if hi else 'normal')
   w=font.measure(t)+(32 if hi else 20);h=34 if hi else 29
   b=tk.Canvas(p,width=w,height=h,bd=0,highlightthickness=0,bg=p['bg'],cursor='hand2',takefocus=1)
   b.pack(side=side,padx=3)
   def draw(hot=False):
    b.delete('all');r=9;color=('#acf6d9' if hot else MINT) if hi else ('#354658' if hot else '#253241')
    b.create_polygon(r,0,w-r,0,w,0,w,r,w,h-r,w,h,w-r,h,r,h,0,h,0,h-r,0,r,0,0,smooth=True,fill=color)
    b.create_text(w/2,h/2,text=t,fill='#09251e' if hi else (rose if '停止' in t else TEXT),font=font)
   draw();b.bind('<Enter>',lambda e:draw(True));b.bind('<Leave>',lambda e:draw())
   b.bind('<Button-1>',lambda e:fn());b.bind('<Return>',lambda e:fn());b.bind('<space>',lambda e:fn())
   b.bind('<FocusIn>',lambda e:draw(True));b.bind('<FocusOut>',lambda e:draw())
   return b
  def field(p,k,w=5,choices=None,grow=False):
   if choices:a=ttk.Combobox(p,textvariable=self.v[k],values=choices,state='readonly',width=w,font=self.font)
   else:a=tk.Entry(p,textvariable=self.v[k],bg=FIELD,fg=TEXT,insertbackground=MINT,relief='flat',width=w,justify='left' if k=='search' else 'center',highlightthickness=1,highlightbackground='#263341',highlightcolor=MINT)
   a.pack(side='left',padx=3,ipady=0 if choices else 1,fill='x',expand=grow);return a
  def title(parent,no,t):
   r=line(parent,4);label(r,no,MINT,13,True);label(r,t,TEXT,16,True);return r
  def listing(p,key,h):
   row=tk.Frame(p,bg=FIELD,padx=6,pady=4);row.pack(fill='both',expand=True,padx=3,pady=3)
   a=tk.Listbox(row,height=h,width=10,selectmode='extended',exportselection=False,bg=FIELD,fg='#d5dfe9',selectbackground='#205649',selectforeground='#bcffe4',highlightthickness=0,activestyle='none',font=('Microsoft YaHei UI',-14),bd=0,relief='flat')
   sb=ttk.Scrollbar(row,command=a.yview);sb.pack(side='right',fill='y');a.config(yscrollcommand=sb.set);a.pack(fill='both',expand=True);self.lists[key]=a
   if key!='all':
    for item in c[key]:a.insert('end',item)
    a.bind('<Double-1>',lambda e:self.remove(key))
   return a
  header=tk.Frame(root,bg=BG,padx=14,pady=9);header.pack(fill='x')
  icon=tk.Canvas(header,width=36,height=36,bg=BG,highlightthickness=0);icon.pack(side='left',padx=(0,6))
  icon.create_oval(1,1,35,35,fill=MINT,outline='')
  icon.create_polygon(4,25,14,10,21,20,25,15,33,26,fill='#143737')
  icon.create_oval(21,6,26,11,fill='#143737',outline='')
  label(header,'墨笺',TEXT,20,True);label(header,'FORGE DESK     /',muted,12,True)
  self.state=label(header,'就绪',MINT,13,True)
  for t,fn in [('高级自定义',self.advanced),('输出位置',self.out),('选择 CSV',self.csv),('重新读取',self.reload),('检测连接',self.check)]:btn(header,t,fn,side='right')
  port=tk.Frame(header,bg=BG);port.pack(side='right',padx=6);label(port,'端口',muted);field(port,'port',5)
  foot=tk.Frame(root,bg=BG,padx=12,pady=10);foot.pack(side='bottom',fill='x')
  btn(foot,'▶   开始生成',lambda:self.start([]),True,'right',15);btn(foot,'停止后续',self.cancel,side='right')
  btn(foot,'预览整批',self.preview_plan,side='right');btn(foot,'保存设置',self.persist);btn(foot,'仅放大已有图',self.files)
  self.summary=label(foot,'',MINT,13,True)
  body=tk.Frame(root,bg=BG);body.pack(fill='both',expand=True,padx=9)
  cols=[]
  for j,weight in enumerate((29,41,30)):
   body.columnconfigure(j,weight=weight,uniform='cols')
   a=tk.Frame(body,bg=PANEL,padx=10,pady=7,highlightbackground='#243140',highlightthickness=1);a.grid(row=0,column=j,sticky='nsew',padx=5);cols.append(a)
  body.rowconfigure(0,weight=1)
  a,b,d=cols
  self.count=label(title(a,'01','方案库'),'',muted,12,False,'right')
  row=line(a);label(row,'搜索',muted);search=field(row,'search',6,grow=True);btn(row,'清空',lambda:self.v['search'].set(''))
  root.bind('<Control-f>',lambda e:search.focus_set())
  self.v['search'].trace_add('write',lambda *_:self.filter())
  listing(a,'all',8).bind('<Double-1>',lambda e:self.add('fixed'))
  from style_editor import editor
  row=line(a);btn(row,'＋ 固定',lambda:self.add('fixed'));btn(row,'＋ 自选池',lambda:self.add('pool'));btn(row,'查看',self.inspect,side='right');btn(row,'编辑',lambda:editor(self,'all'),side='right')
  for k,t in [('fixed','固定方案'),('pool','自选池')]:
   row=line(a);label(row,t,TEXT,14,True);self.badges[k]=label(row,'',MINT);btn(row,'移除',lambda k=k:self.remove(k),side='right');btn(row,'编辑',lambda k=k:editor(self,k),side='right')
   listing(a,k,2)
  from picker import Picker
  head=title(b,'02','提示词')
  btn(head,'复制到 SD WebUI',self.transfer,side='right',size=12)
  btn(head,'保存为方案',self.save_style,side='right',size=12)
  btn(head,'载入',self.load_style,side='right',size=12)
  for key,t,h,col in [('prompt','正向',2,MINT),('negative','反向',1,rose)]:
   bar=line(b,2);label(bar,'●  '+t,col,13,True)
   btn(bar,'词库',lambda key=key:Picker(self,key),size=12)
   count=label(bar,'',muted,12,False,'right');self.badges[key]=count
   x=tk.Text(b,height=h,width=15,bg=FIELD,fg=TEXT,insertbackground=MINT,relief='flat',wrap='word',padx=9,pady=6,spacing2=3,undo=True,highlightthickness=1,highlightbackground='#2a3745',highlightcolor=col)
   x.insert('1.0',c[key]);x.pack(fill='both',expand=True,padx=3,pady=2);self.box[key]=x
  title(b,'03','生成参数')
  row=line(b);label(row,'模式',muted);field(row,'mode',7,['分类随机','自选随机','自选顺序','仅固定'],True);self.group=field(row,'group',7,['全部姿势'],True)
  def sync_group(*_):
   if self.v['mode'].get()=='分类随机':
    if not self.group.winfo_manager():self.group.pack(side='left',padx=3,fill='x',expand=True)
   else:self.group.pack_forget()
  self.v['mode'].trace_add('write',sync_group)
  sync_group()
  def slider(parent,title,key,low,high,step):
   cell=tk.Frame(parent,bg=PANEL);cell.pack(side='left',expand=True,fill='x')
   label(cell,title,muted,12)
   value=self.v[key]
   knob=tk.Scale(cell,from_=low,to=high,resolution=step,orient='horizontal',showvalue=False,length=36,width=12,sliderlength=14,bg=MINT,troughcolor='#354659',activebackground='#caffef',bd=0,highlightthickness=0,relief='flat',sliderrelief='flat')
   knob.pack(side='left',expand=True,fill='x',padx=3)
   def sync(*_):
    try:knob.set(float(value.get()))
    except (ValueError,tk.TclError):pass
   sync();value.trace_add('write',sync)
   def slide(event):
    x0=knob.coords(low)[0];x1=knob.coords(high)[0]
    n=low+round((event.x-x0)/max(1,x1-x0)*(high-low)/step)*step
    value.set(f'{min(high,max(low,n)):g}')
    return 'break'
   knob.configure(takefocus=False);knob.bind('<Button-1>',slide);knob.bind('<B1-Motion>',slide)
   field(cell,key,5)
  row=line(b,1);slider(row,'张数','amount',1,400,1);label(row,'种子',muted);field(row,'seed',10);btn(row,'随机',lambda:self.v['seed'].set('-1'))
  row=line(b,1);slider(row,'宽','width',256,2048,8);slider(row,'高','height',256,2048,8)
  row=line(b,1);slider(row,'步数','steps',1,100,1);slider(row,'CFG','cfg',.1,30,.1)
  row=line(b,1);label(row,'采样',muted);self.sampler=field(row,'sampler',13,SAMPLERS,True);self.scheduler=field(row,'scheduler',11,SCHEDULES,True)
  tk.Checkbutton(title(b,'04','高清放大'),text='保留原图',variable=self.v['keep_original'],bg=PANEL,fg=gold,selectcolor=FIELD,activebackground=PANEL,activeforeground=MINT,bd=0).pack(side='right')
  row=line(b,1);field(row,'up',12,['Anime6B','4x-UltraSharp','本机 Lanczos'],True);slider(row,'倍率','factor',1,4,.05)
  row=line(b,1);tk.Checkbutton(row,text='二次细化',font=('Microsoft YaHei UI',-13),variable=self.v['refine'],bg=PANEL,fg=gold,selectcolor=FIELD,activebackground=PANEL,activeforeground=MINT,bd=0,padx=0).pack(side='left')
  slider(row,'降噪','noise',.01,1,.01)
  row=line(b,1);slider(row,'步数','hrsteps',1,80,1);slider(row,'CFG','hrcfg',.1,30,.1)
  btn(title(d,'05','成片预览'),'打开图库',self.folder,side='right')
  self.preview=tk.Canvas(d,width=1,height=1,bg=FIELD,bd=0,highlightthickness=0);self.preview.pack(fill='both',expand=True,padx=3,pady=5)
  self.preview.bind('<Configure>',lambda e:self.drawpreview())
  self.preview.bind('<Double-1>',lambda e:os.startfile(self.last) if hasattr(self,'last') else None)
  self.nav=line(d)
  btn(self.nav,'‹  上一张',lambda:self.show_image(self.index-1),size=12)
  btn(self.nav,'下一张  ›',lambda:self.show_image(self.index+1),side='right',size=12)
  self.position=label(self.nav,'',MINT,12)
  self.nav.pack_forget()
  self.preview.bind('<MouseWheel>',lambda e:self.show_image(self.index+(-1 if e.delta>0 else 1)))
  bar=line(d);label(bar,'运行记录',TEXT,14,True);self.progress=label(bar,'等待任务',muted,12,False,'right')
  st.configure('Batch.Horizontal.TProgressbar',thickness=5,troughcolor=FIELD,background=MINT,lightcolor=MINT,darkcolor=MINT,bordercolor=FIELD)
  ttk.Progressbar(d,variable=self.batchbar,style='Batch.Horizontal.TProgressbar',maximum=1,length=1).pack(fill='x',padx=4,ipady=0)
  self.logs=tk.Text(d,width=15,height=6,bg=FIELD,fg='#adbfce',relief='flat',wrap='char',font=('Microsoft YaHei UI',-12),padx=8,pady=6,spacing3=4)
  self.logs.pack(fill='x',padx=3,pady=(7,3))
  self.tick()
  self.reload()
  self.v['search'].set(session.get('search',''))
  self.pending=session.get('pending')
  self.gallery=[f for f in session.get('gallery',[]) if Path(f).is_file()]
  if self.gallery:
   self.nav.pack(fill='x',pady=2,after=self.preview)
   self.show_image(self.gallery.index(session['last']) if session.get('last') in self.gallery else -1)
  if session.get('busy'):self.log('上次任务未正常结束，请查看图库。未自动重新生成。')
  if self.drafts:self.log('检测到未写入的词库草稿，打开对应词库即可恢复。')
  if session and not self._valid:self.log('已从上一份备份恢复设置')
  def restore_view():
   for k,view in session.get('views',{}).items():
    if k in self.lists:
     a=self.lists[k]
     for i in view[1]:
      if i<a.size():a.selection_set(i)
     a.yview_moveto(view[0])
    elif k in self.box:
     self.box[k].mark_set('insert',view[1]);self.box[k].yview_moveto(view[0])
  root.after_idle(restore_view)
  root.after(300,self.autosave)
  root.protocol('WM_DELETE_WINDOW',self.close);root.after(180,self.drain);root.after(350,self.check)
 def tick(self):
  for k,a in self.lists.items():
   if k!='all':self.badges[k].config(text=str(a.size()))
  for k,t in self.box.items():self.badges[k].config(text=str(len(t.get('1.0','end-1c')))+' 字')
  try:
   w,h,n=[int(self.v[k].get()) for k in ['width','height','amount']];f=float(self.v['factor'].get())
   self.summary.config(text=f'    {n} 张   ·   {w} × {h}'+(f'   →   {round(w*f)} × {round(h*f)}' if f>1 else '   ·   原尺寸'))
  except Exception:self.summary.config(text='')
  self.root.after(400,self.tick)
 def show_image(self,index):
  if not self.gallery:return
  self.index=index%len(self.gallery);self.last=self.gallery[self.index]
  try:
   with Image.open(self.last) as im:
    self.original=im.convert('RGB');self.original.thumbnail((1920,1920))
  except OSError:
   self.log('图片已移走或无法打开');return
  self.position.config(text=f'{self.index+1}/{len(self.gallery)}')
  self.preview.config(cursor='hand2')
  self.drawpreview()
 def drawpreview(self):
  c=self.preview;w,h=c.winfo_width(),c.winfo_height()
  if min(w,h)<5:return
  c.delete('all')
  if hasattr(self,'original'):
   im=self.original.copy();im.thumbnail((w,h));self.photo=ImageTk.PhotoImage(im);c.create_image(w/2,h/2,image=self.photo);return
  rng=random.Random(827)
  for j in range(100):
   t=j/100
   rgb=tuple(int(a+(b-a)*min(1,t*1.7)) for a,b in zip((16,28,48),(55,100,107)))
   c.create_rectangle(0,h*t,w,h*(t+.012),width=0,fill='#%02x%02x%02x'%rgb)
  for i in range(55):
   x=rng.random()*w;y=rng.random()*h*.43;r=rng.choice([.5,.8,1.1])
   c.create_oval(x-r,y-r,x+r,y+r,fill=rng.choice(['#7a999e','#bad7cf','#7c9dac']),outline='')
  x=w*.67;y=h*.315;r=min(w,h)*.093
  for j,col in [(1.36,'#42636b'),(1.18,'#608081'),(1,'#f9dbab')]:
   c.create_oval(x-r*j,y-r*j,x+r*j,y+r*j,fill=col,outline='')
  for col,points in [('#365961',[.42,.38,.42,.32,.38,.45,.39,.43,.38]),('#25444f',[.44,.49,.41,.47,.52,.48,.42,.35,.4]),('#17323f',[.43,.47,.51,.54,.59,.56,.51,.48,.46]),('#101e2c',[.52,.56,.61,.65,.67,.64,.60,.59,.53])]:
   path=[0,h]
   for i,v in enumerate(points[:-1]):
    for j in range(18):
     t=j/18;path.extend([(i+t)*w/8,h*(v*(1-t)+points[i+1]*t+rng.uniform(-.009,.009))])
   c.create_polygon(*path,w,h*points[-1],w,h,fill=col,outline='')
  c.create_text(w*.5,h*.77,text='等待第一张作品',font=('Microsoft YaHei UI',-16,'bold'),fill=TEXT)
  c.create_text(w*.5,h*.86,text='生成后可双击查看原图',font=('Microsoft YaHei UI',-12),fill='#96acbd')
 def settings(self):
  c={k:self.v[k].get() for k in DEFAULT if k in self.v}
  for k,t in self.box.items():c[k]=t.get('1.0','end-1c').strip()
  for k in ['fixed','pool']:c[k]=list(self.lists[k].get(0,'end'))
  return c
 def snapshot(self):
  c=self.settings()
  for key,t in self.box.items():c[key]=t.get('1.0','end-1c')
  if self.root.state()=='normal':self._geometry=self.root.geometry()
  if self._picker and self._picker.win.winfo_exists():
   x=self._picker
   self.drafts[x.key]=dict(text=x.draft.get('1.0','end-1c'),query=x.query.get(),group=x.group.get(),sub=x.sub.get(),page=x.page)
  views={k:[t.yview()[0],t.index('insert')] for k,t in self.box.items()}
  views.update({k:[a.yview()[0],list(a.curselection())] for k,a in self.lists.items()})
  c['_session']=dict(geometry=self._geometry,zoom=self.root.state()=='zoomed',views=views,
    search=self.v['search'].get(),gallery=self.gallery.copy(),last=getattr(self,'last',''),
    drafts=self.drafts.copy(),busy=self.busy,pending=self.pending if self.pending and self.pending[0]==self.settings() else None)
  return c
 def write_session(self):
  import tempfile
  data=self.snapshot()
  if data==self._last:return
  def atomic(path,raw):
   with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
    tmp=Path(f.name)
    f.write(raw);f.flush();os.fsync(f.fileno())
   try:tmp.replace(path)
   finally:tmp.unlink(missing_ok=True)
  if self._valid and CFG.exists():
   raw=CFG.read_bytes()
   try:json.loads(raw.decode('utf-8-sig'))
   except ValueError:pass
   else:atomic(self._backup,raw)
  atomic(CFG,json.dumps(data,ensure_ascii=False,indent=2).encode('utf8'))
  self._last=data;self._valid=True
  if self._error:self.log('自动保存已恢复')
  self._error=False
 def autosave(self):
  try:self.write_session()
  except Exception as e:
   if not self._error:self.log('自动保存失败：'+str(e))
   self._error=True
  finally:self.root.after(300,self.autosave)
 def persist(self):
  self.write_session();self.log('已保存设置');return self.settings()
 def log(self,t):
  m=re.match(r'\[(\d+)/(\d+)\]',str(t))
  if m:
   i,n=map(int,m.groups());self.batchbar.set((i-1)/n);self.progress.config(text=f'生成中  {i} / {n}',fg=MINT)
  elif t=='本轮完成':self.batchbar.set(1);self.progress.config(text='已完成',fg=MINT)
  elif t=='已停止' or str(t).startswith('任务中止'):self.progress.config(text='已停止',fg='#efbd8a')
  self.logs.insert('end',time.strftime('%H:%M  ')+str(t)+'\n');self.logs.see('end')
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
  self.count.config(text=f'{len(matches):,} 项')
 def add(self,k):
  a=self.lists['all'];b=self.lists[k]
  for i in a.curselection():
   name=a.get(i)
   if name not in b.get(0,'end'):b.insert('end',name)
  if k=='pool':self.v['mode'].set('自选随机') if self.v['mode'].get()!='自选顺序' else None
 def remove(self,k):
  a=self.lists[k]
  for i in reversed(a.curselection()):a.delete(i)
 def save_style(self):
  from tkinter import simpledialog
  import tempfile,shutil
  p=Path(self.v['csv'].get())
  pos,neg=(self.box[k].get('1.0','end-1c').strip() for k in ('prompt','negative'))
  if not (pos or neg):return messagebox.showinfo('保存方案','请先填写正向或反向提示词。')
  name=simpledialog.askstring('保存为 CSV 方案',f'方案名称（例如 Mika）\n仅保存当前正向和反向输入框，不包含固定方案或自选池。\n写入 {p}',parent=self.root)
  if not name:return
  name=name.strip()
  try:
   if not name or name.startswith('#') or '\n' in name or '\r' in name:raise ValueError('请使用有效的单行名称')
   if p.suffix.lower()!='.csv':raise ValueError('请先选择 CSV 文件')
   raw=p.read_bytes() if p.exists() else b''
   if raw and name in readstyles(p):raise ValueError('已有同名方案，请换一个名称。原方案未被覆盖。')
   cols=['name','prompt','negative_prompt']
   if raw:
    rows=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    header=next(rows,[])
    if not set(cols)<=set(header):raise ValueError('当前 CSV 缺少 name、prompt 或 negative_prompt 列')
    if any(row and row[header.index('name'):header.index('name')+1]==[name] for row in rows):raise ValueError('方案名称已存在')
   else:header=cols
   buf=io.StringIO(newline='')
   writer=csv.DictWriter(buf,fieldnames=header)
   if not raw:writer.writeheader()
   writer.writerow(dict(name=name,prompt=pos,negative_prompt=neg))
   data=raw+(b'\r\n' if raw and not raw.endswith((b'\r',b'\n')) else b'')+buf.getvalue().encode('utf8' if raw else 'utf-8-sig')
   with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as tmp:
    tmp.write(data)
   temp=Path(tmp.name)
   try:
    if (p.read_bytes() if p.exists() else b'')!=raw:raise ValueError('词库有更新，请重试')
    if raw:shutil.copyfile(p,p.with_suffix('.csv.before-save.bak'))
    temp.replace(p)
   finally:temp.unlink(missing_ok=True)
   self.reload();self.v['search'].set(name)
   a=self.lists['all'];i=a.get(0,'end').index(name);a.selection_set(i);a.see(i)
   self.log('已保存方案 · '+name+'  →  '+str(p))
  except Exception as ex:messagebox.showerror('保存方案',str(ex),parent=self.root)
 def load_style(self):
  a=self.lists['all']
  if len(a.curselection())!=1:return messagebox.showinfo('载入方案','请在方案库选中一条方案')
  name=a.get(a.curselection()[0])
  if any(x.get('1.0','end-1c').strip() for x in self.box.values()) and not messagebox.askyesno('载入方案',f'用「{name}」替换当前正向和反向提示词？'):return
  for key,val in zip(('prompt','negative'),self.s[name]):
   x=self.box[key];x.edit_separator();x.delete('1.0','end');x.insert('1.0',val);x.edit_separator()
  self.pending=None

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
  win=tk.Toplevel(self.root);win.title('自定义批次  /  配置库');win.configure(bg=BG);win.geometry('880x640');win.transient(self.root);win.grab_set()
  def row():
   r=tk.Frame(win,bg=BG);r.pack(fill='x',padx=12,pady=4);return r
  def lab(r,t):tk.Label(r,text=t,bg=BG,fg=TEXT).pack(side='left',padx=4)
  def button(r,t,f):tk.Button(r,text=t,bg='#253241',fg=TEXT,relief='flat',padx=10,pady=4,activebackground=MINT,cursor='hand2',command=f).pack(side='left',padx=4)
  def entry(r,k,w):tk.Entry(r,textvariable=self.v[k],bg=PANEL,fg=TEXT,insertbackground=MINT,width=w,relief='flat').pack(side='left',ipady=5,padx=4)
  db=HOME/'profiles.json'
  profiles=json.loads(db.read_text('utf8')) if db.exists() else {}
  r=row();tk.Label(r,text='批次设置   /   自定义组合',font=('Microsoft YaHei UI',-17,'bold'),bg=BG,fg=MINT).pack(side='left')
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
   x=tk.Text(f,height=10,width=20,bg=PANEL,fg=TEXT,insertbackground=MINT,wrap='word',relief='flat',padx=8,pady=8);x.pack(fill='both',expand=True)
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

 def transfer(self):
  try:
   c=self.settings()
   if not self.pending or self.pending[0]!=c:self.pending=(c,build(c,self.s))
   p,n,_,seed=self.pending[1][0]
   if not p.strip():raise ValueError('请先填写正向提示词或选择方案')
   args=[('Steps',int(c['steps'])),('Sampler',c['sampler']),('Schedule type',c['scheduler']),('CFG scale',float(c['cfg'])),('Seed',seed),('Size',str(int(c['width']))+'x'+str(int(c['height'])))]
   if c['refine'] and float(c['factor'])>1:
    up={'Anime6B':'R-ESRGAN 4x+ Anime6B','本机 Lanczos':'Lanczos'}.get(c['up'],c['up'])
    args.extend([('Denoising strength',float(c['noise'])),('Hires upscale',float(c['factor'])),('Hires upscaler',up),('Hires steps',int(c['hrsteps'])),('Hires CFG Scale',float(c['hrcfg']))])
   text=p.strip()+'\nNegative prompt: '+n.strip()+'\n'+', '.join(f'{k}: {v}' for k,v in args)
   self.root.clipboard_clear();self.root.clipboard_append(text)
   self.log('已复制首张参数。在 Forge 文生图点「从墨笺导入」，或粘贴到正向框并点读取参数。')
  except Exception as e:messagebox.showerror('复制失败',str(e))
 def check(self):
  port=self.v['port'].get()
  def task():
   try:
    self.ev.put(('log','已连接 · '+str(call(port,'options').get('sd_model_checkpoint'))))
    try:
     with url.build_opener(url.ProxyHandler({}),LocalOnly()).open(f'http://127.0.0.1:{int(port)}/config',timeout=8) as res:
      for item in json.load(res)['components']:
       prop=item['props'];key=prop.get('elem_id')
       if key in ('txt2img_sampling','txt2img_scheduler') and prop.get('choices'):
        self.ev.put((key,[v[0] if isinstance(v,list) else v for v in prop['choices']]))
    except Exception:self.ev.put(('log','沿用内置采样列表'))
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
  self.gallery.clear();self.index=-1;self.nav.pack_forget()
  self.stop.clear();self.busy=True;self.state.config(text='运行中');self.progress.config(text='准备中');self.batchbar.set(0)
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
    elif k=='txt2img_sampling':self.sampler.config(values=t)
    elif k=='txt2img_scheduler':self.scheduler.config(values=t)
    elif k=='image':
     self.gallery.append(t)
     self.nav.pack(fill='x',pady=2,after=self.preview)
     self.show_image(-1)
    else:self.log(t)
  finally:self.root.after(180,self.drain)
 def close(self):
  if self.busy:self.cancel();self.log('请等当前步骤结束后再关闭');return
  try:self.persist()
  except Exception as e:
   if not messagebox.askyesno('未能保存',str(e)+'，仍要退出吗？'):return
  self.root.destroy()
if __name__=='__main__':
 try:
  root=tk.Tk()
  if '--self-test' in sys.argv:
   root.withdraw()
   Desk.check=lambda self:None
   app=Desk(root)
   import picker,style_editor
   assert len(picker.catalog())>100000 and app.s
   root.update()
   (HOME/'self-test.txt').write_text(str(len(app.s))+' / '+str(len(picker.catalog())))
   root.destroy()
  else:
   Desk(root);root.mainloop()
 except Exception:
  (HOME/'error.log').write_text(traceback.format_exc(),'utf8');raise


