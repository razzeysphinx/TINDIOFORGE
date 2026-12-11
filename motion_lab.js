"use strict";
(() => {
const el=id=>document.getElementById(id);
const canvas=el("stage"),ctx=canvas.getContext("2d",{alpha:false}),W=canvas.width,H=canvas.height;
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
let images=[],encoded=[],sampleCache=new Map(),frame=0,start=0,progress=.5,pointer={x:0,y:0},generation=0;
const motionPreference=matchMedia("(prefers-reduced-motion: reduce)");
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
function settings(){return {effect:el("effect").value,duration:clamp(Number(el("duration").value)||1200,200,5000),intensity:Number(el("intensity").value)/100,progress,panel:Number(el("panel").value),reduced:el("reduced").checked};}
function stop(){if(frame)cancelAnimationFrame(frame);frame=0;}
function offscreen(w,h){const c=document.createElement("canvas");c.width=w;c.height=h;return c;}
function demo(i){const c=offscreen(W,H),g=c.getContext("2d"),pal=[["#064e3b","#f5d0a9"],["#164e63","#facc15"],["#581c87","#fda4af"],["#7c2d12","#bfdbfe"]][i];const grad=g.createLinearGradient(0,0,W,H);grad.addColorStop(0,pal[0]);grad.addColorStop(1,pal[1]);g.fillStyle=grad;g.fillRect(0,0,W,H);for(let k=0;k<9;k++){g.fillStyle=k%2?"#ffffff42":"#0b172a50";g.beginPath();g.arc(100+k*88,100+Math.sin(k+i)*85,35+k*5,0,Math.PI*2);g.fill();}g.fillStyle="#fff";g.font="bold 48px system-ui";g.fillText("FORGE "+(i+1),32,H-45);return c;}
function reset(){generation++;stop();images=[demo(0),demo(1),demo(2),demo(3)];encoded=[];sampleCache.clear();el("images").value="";el("media-status").textContent="Using original procedural demo images.";draw();}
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
  const img=source(0),slice=offscreen(W,H),g=slice.getContext("2d");cover(g,img,0,0,W,H);
  const width=W/3,offset=t*k*105;
  for(let i=0;i<3;i++){const x=i*width;ctx.drawImage(slice,x,0,width,H,x+(i-1)*offset,25*t*k*Math.abs(i-1),width,H-50*t*k*Math.abs(i-1));}break;}
 case "before-after-hero":{
  cover(ctx,source(0),0,0,W,H);ctx.save();ctx.beginPath();ctx.rect(W*t,0,W*(1-t),H);ctx.clip();cover(ctx,source(1),0,0,W,H);ctx.restore();ctx.fillStyle="#fff";ctx.fillRect(W*t-2,0,4,H);break;}
 case "liquid-distortion":{
  const src=offscreen(W,H);cover(src.getContext("2d"),source(0),0,0,W,H);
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
function setProgress(value){progress=clamp(value,0,1);el("progress").value=Math.round(progress*100);draw();}
function play(){stop();if(motionPreference.matches||el("reduced").checked){setProgress(1);return;}start=performance.now();const duration=settings().duration;function tick(now){setProgress((now-start)/duration);if(progress<1)frame=requestAnimationFrame(tick);else frame=0;}frame=requestAnimationFrame(tick);}
async function decode(file){if(!["image/png","image/jpeg","image/webp"].includes(file.type)||file.size>6*1024*1024)throw Error("Use PNG, JPEG or WebP images up to 6 MB each.");const bitmap=await createImageBitmap(file);try{if(bitmap.width*bitmap.height>16000000||bitmap.width<1||bitmap.height<1)throw Error("Image dimensions exceed the 16-megapixel limit.");const c=offscreen(W,H),g=c.getContext("2d");g.fillStyle="#101c21";g.fillRect(0,0,W,H);cover(g,bitmap,0,0,W,H);return c;}finally{bitmap.close();}}
async function loadFiles(files){const stamp=++generation;stop();if(!files.length)return;if(files.length>4)throw Error("Select no more than four images.");const decoded=await Promise.all(files.map(decode));if(stamp!==generation)return;images=decoded;encoded=decoded.map(c=>c.toDataURL("image/png"));sampleCache.clear();el("media-status").textContent=decoded.length+" local image(s) ready. Original files were not transmitted.";draw();}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
async function exportOffline(){
 const clone=document.documentElement.cloneNode(true);const code=clone.querySelector("#lab-code"),original=el("lab-code");
 const sourceCode=original.getAttribute("src")?await (await fetch("/motion-lab.js")).text():original.textContent;
 code.removeAttribute("src");code.removeAttribute("defer");code.textContent=sourceCode.replace(/<\/script/gi,"<\\/script");
 const old=clone.querySelector("#motion-bootstrap");if(old)old.remove();
 const config=document.createElement("script");config.id="motion-bootstrap";config.textContent="window.FORGE_MOTION_EXPORT="+JSON.stringify({settings:settings(),images:encoded}).replace(/</g,"\\u003c")+";";
 code.before(config);clone.querySelector("#return-link").remove();clone.querySelector("#export-status").textContent="";
 const prior=clone.querySelector("meta[http-equiv='Content-Security-Policy']");if(prior)prior.remove();
 const policy=document.createElement("meta");policy.httpEquiv="Content-Security-Policy";policy.content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'";
 clone.querySelector("head").prepend(policy);
 download(new Blob(["<!doctype html>",clone.outerHTML],{type:"text/html"}),"forge-motion-lab.html");
 el("export-status").textContent="Offline interactive HTML exported.";
}
async function boot(){reset();const config=window.FORGE_MOTION_EXPORT;if(!config)return;
 const s=config.settings||{};if(descriptions[s.effect])el("effect").value=s.effect;el("duration").value=clamp(Number(s.duration)||1200,200,5000);el("intensity").value=clamp(Number(s.intensity)*100||0,0,100);el("panel").value=String(clamp(Number(s.panel)||0,0,3));el("reduced").checked=s.reduced===true;
 if(Array.isArray(config.images)&&config.images.length&&config.images.length<=4){const decoded=await Promise.all(config.images.map(async data=>{if(typeof data!=="string"||!data.startsWith("data:image/png;base64,")||data.length>5000000)throw Error("Invalid embedded image");const image=new Image();image.src=data;await image.decode();const c=offscreen(W,H);cover(c.getContext("2d"),image,0,0,W,H);return c;}));images=decoded;encoded=config.images;sampleCache.clear();el("media-status").textContent=images.length+" embedded local image(s).";}
 setProgress(clamp(Number(s.progress)||0,0,1));
}
el("images").addEventListener("change",()=>loadFiles(Array.from(el("images").files)).catch(e=>{el("media-status").textContent=e.message;}));
el("reset-images").addEventListener("click",reset);
for(const id of ["effect","intensity","panel","duration","reduced"])el(id).addEventListener("input",()=>{stop();draw();});
el("progress").addEventListener("input",()=>{stop();setProgress(Number(el("progress").value)/100);});
el("play").addEventListener("click",play);el("pause").addEventListener("click",stop);
canvas.addEventListener("pointermove",e=>{if(el("effect").value!=="3d-parallax"||el("reduced").checked||motionPreference.matches)return;const r=canvas.getBoundingClientRect();pointer={x:clamp((e.clientX-r.left)/r.width*2-1,-1,1),y:clamp((e.clientY-r.top)/r.height*2-1,-1,1)};draw();});
canvas.addEventListener("pointerleave",()=>{pointer={x:0,y:0};draw();});
el("download-frame").addEventListener("click",()=>canvas.toBlob(blob=>{if(blob)download(blob,"forge-motion-frame.png");},"image/png"));
el("download-lab").addEventListener("click",()=>exportOffline().catch(e=>{el("export-status").textContent=e.message;}));
motionPreference.addEventListener("change",()=>{stop();draw();});
boot().catch(e=>{el("media-status").textContent=e.message;});
})();
