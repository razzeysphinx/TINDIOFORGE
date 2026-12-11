"use strict";
(() => {
const descriptions={
"exploded-view":"Image divided into three independently displaced layers.",
"before-after-hero":"Compare two images with a keyboard-accessible reveal slider.",
"liquid-distortion":"Scanline displacement distorts the image using a bounded sine wave.",
"venom-button":"An organic, pulsating button-shaped visual study.",
"spiral-gallery":"Image cards positioned along a rotating spiral.",
"particle-portrait":"Image-sampled colored particles reconstruct the source image.",
"image-accordion":"Expand one of up to four image panels.",
"ascii-animation":"Convert image luminance to animated monospace characters.",
"3d-parallax":"Pointer-controlled layered 2.5D image parallax; not a 3D model.",
"dither-explosion":"Ordered Bayer dithering with dispersing pixel blocks."
};
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
function offscreen(w,h){const c=document.createElement("canvas");c.width=w;c.height=h;return c;}
async function mount(root){
 const el=id=>root.querySelector('[data-motion-control="'+id+'"]');
 const canvas=el("stage"),ctx=canvas.getContext("2d",{alpha:false}),W=canvas.width,H=canvas.height;
 const motionPreference=matchMedia("(prefers-reduced-motion: reduce)");
 let images=[],sampleCache=new Map(),progress=Number(el("progress").value)/100,pointer={x:0,y:0},frame=0;
 const settings=()=>({effect:root.dataset.effect,intensity:Number(el("intensity").value)/100,panel:Number(el("panel").value)});
 function stop(){if(frame)cancelAnimationFrame(frame);frame=0;}
 function cover(g,img,x,y,w,h,scale=1,dx=0,dy=0){const factor=Math.max(w/(img.width||img.naturalWidth),h/(img.height||img.naturalHeight))*scale,dw=img.width*factor,dh=img.height*factor;g.save();g.beginPath();g.rect(x,y,w,h);g.clip();g.drawImage(img,x+(w-dw)/2+dx,y+(h-dh)/2+dy,dw,dh);g.restore();}
function source(i){return images[i%images.length];}
function pixels(i,w,h){const key=i+":"+w+":"+h;if(sampleCache.has(key))return sampleCache.get(key);const c=offscreen(w,h),g=c.getContext("2d",{willReadFrequently:true});cover(g,source(i),0,0,w,h);const a=g.getImageData(0,0,w,h).data;sampleCache.set(key,a);return a;}
function color(a,i){return "rgb("+a[i]+","+a[i+1]+","+a[i+2]+")";}
function draw(){
 if(!images.length)return;
 const c=settings(),t=progress,k=c.intensity;ctx.fillStyle="#101c21";ctx.fillRect(0,0,W,H);
 el("effect-description").textContent=descriptions[c.effect]||"";
 switch(c.effect){
 case "exploded-view":{
  const slice=source(0);
  const width=W/3,offset=t*k*105;
  for(let i=0;i<3;i++){const x=i*width;ctx.drawImage(slice,x,0,width,H,x+(i-1)*offset,25*t*k*Math.abs(i-1),width,H-50*t*k*Math.abs(i-1));}break;}
 case "before-after-hero":{
  cover(ctx,source(0),0,0,W,H);ctx.save();ctx.beginPath();ctx.rect(W*t,0,W*(1-t),H);ctx.clip();cover(ctx,source(1),0,0,W,H);ctx.restore();ctx.fillStyle="#fff";ctx.fillRect(W*t-2,0,4,H);break;}
 case "liquid-distortion":{
  const src=source(0);
  for(let y=0;y<H;y+=4){const dx=Math.sin(y*.055+t*Math.PI*4)*k*48*t;ctx.drawImage(src,0,y,W,Math.min(4,H-y),dx,y,W,Math.min(4,H-y));}break;}
 case "venom-button":{
  const x=W/2,y=H/2;ctx.beginPath();for(let i=0;i<=96;i++){const a=i/96*Math.PI*2,r=1+.16*k*Math.sin(a*5+t*Math.PI*2)+.08*k*Math.cos(a*3-t*6),px=x+190*r*Math.cos(a),py=y+72*r*Math.sin(a);i?ctx.lineTo(px,py):ctx.moveTo(px,py);}ctx.closePath();ctx.fillStyle="#a2e8bb";ctx.fill();ctx.fillStyle="#102319";ctx.font="bold 30px system-ui";ctx.textAlign="center";ctx.fillText("VENOM",x,y+10);ctx.textAlign="start";break;}
 case "spiral-gallery":{
  for(let i=0;i<7;i++){const a=i*.95+t*2*Math.PI*k,r=35+i*21,x=W/2+Math.cos(a)*r,y=H/2+Math.sin(a)*r;ctx.save();ctx.translate(x,y);ctx.rotate(a*.28);cover(ctx,source(i),-72,-48,144,96);ctx.strokeStyle="#fff";ctx.strokeRect(-72,-48,144,96);ctx.restore();}break;}
 case "particle-portrait":{
  const cols=70,rows=39,a=pixels(0,cols,rows),step=W/cols;
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const i=(y*cols+x)*4,p=(1-t)*k,dx=Math.sin((x*17+y*7)*.37)*p*100,dy=Math.cos((x*11-y*13)*.31)*p*95;ctx.fillStyle=color(a,i);ctx.beginPath();ctx.arc((x+.5)*step+dx,(y+.5)*H/rows+dy,Math.max(1,step*.38),0,Math.PI*2);ctx.fill();}break;}
 case "image-accordion":{
  const count=Math.min(images.length,4),active=c.panel%count,expanded=count===1?W:W*(.4+.25*k),small=count===1?0:(W-expanded)/(count-1);let x=0;
  for(let i=0;i<count;i++){const width=i===active?expanded:small;cover(ctx,source(i),x,0,width,H);ctx.strokeStyle="#fff";ctx.strokeRect(x,0,width,H);x+=width;}break;}
 case "ascii-animation":{
  const cols=78,rows=38,a=pixels(0,cols,rows),chars=" .:-=+*#%@",cw=W/cols,ch=H/rows;ctx.font=Math.floor(ch)+"px monospace";ctx.textBaseline="top";
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const i=(y*cols+x)*4,l=(a[i]*.2126+a[i+1]*.7152+a[i+2]*.0722)/255,idx=clamp(Math.floor(l*(chars.length-1)+Math.sin(t*6+x*.2)*k),0,chars.length-1);ctx.fillStyle=color(a,i);ctx.fillText(chars[idx],x*cw,y*ch);}break;}
 case "3d-parallax":{
  const px=(pointer.x||((t-.5)*2))*k,py=pointer.y*k;cover(ctx,source(0),0,0,W,H,1.18,px*38,py*28);ctx.save();ctx.globalAlpha=.82;cover(ctx,source(1),W*.24-px*48,H*.2-py*35,W*.52,H*.6,1.1,-px*20,-py*15);ctx.restore();ctx.strokeStyle="#ffffff99";ctx.strokeRect(W*.24-px*48,H*.2-py*35,W*.52,H*.6);break;}
 case "dither-explosion":{
  const cols=72,rows=40,a=pixels(0,cols,rows),bayer=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5],cw=W/cols,ch=H/rows;
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const i=(y*cols+x)*4,l=(a[i]*.2126+a[i+1]*.7152+a[i+2]*.0722)/255,threshold=(bayer[(y%4)*4+x%4]+.5)/16;ctx.fillStyle=l>threshold?"#e6eee9":"#273b35";const f=t*k,dx=(x-cols/2)*f*5+Math.sin(y*17+x)*f*20,dy=(y-rows/2)*f*5;ctx.fillRect(x*cw+dx,y*ch+dy,Math.max(2,cw*(1-f*.6)),Math.max(2,ch*(1-f*.6)));}break;}
 }
 canvas.setAttribute("aria-label",descriptions[c.effect]||"Motion preview");
}

 const originals=Array.from(root.querySelectorAll(".forge-motion-source img"));
 await Promise.all(originals.map(async img=>{await img.decode();}));
 images=originals.map(img=>{const c=offscreen(W,H);cover(c.getContext("2d"),img,0,0,W,H);return c;});
 function setProgress(v){progress=clamp(v,0,1);el("progress").value=Math.round(progress*100);draw();}
 function play(){stop();if(motionPreference.matches||el("reduced").checked){setProgress(1);return;}const start=performance.now(),duration=Number(root.dataset.duration);function tick(now){setProgress((now-start)/duration);if(progress<1)frame=requestAnimationFrame(tick);else frame=0;}frame=requestAnimationFrame(tick);}
 for(const id of ["progress","intensity","panel","reduced"])el(id).addEventListener("input",()=>{stop();progress=Number(el("progress").value)/100;draw();});
 el("play").addEventListener("click",play);el("pause").addEventListener("click",stop);
 canvas.addEventListener("pointermove",e=>{if(root.dataset.effect!=="3d-parallax"||motionPreference.matches||el("reduced").checked)return;const r=canvas.getBoundingClientRect();pointer={x:clamp((e.clientX-r.left)/r.width*2-1,-1,1),y:clamp((e.clientY-r.top)/r.height*2-1,-1,1)};draw();});
 canvas.addEventListener("pointerleave",()=>{pointer={x:0,y:0};draw();});
 motionPreference.addEventListener("change",()=>{stop();draw();});
 draw();el("interactive").hidden=false;root.dataset.ready="true";
}
for(const root of document.querySelectorAll(".forge-site-motion"))mount(root).catch(()=>{root.querySelector('[data-motion-control="effect-description"]').textContent="Interactive preview unavailable; source images remain below.";});
})();
