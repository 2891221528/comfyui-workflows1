"""Offline tag browser for ForgeDesk."""
import gzip
import json
import re
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from functools import lru_cache

BG, CARD, FG, ACCENT = '#101923', '#253343', '#e1eaf4', '#81e0c4'

def norm(text):
    return text.casefold().replace('_', ' ').strip()

@lru_cache(maxsize=1)
def catalog():
    with gzip.open(Path(__file__).with_name('tags.gz'), 'rt', encoding='utf8') as f:
        rows = json.load(f)
    return [(tag, label, group, sub, alt, norm(' '.join([tag,label,aliases])))
            for tag,label,group,sub,aliases,alt in rows]

class Picker:
    def __init__(self, app, key):
        self.app,self.key=app,key
        app._picker=self
        self.target = app.box[key]
        self.rows = catalog()
        negative = key == 'negative'
        title = '反向' if negative else '正向'
        self.styles = [(pair[int(negative)],name,'CSV 方案','','',norm(name+' '+pair[int(negative)]))
                       for name,pair in app.s.items() if pair[int(negative)].strip()]
        self.win = w = tk.Toplevel(app.root)
        w.title('墨笺   /   '+title+'词库')
        w.geometry(f'{min(990,w.winfo_screenwidth()-30)}x{min(680,w.winfo_screenheight()-90)}')
        w.minsize(710,480)
        w.configure(bg=BG)
        w.transient(app.root)
        w.grab_set()
        self.query = tk.StringVar()
        self.group = tk.StringVar(value='反向提示词' if negative else '全部标签')
        self.sub = tk.StringVar(value='全部分组')
        self.timer = None
        self.page = 0
        self.history = []
        def bar():
            x=tk.Frame(w,bg=BG)
            x.pack(fill='x',padx=12,pady=6)
            return x
        def button(row,text,command,primary=False,side='left'):
            b=tk.Button(row,text=text,command=command,bg=ACCENT if primary else CARD,
                        fg=BG if primary else FG,relief='flat',cursor='hand2',padx=10)
            b.pack(side=side,padx=3)
        top=bar()
        tk.Label(top,text=title+'词库',bg=BG,fg='#ffa7ac' if negative else ACCENT,
                 font=('Microsoft YaHei UI',-17,'bold')).pack(side='left',padx=5)
        groups=list(dict.fromkeys(['全部标签','CSV 方案','反向提示词','姿势','角色']+
                                   [r[2] for r in self.rows]+['NSFW']))
        group=ttk.Combobox(top,textvariable=self.group,values=groups,state='readonly',width=12)
        group.pack(side='left',padx=4)
        self.subbox=ttk.Combobox(top,textvariable=self.sub,state='readonly',width=15)
        self.subbox.pack(side='left',padx=4)
        entry=tk.Entry(top,textvariable=self.query,bg=CARD,fg=FG,insertbackground=ACCENT,relief='flat')
        entry.pack(side='left',fill='x',expand=True,ipady=6,padx=4)
        button(top,'清空搜索',lambda:self.query.set(''))
        self.status=tk.Label(bar(),bg=BG,fg='#afc2d4')
        self.status.pack(side='left')
        self.grid=tk.Frame(w,bg=BG)
        self.grid.pack(fill='both',expand=True,padx=12)
        self.cells=[]
        for i in range(36):
            row,col=divmod(i,6)
            self.grid.rowconfigure(row,weight=1,uniform='r')
            self.grid.columnconfigure(col,weight=1,uniform='c')
            b=tk.Button(self.grid,bg=CARD,fg=FG,activebackground=ACCENT,relief='flat',
                        font=('Microsoft YaHei UI',-13),cursor='hand2',command=lambda i=i:self.pick(i))
            b.grid(row=row,column=col,sticky='nsew',padx=3,pady=3)
            b.bind('<Enter>',lambda e,i=i:self.hint(i))
            self.cells.append(b)
        nav=bar()
        button(nav,'上一页',lambda:self.move(-1))
        button(nav,'下一页',lambda:self.move(1))
        self.info=tk.Label(nav,bg=BG,fg=ACCENT,anchor='w',height=2,justify='left',wraplength=510)
        self.info.pack(side='left',fill='x',expand=True,padx=6)
        self.draft=tk.Text(w,height=4,bg=CARD,fg=FG,insertbackground=ACCENT,wrap='word',
                           padx=8,pady=6,relief='flat',undo=True)
        self.draft.pack(fill='x',padx=15)
        self.draft.insert('1.0',self.target.get('1.0','end-1c'))
        bot=bar()
        button(bot,'撤销选词',self.undo)
        button(bot,'写入'+title,self.apply,True,'right')
        button(bot,'取消',w.destroy,False,'right')
        tk.Label(bot,text='点击追加 · 可在上方编辑草稿',bg=BG,fg='#afc2d4').pack(side='left',padx=8)
        group.bind('<<ComboboxSelected>>',self.categories)
        self.subbox.bind('<<ComboboxSelected>>',self.refresh)
        self.query.trace_add('write',self.delay)
        w.bind('<Escape>',lambda e:w.destroy())
        w.bind('<Control-Return>',lambda e:self.apply())
        self.categories()
        saved=app.drafts.get(key)
        if saved:
            self.group.set(saved['group'])
            self.categories()
            self.sub.set(saved['sub'])
            self.query.set(saved['query'])
            if self.timer:self.win.after_cancel(self.timer)
            self.refresh()
            self.move(saved['page'])
            self.replace(saved['text'])
        def closed(e):
            if e.widget==w:
                app._picker=None
                app.drafts.pop(key,None)
        w.bind('<Destroy>',closed)
        entry.focus_set()

    def categories(self,*args):
        subs=dict.fromkeys(r[3] for r in self.rows if r[2]==self.group.get() and r[3])
        self.subbox['values']=['全部分组',*subs]
        self.subbox.current(0)
        self.refresh()

    def delay(self,*args):
        if self.timer:self.win.after_cancel(self.timer)
        self.timer=self.win.after(160,self.refresh)

    def refresh(self,*args):
        group,sub,q=self.group.get(),self.sub.get(),norm(self.query.get())
        rows=self.styles if group=='CSV 方案' else self.rows
        self.matches=[r for r in rows if (group=='全部标签' or group in (r[2],r[4]))
                      and (sub=='全部分组' or sub==r[3]) and q in r[5]]
        if q:self.matches.sort(key=lambda r:q not in (norm(r[0]),norm(r[1])))
        self.page=0
        self.move(0)

    def move(self,delta):
        pages=max(1,(len(self.matches)+35)//36)
        self.page=max(0,min(pages-1,self.page+delta))
        self.shown=self.matches[self.page*36:self.page*36+36]
        self.status.config(text=f'{len(self.matches):,} 项    ·    {self.page+1} / {pages} 页    ·    可搜中文、英文和别名，搜索范围为当前分类')
        self.info.config(text='' if self.shown else '无匹配项，试试切换到全部标签')
        for i,b in enumerate(self.cells):
            if i>=len(self.shown):
                b.grid_remove()
                continue
            tag,label,g,*_=self.shown[i]
            b.config(text=(label or g)[:10]+'\n'+tag[:18],bg='#243c40' if i//6%2==0 else CARD)
            b.grid()

    def hint(self,i):
        if i<len(self.shown):
            t,z,*_=self.shown[i]
            self.info.config(text=(z+'  ·  '+t)[:115])

    def pick(self,i):
        tag,label,g,*_=self.shown[i]
        old=self.draft.get('1.0','end-1c')
        if g=='CSV 方案' and '{prompt}' in tag:
            new=tag.replace('{prompt}',old)
        else:
            if g!='CSV 方案':
                tag=re.sub(r'(?<!\\)([()])',r'\\\1',tag)
            if norm(tag) in {norm(v) for v in old.split(',')} or old.rstrip(' ,').endswith(tag.rstrip(' ,')) and g=='CSV 方案':
                self.info.config(text='已添加该项')
                return
            new=old.rstrip()+(' ' if old.rstrip().endswith(',') else ', ' if old.strip() else '')+tag.strip(' ,')
        self.history.append(old)
        self.replace(new)

    def replace(self,value):
        self.draft.delete('1.0','end')
        self.draft.insert('1.0',value)
        self.draft.see('end')

    def undo(self):
        if self.history:self.replace(self.history.pop())

    def apply(self):
        self.target.edit_separator()
        self.target.delete('1.0','end')
        self.target.insert('1.0',self.draft.get('1.0','end-1c'))
        self.target.edit_separator()
        self.win.destroy()
