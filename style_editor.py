import csv, io, os, re, tempfile, shutil
from pathlib import Path
from mojian_engine import HOME
import tkinter as tk
from tkinter import messagebox, simpledialog

def locate(main,name,expected):
    paths=[main]
    if main.name=='styles.csv':
        paths.extend([main.with_name('styles_integrated.csv'),HOME/'poses.csv'])
    for path in paths:
        if not path.exists():continue
        raw=path.read_bytes()
        lines=io.StringIO(raw.decode('utf-8-sig'),newline='').readlines()
        reader=csv.reader(lines)
        header=next(reader,[])
        if 'name' not in header:continue
        while True:
            start=reader.line_num
            row=next(reader,None)
            if row is None:break
            fields=dict(zip(header,row))
            if fields.get('name','').strip()!=name:continue
            pair=tuple(fields.get(k,'').strip() for k in ('prompt','negative_prompt'))
            if not any(pair):continue
            if pair!=expected:raise ValueError('磁盘中的方案已变化，请先重新读取。')
            return path,raw,lines,header,start,reader.line_num,row
    raise ValueError('找不到原方案，请检查当前 CSV。')

def write(record,name,pair,copy=False):
    path,raw,lines,header,start,end,original=record
    if not any(pair):raise ValueError('正反向不能同时为空。')
    if not all(k in header for k in ('name','prompt','negative_prompt')):
        raise ValueError('请使用含 name、prompt、negative_prompt 的 CSV。')
    row=original.copy()+['']*max(0,len(header)-len(original))
    for key,value in zip(('name','prompt','negative_prompt'),(name,*pair)):
        row[header.index(key)]=value
    buf=io.StringIO(newline='')
    csv.writer(buf).writerow(row)
    if copy:
        data=raw+(b'' if raw.endswith((b'\n',b'\r')) else b'\r\n')+buf.getvalue().encode('utf8')
    else:
        encoding='utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf8'
        data=(''.join(lines[:start])+buf.getvalue()+''.join(lines[end:])).encode(encoding)
    commit(path,raw,data)

def commit(path,raw,data,delete=False):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(data)
    try:
        if path.read_bytes()!=raw:raise ValueError('编辑期间 CSV 已变化，请重新读取再编辑。')
        backup=path.with_suffix('.csv.before-edit.bak')
        if delete:backup=path.with_name(path.name+'.deleted-'+tmp.name+'.bak')
        shutil.copyfile(path,backup)
        tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)
    return backup

def editor(app,key):
    listing=app.lists[key]
    ids=listing.curselection()
    if not ids and listing.size()==1:ids=(0,)
    if len(ids)!=1:return messagebox.showinfo('编辑方案','请先选中一条方案。')
    name=listing.get(ids[0])
    try:record=locate(Path(app.v['csv'].get()),name,app.s[name])
    except Exception as e:return messagebox.showerror('编辑方案',str(e))
    bg='#16202c';fg='#e7edf6';mint='#81e0c4'
    w=tk.Toplevel(app.root);w.title('编辑方案 · '+name);w.configure(bg=bg)
    w.geometry('760x590');w.transient(app.root);w.grab_set()
    def line():
        r=tk.Frame(w,bg=bg);r.pack(fill='x',padx=16,pady=5);return r
    def label(r,text,color=fg):
        tk.Label(r,text=text,fg=color,bg=bg,anchor='w').pack(side='left')
    def button(r,text,fn,main=False):
        tk.Button(r,text=text,command=fn,bg=mint if main else '#304155',fg=bg if main else fg,relief='flat',cursor='hand2',padx=12,pady=5).pack(side='right',padx=4)
    bar=line();label(bar,name,mint);label(bar,'   /   '+record[0].name)
    footer=line();footer.pack_configure(side='bottom')
    label(footer,'改动从下一批生效')
    boxes=[]
    for title,color,value in zip(['正向提示词','反向提示词'],[mint,'#ffa7ac'],app.s[name]):
        label(line(),title,color)
        x=tk.Text(w,height=5,wrap='word',undo=True,bg='#0e1722',fg=fg,insertbackground=mint,relief='flat',padx=8,pady=8)
        x.pack(fill='both',expand=True,padx=16);x.insert('1.0',value);boxes.append(x)
    bar=line();label(bar,'LoRA 权重   ·   也可直接编辑上方文本',mint)
    sliders=line()
    pattern=re.compile(r'<lora:([^:<>]+):([-+]?(?:\d+\.?\d*|\.\d+))>',re.I)
    def refresh():
        for item in sliders.winfo_children():item.destroy()
        x=boxes[0]
        for i,m in enumerate(list(pattern.finditer(x.get('1.0','end-1c')))[:4]):
            r=tk.Frame(sliders,bg=bg);r.pack(fill='x')
            label(r,m[1][:35])
            def change(v,i=i,tag=m[1]):
                matches=list(pattern.finditer(x.get('1.0','end-1c')))
                if i>=len(matches) or matches[i][1]!=tag:return
                a,b=matches[i].span(2)
                if float(v)!=float(matches[i][2]):
                    x.replace(f'1.0+{a}c',f'1.0+{b}c',f'{float(v):g}')
            scale=tk.Scale(r,from_=-2,to=2,resolution=.05,orient='horizontal',bg=bg,fg=mint,troughcolor='#344759',highlightthickness=0,bd=0)
            scale.weight=tk.DoubleVar(value=float(m[2]));scale.configure(variable=scale.weight);scale.weight.trace_add("write",lambda *_,s=scale,fn=change:fn(s.weight.get()));scale.pack(side='right',fill='x',expand=True)
    button(bar,'刷新滑条',refresh);refresh()
    def save(copy=False):
        new=name
        if copy:
            new=(simpledialog.askstring('另存为','新方案名称',parent=w) or '').strip()
            if not new:return
            if new in app.s or new.startswith('#'):return messagebox.showwarning('另存为','请换一个有效且不重名的名称',parent=w)
        pair=tuple(x.get('1.0','end-1c').strip() for x in boxes)
        try:write(record,new,pair,copy)
        except Exception as e:return messagebox.showerror('保存失败',str(e),parent=w)
        app.reload()
        if copy:app.v['search'].set(new)
        app.log('已保存方案 · '+new+'，下批生效')
        w.destroy()
    def delete():
        path,raw,lines,_,start,end,_=record
        msg=f'确认删除「{name}」？\n\n来源：{path}\n\n将从此文件和当前固定方案、自选池移除。删除前会保留独立备份。其他文件中的同名方案不受影响。'
        if not messagebox.askyesno('删除方案',msg,parent=w,icon='warning',default='no'):return
        encoding='utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf8'
        data=''.join(lines[:start]+lines[end:]).encode(encoding)
        try:backup=commit(path,raw,data,True)
        except Exception as ex:return messagebox.showerror('删除失败',str(ex),parent=w)
        for k in ('fixed','pool'):
            box=app.lists[k]
            for index in reversed(range(box.size())):
                if box.get(index)==name:box.delete(index)
        app.reload()
        app.log('已删除 '+name+'，备份：'+str(backup))
        if name in app.s:app.log('其他来源仍有同名方案：'+name)
        w.destroy()
    tk.Button(footer,text='删除方案',command=delete,bg='#522e39',fg='#ffb3b8',relief='flat',cursor='hand2',padx=10,pady=5).pack(side='left',padx=10)
    button(footer,'保存修改',save,True);button(footer,'另存为',lambda:save(True));button(footer,'取消',w.destroy)
    w.bind('<Control-s>',lambda e:save())
    w.bind('<Escape>',lambda e:w.destroy())
    return w


