"""Standalone tiled local upscale. Uses only Forge's installed runtime and weights."""
import sys,math
import torch,numpy as np
from PIL import Image
from spandrel import ModelLoader
def upscale(src,dst,model,f):
 dev='cuda' if torch.cuda.is_available() else 'cpu'
 sd=torch.load(model,map_location='cpu',weights_only=True)
 net=ModelLoader().load_from_state_dict(sd).eval().to(dev)
 if dev=='cuda' and net.supports_half:net.half()
 dtype=next(net.model.parameters()).dtype
 im=Image.open(src).convert('RGB')
 w,h=im.size
 out=Image.new('RGB',(round(w*f),round(h*f)))
 block=192;pad=24
 with torch.inference_mode():
  for y in range(0,h,block):
   for x in range(0,w,block):
    x2=min(w,x+block);y2=min(h,y+block)
    a=max(x-pad,0);b=max(y-pad,0)
    crop=np.array(im.crop((a,b,min(w,x2+pad),min(h,y2+pad))))
    t=torch.from_numpy(crop).permute(2,0,1)[None].to(dev,dtype)/255.
    v=net(t)[0].float().clamp(0,1).mul(255).round().byte().permute(1,2,0).cpu().numpy()
    scale=net.scale
    box=tuple(z*scale for z in (x-a,y-b,x2-a,y2-b))
    dest=(round(x*f),round(y*f),round(x2*f),round(y2*f))
    tile=Image.fromarray(v).resize((dest[2]-dest[0],dest[3]-dest[1]),Image.Resampling.LANCZOS,box=box)
    out.paste(tile,dest)
 out.save(dst)
 print(dev,out.size)
if __name__=='__main__':upscale(sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]))
