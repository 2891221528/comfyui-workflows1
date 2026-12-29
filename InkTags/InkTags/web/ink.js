import {app} from "../../scripts/app.js";
import {api} from "../../scripts/api.js";
app.registerExtension({name:"InkTags.Local",setup(){
const host=document.createElement('div'),root=host.attachShadow({mode:'open'});
document.body.append(host);
root.innerHTML=`<style>
*{box-sizing:border-box;font:14px "Microsoft YaHei UI",sans-serif;color:inherit}
button,select,input,textarea{background:#242831;border:1px solid #ffffff12;border-radius:9px;padding:9px 13px;outline:none}
button{cursor:pointer;transition:background .15s}button:hover,button.on{background:#23423f;color:#91efda;border-color:#548d84}
:focus-visible,textarea:focus{border-color:#69cbbb}
#launch{position:fixed;bottom:21px;right:80px;z-index:990;background:#163b37;color:#9bf5df;box-shadow:0 5px 22px #0005;border-color:#41776e}
dialog{width:min(1180px,95vw);height:min(850px,92vh);background:#13161d;border:1px solid #393e47;border-radius:19px;padding:0;color:#e6eaf1;box-shadow:0 24px 90px #0009}
dialog[open]{display:flex;flex-direction:column}dialog::backdrop{background:#03060aae;backdrop-filter:blur(5px)}
header,footer,.bar{display:flex;gap:9px;align-items:center;padding:15px 21px}
header{background:linear-gradient(115deg,#193432,#1a202c 55%,#292239);border-bottom:1px solid #ffffff12}
strong{font-size:19px;font-weight:700;letter-spacing:1px;color:#adf5de}small,#status{color:#99a9b9;font-size:12px}
.grow{flex:1;min-width:0}select{max-width:44%}
textarea{margin:16px 20px 0;min-height:88px;resize:vertical;background:#0e1117;line-height:1.7}
#chips{padding:10px 20px;max-height:97px;overflow:auto;display:flex;gap:5px;flex-wrap:wrap;min-height:42px}
#chips button{padding:5px 9px;background:#243334;color:#afe5d7;font-size:13px}
main{display:flex;flex:1;min-height:0;border-block:1px solid #ffffff13}
nav{overflow:auto;width:155px;background:#181c24;padding:10px}
nav button{width:100%;text-align:left;margin:2px 0;background:none;border-color:transparent}
nav button:first-child{color:#f2c282}nav button:last-child{color:#f29fae}
section{display:flex;flex-direction:column;min-width:0;flex:1}
#grid{overflow:auto;padding:0 18px 16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(164px,1fr));gap:9px;align-content:start}
article{background:linear-gradient(140deg,#242a35,#1d2129);border:1px solid #ffffff0e;border-radius:11px;cursor:pointer;padding:12px;position:relative;overflow:hidden;min-height:75px}
article:hover{border-color:#67cbb3;background:#223538}
article b,article small{display:block;text-overflow:ellipsis;overflow:hidden;white-space:nowrap;line-height:1.7}
article b{font-weight:600;margin-right:20px}
article button{position:absolute;right:5px;top:6px;padding:3px 6px;color:#ecc28b;background:#20262cbb;border:0}
img{width:100%;height:155px;object-fit:contain;background:#10131a;border-radius:7px}
#apply{background:#8ae3cb;color:#10241f;font-weight:bold}
footer{background:#191d25}#status{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
*{scrollbar-width:thin;scrollbar-color:#414755 transparent}
@media(max-width:750px){nav{width:112px}header,footer,.bar{padding:8px;flex-wrap:wrap}header small{display:none}}
</style>
<button id="launch">✦  词库</button>
<dialog><header><strong>✦ 墨笺</strong><small>INK TAGS　/　本地提示词</small><span class="grow"></span><select id="target"></select><button id="close">✕</button></header>
<textarea placeholder="输入中文或英文，用逗号分隔。点击下方词卡添加到草稿"></textarea>
<div id="chips"></div>
<main><nav></nav><section><div class="bar"><input class="grow" id="q" placeholder="搜索中文、英文或别名"><select id="sub"></select><button id="all">搜全部词库</button><button id="refresh">刷新图库</button></div><div id="grid"></div></section></main>
<footer><span id="status" class="grow"></span><button id="undo">撤销</button><button id="cn">中文释义</button><button id="en">标签转英文</button><button id="copy">复制</button><button id="apply">应用到节点 ↗</button></footer></dialog>`;
const $=s=>root.querySelector(s),dlg=$('dialog'),box=$('textarea'),grid=$('#grid'),target=$('#target'),q=$('#q'),sub=$('#sub'),msg=t=>$('#status').textContent=t;
const make=(parent,tag,label,click)=>{const el=document.createElement(tag);el.textContent=label;parent.append(el);if(click)el.onclick=click;return el};
let data=[],lib=null,cat='人物',dict=new Map(),zh=new Map(),fav=new Set(JSON.parse(localStorage.inkStars||'[]')),targets=[],history=[],active,cn=true,timer;
const norm=t=>t.toLowerCase().replaceAll('_',' ').replace(/\\([()])/g,'$1').trim();
const plain=t=>t.replace(/^\((.*):[\d.]+\)$/,'$1');
const english=t=>t.replace(/(?<!\\)([()])/g,'\\$1');
const parts=()=>box.value.split(/[,，\n]+/).map(t=>t.trim()).filter(Boolean);
function change(v){history.push(box.value);box.value=v;chips()}
function chips(){
 const row=$('#chips');row.replaceChildren();
 const list=parts();
 list.forEach((t,i)=>{
 let base=plain(t),r=dict.get(norm(base)),w=Number(t.match(/:([\d.]+)\)$/)?.[1]||1);
 const b=make(row,'button',(cn&&r?.[1]||base)+(w!==1?' ×'+w:'')+'  ×',()=>{list.splice(i,1);change(list.join(', '))});
 b.title=t+' · 点击删除 / 滚轮调权重 / 拖动排序';
 b.onwheel=e=>{e.preventDefault();w=Math.max(.1,Math.min(3,Math.round((w-Math.sign(e.deltaY)*.1)*10)/10));list[i]=w===1?base:'('+base+':'+w+')';change(list.join(', '))};
 b.draggable=true;b.ondragstart=e=>e.dataTransfer.setData('application/x-ink',String(i));b.ondragover=e=>e.preventDefault();b.ondrop=e=>{e.preventDefault();let j=e.dataTransfer.getData('application/x-ink');if(j!==''){list.splice(i,0,list.splice(+j,1)[0]);change(list.join(', '))}};
 });
}
function append(t){if(!t)return msg('没有可用触发词');change([box.value.trim().replace(/[,，]$/,''),t].filter(Boolean).join(', '))}
const galleries=['Forge 收藏','出图','模型'];
async function choose(c){
 cat=c;q.value='';sub.replaceChildren(new Option('全部分组',''));
 for(const b of $('nav').children)b.classList.toggle('on',b.dataset.cat===cat);
 if(galleries.includes(c)&&!lib){
 grid.replaceChildren();msg('正在读取 Forge 本地图库…');
 try{const res=await api.fetchApi('/inktags/library');if(!res.ok)throw Error();lib=await res.json()}catch{return msg('图库读取失败，请通过 127.0.0.1 打开 ComfyUI')}
 }
 for(const s of new Set(data.filter(r=>r[2]===cat&&r[3]).map(r=>r[3])))sub.add(new Option(s,s));
 sub.hidden=sub.length<2;render()
}
function render(){
 const gal=galleries.includes(cat),needle=norm(q.value);
 let results=gal?(lib||[]).filter(r=>cat.endsWith(r[0])&&(!needle||norm(r.slice(1,4).join(' ')).includes(needle))):data.filter(r=>
 (cat==='全部'||cat===r[2]||cat===r[5]||(cat==='★ 我的收藏'&&fav.has(r[0])))&&(!sub.value||sub.value===r[3])&&(!needle||r.key.includes(needle)));
 if(needle&&!gal)results.sort((a,b)=>Number(zh.get(needle)===b[0]||b[1]===needle||norm(b[0])===needle)-Number(zh.get(needle)===a[0]||a[1]===needle||norm(a[0])===needle));
 msg(cat+'  ·  '+results.length.toLocaleString()+' 项　'+(gal?'点击追加，↙ 替换草稿':'点击添加 · 滚轮调权重'));
 grid.replaceChildren();grid.scrollTop=0;let n=0;
 function more(){
 grid.querySelector('.more')?.remove();
 for(const r of results.slice(n,n+80)){
 let [t,z,g,s,k]=r;
 const el=make(grid,'article','',()=>append(gal?g:english(t)));
 if(gal){
 if(k){const im=make(el,'img','');im.loading='lazy';im.src=api.apiURL('/inktags/image/'+k)}
 make(el,'b',z);make(el,'small',g||'仅预览');el.title=g;
 if(g)make(el,'button','↙',e=>{e.stopPropagation();change(g)}).title='替换草稿';
 if(s){const b=make(el,'button','反向',e=>{e.stopPropagation();change(s)});b.style.top='36px';b.title='使用反向提示词'}
 }else{
 make(el,'b',z||t);make(el,'small',z?t:s||g);el.title=[t,z,s,k].filter(Boolean).join('\n');
 make(el,'button',fav.has(t)?'★':'☆',e=>{e.stopPropagation();if(fav.has(t))fav.delete(t);else fav.add(t);localStorage.inkStars=JSON.stringify([...fav]);e.target.textContent=fav.has(t)?'★':'☆';if(cat==='★ 我的收藏')render()})
 }
 }
 n+=80;if(n<results.length)make(grid,'button','加载更多 ↓',more).className='more'
 }more()
}
function load(){active=targets[+target.value];box.value=active?.w.value||'';history=[];chips()}
target.onchange=()=>{if(box.value!==(active?.w.value||'')&&!confirm('切换节点将舍弃未应用的草稿，继续吗？')){target.value=String(targets.indexOf(active));return}load()};
$('#launch').onclick=async()=>{
 target.replaceChildren();targets=[];
 for(const node of app.graph._nodes||[])for(const w of node.widgets||[]){
 if(typeof w.value==='string'&&(w.type==='customtext'||w.inputEl?.tagName==='TEXTAREA'||/^(text|positive|negative|prompt|positive_prompt|negative_prompt)$/i.test(w.name))){
 target.add(new Option('#'+node.id+'  '+node.title+' · '+w.name,String(targets.length)));targets.push({node,w})
 }}
 let i=targets.findIndex(x=>app.canvas.selected_nodes?.[x.node.id]);if(i>=0)target.selectedIndex=i;
 load();dlg.showModal();
 if(!data.length){
 msg('正在载入本地词库…');
 try{data=await (await api.fetchApi('/inktags/tags')).json()}catch{return msg('词库加载失败，请重启 ComfyUI')}
 for(const r of data){r.key=norm([r[0],r[1],r[4]].join(' '));dict.set(norm(r[0]),r);if(r[1]&&!zh.has(r[1]))zh.set(r[1],r[0])}
 for(const [color,en] of Object.entries({白:'white',黑:'black',金:'blonde',蓝:'blue',绿:'green',红:'red',粉:'pink',银:'silver',紫:'purple',棕:'brown',灰:'grey'})){
 for(const [suffix,word] of [['发','hair'],['眼','eyes'],['瞳','eyes']]){
 const r=dict.get(en+' '+word);if(r){zh.set(color+suffix,r[0]);r.key+=' '+color+suffix}
 }}
 for(const c of new Set(['★ 我的收藏',...galleries,'全部','角色','姿势',...data.map(r=>r[2]),'NSFW']))make($('nav'),'button',c,()=>choose(c)).dataset.cat=c;
 chips()
 }
 choose(cat)
};
$('#close').onclick=()=>dlg.close();
$('#refresh').onclick=()=>{lib=null;choose(galleries.includes(cat)?cat:'出图')};
$('#all').onclick=async()=>{const v=q.value;await choose('全部');q.value=v;render()};
q.oninput=()=>{clearTimeout(timer);timer=setTimeout(render,140)};sub.onchange=render;box.oninput=chips;
$('#undo').onclick=()=>{if(history.length)box.value=history.pop();chips()};
$('#cn').onclick=()=>{cn=!cn;chips()};
$('#en').onclick=()=>{let count=0;change(box.value.replace(/[^,，\n]+/g,v=>{let t=plain(v.trim());if(!zh.has(t))return v;count++;return v.replace(t,()=>english(zh.get(t)))}));msg('已转换 '+count+' 个中文标签，未匹配的内容保留原文')};
$('#copy').onclick=async()=>{await navigator.clipboard.writeText(box.value);msg('已复制')};
$('#apply').onclick=()=>{if(!active)return msg('未找到文本节点，可复制草稿');const {w,node}=active;if(app.graph.getNodeById(node.id)!==node)return msg('工作流已切换，请重新打开面板');w.value=box.value;if(w.inputEl)w.inputEl.value=box.value;w.callback?.(box.value,app.canvas,node);node.setDirtyCanvas(true,true);app.graph.change();msg('已写入 #'+node.id+' · '+w.name)};
}});

