"""Forge tab. The desktop client and this adapter use the same batch engine."""
import gzip
import tempfile
import importlib.util
import json
import threading
from pathlib import Path
from functools import lru_cache
import gradio as gr
from modules import script_callbacks, shared, sd_samplers, sd_schedulers

HOME = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('mojian_core', HOME/'mojian_engine.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
stop = threading.Event()
lock = threading.Lock()

@lru_cache(maxsize=1)
def tags():
    with gzip.open(HOME/'tags.gz','rt',encoding='utf8') as f:
        return [(r[0],r[1],r[2],r[5],' '.join([r[0],r[1],r[4]]).lower().replace('_',' ')) for r in json.load(f)]

def search(q,cat,page):
    q=q.strip().lower().replace('_',' ')
    matches=[r for r in tags() if (cat=='全部' or cat in r[2:4]) and q in r[4]]
    if q:matches.sort(key=lambda r:q not in (r[0].lower().replace('_',' '),r[1].lower()))
    pages=max(1,(len(matches)+59)//60)
    page=max(1,min(int(page),pages))
    choices=[(f'{z or g} · {t}',t) for t,z,g,_,_ in matches[(page-1)*60:page*60]]
    return gr.update(choices=choices,value=[],label=f'{len(matches)} 项 · 第 {page}/{pages} 页'),page

def append(old,items):
    for tag in items:
        tag=core.re.sub(r'(?<!\\)([()])',r'\\\1',tag)
        if tag not in [x.strip() for x in old.split(',')]:old=core.merge(old,tag)
    return old,gr.update(value=[])

def tab():
    styles=core.readstyles(core.ROOT/'styles.csv')
    groups=list(dict.fromkeys(n[3:].split('·')[0] for n in styles if n.startswith('姿势｜')))
    fields={}
    with gr.Blocks(analytics_enabled=False) as ui:
        gr.Markdown('## 墨笺　/　ForgeDesk\n使用当前模型 · 先预览，再生成 · 图片保存到 outputs/ForgeDesk')
        def select(key,label,options,multi=False):
            fields[key]=gr.Dropdown(choices=options,label=label,multiselect=multi,value=core.DEFAULT[key])
        def slide(key,label,lo,hi,step=1):
            fields[key]=gr.Slider(lo,hi,value=float(core.DEFAULT[key]) if step<1 else int(core.DEFAULT[key]),step=step,label=label)
        with gr.Row():
            with gr.Column(scale=6):
                fields['prompt']=gr.Textbox(label='固定正向',lines=4)
                fields['negative']=gr.Textbox(label='固定反向',lines=2)
                with gr.Accordion('中英文词库 · 勾选后写入',open=False):
                    with gr.Row():
                        q=gr.Textbox(label='搜索中文、英文、别名')
                        cat=gr.Dropdown(['全部','人物','服饰','表情动作','姿势','角色','场景','镜头','画面','环境','反向提示词','NSFW'],value='全部',label='分类')
                        page=gr.Number(label='页码',precision=0,value=1,minimum=1)
                    find=gr.Button('搜索 / 跳转')
                    result=gr.CheckboxGroup(choices=[],label='搜索结果')
                    with gr.Row():
                        for key,title in [('prompt','追加正向'),('negative','追加反向')]:
                            gr.Button(title).click(append,[fields[key],result],[fields[key],result],queue=False)
                    find.click(search,[q,cat,page],[result,page])
                    for event in [q.submit,cat.change]:
                        event(lambda x,y:search(x,y,1),[q,cat],[result,page])
                select('fixed','固定叠加方案',list(styles),True)
                with gr.Row():
                    select('mode','抽取模式',['分类随机','自选随机','自选顺序','仅固定'])
                    select('group','姿势分类',['全部姿势']+groups)
                select('pool','自选池',list(styles),True)
                with gr.Accordion('组合与随机策略',open=False):
                    for k,t in [('actors','角色'),('scenes','场景'),('angles','镜头')]:
                        fields[k]=gr.Textbox(label=t+' · 每行一项，支持 @方案名',lines=2)
                    select('rotation','轮换',['每组随机','逐行配对','组合遍历'])
                    select('seedmode','种子策略',['按主界面','逐张递增','整批同种'])
                    fields['shuffle']=gr.Textbox(label='抽取编号 · 可留空')
                    slide('delay','间隔秒',0,3600)
            with gr.Column(scale=5):
                with gr.Row():
                    select('sampler','采样器',[x.name for x in sd_samplers.all_samplers] or core.SAMPLERS)
                    select('scheduler','调度器',[x.label for x in sd_schedulers.schedulers])
                with gr.Row():
                    slide('steps','步数',1,100)
                    slide('cfg','CFG',0.1,30,.1)
                with gr.Row():
                    slide('width','宽',256,2048,8)
                    slide('height','高',256,2048,8)
                with gr.Row():
                    slide('amount','张数',1,400)
                    fields['seed']=gr.Number(label='种子 · -1 随机',value=-1,precision=0)
                with gr.Row():
                    select('up','独立放大',['Anime6B','4x-UltraSharp','本机 Lanczos'])
                    slide('factor','倍率 · 1 关闭',1,4,.05)
                fields['refine']=gr.Checkbox(label='放大后二次细化',value=False)
                with gr.Row():
                    slide('noise','降噪',.01,1,.01)
                    slide('hrsteps','高清步数',1,80)
                    slide('hrcfg','高清 CFG',.1,30,.1)
                with gr.Row():
                    preview=gr.Button('预览整批')
                    generate=gr.Button('开始生成',variant='primary')
                    cancel=gr.Button('停止后续')
                status=gr.Textbox(label='批次记录',lines=5,interactive=False)
                gallery=gr.Gallery(label='最近 12 张 · 全部保存至磁盘',columns=3,height=320)
                with gr.Accordion('仅放大已有图片',open=False):
                    source=gr.Image(type='pil',label='选择图片')
                    enlarge=gr.Button('单独放大并保存')
        state=gr.State(None)
        def config(values):
            c=core.DEFAULT.copy()
            c.update((k,v) for k,v in zip(fields,values) if v is not None)
            for k in ['seed','amount','width','height','steps','hrsteps']:c[k]=int(c[k])
            c['port']=getattr(shared.cmd_opts,'port',None) or getattr(getattr(shared,'demo',None),'server_port',None) or 7860
            return c
        def plan(*values):
            c=config(values)
            jobs=core.build(c,styles)
            return '\n\n'.join(f'{i} · {seed} · {" + ".join(names)}\n{p}\n反向 {n}' for i,(p,n,names,seed) in enumerate(jobs,1)),(c,jobs)
        def execute(saved,*values):
            c=config(values)
            if saved and saved[0]==c:c['_jobs']=saved[1]
            if not lock.acquire(False):raise gr.Error('墨笺已有任务运行中')
            stop.clear()
            logs=[];images=[]
            def emit(k,v):
                (images if k=='image' else logs).append(v)
            try:
                core.run(c,styles,None,stop,emit)
            except Exception as ex:logs.append('任务停止 · '+str(ex))
            finally:lock.release()
            return '\n'.join(logs[-40:]),images[-12:],None
        def zoom(image,up,factor):
            if image is None or factor<=1:raise gr.Error('请选择图片和大于 1 的倍率')
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'input.png'
                image.save(path)
                logs=[];images=[]
                core.run(dict(core.DEFAULT,up=up,factor=factor),{},[path],threading.Event(),
                         lambda k,v:(images if k=='image' else logs).append(v))
                return '\n'.join(logs),images
        preview.click(plan,list(fields.values()),[status,state])
        generate.click(execute,[state,*fields.values()],[status,gallery,state])
        cancel.click(lambda:stop.set(),None,None,queue=False)
        enlarge.click(zoom,[source,fields['up'],fields['factor']],[status,gallery])
    return [(ui,'墨笺','mojian_forgedesk')]

script_callbacks.on_ui_tabs(tab)


