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
"dither-explosion":"Ordered Bayer dithering with dispersing pixel blocks.",
"shader-ripple":"Image ripple rendered by a local WebGL fragment shader where supported, with a Canvas 2D fallback.",
"shader-mosaic":"Image mosaic rendered by a fixed WebGL shader with a Canvas 2D fallback.",
"textured-cube":"Rotating, perspective-projected textured cube with depth testing; static source image fallback.",
"product-carousel-3d":"Perspective product image cards with depth testing, image selection and zoom; not a model of the physical product."
};
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
function offscreen(w,h){const c=document.createElement("canvas");c.width=w;c.height=h;return c;}
// Optional fixed, first-party GLSL program. No user shader source, network, or animation loop.
function imageShaderRenderer(image,w,h,mode){
 const surface=offscreen(w,h);
 const gl=surface.getContext("webgl",{alpha:false,antialias:false,preserveDrawingBuffer:true,failIfMajorPerformanceCaveat:false});
 if(!gl)return null;
 function compile(kind,source){
  const shader=gl.createShader(kind);if(!shader)throw Error("Shader unavailable");
  gl.shaderSource(shader,source);gl.compileShader(shader);
  if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS)){gl.deleteShader(shader);throw Error("Shader compilation failed");}
  return shader;
 }
 let vertex,fragment,program,buffer,texture;
 try{
  vertex=compile(gl.VERTEX_SHADER,`attribute vec2 a_position;
varying vec2 v_uv;
void main(){gl_Position=vec4(a_position,0.0,1.0);v_uv=a_position*0.5+0.5;}`);
  fragment=compile(gl.FRAGMENT_SHADER,mode==="shader-mosaic"?`precision mediump float;
varying vec2 v_uv;
uniform sampler2D u_image;
uniform float u_progress;
uniform float u_intensity;
void main(){
 float cells=mix(120.0,8.0,u_progress*u_intensity);
 vec2 tiled=(floor(v_uv*cells)+0.5)/cells;
 gl_FragColor=texture2D(u_image,clamp(mix(v_uv,tiled,u_progress),vec2(0.0),vec2(1.0)));
}`:`precision mediump float;
varying vec2 v_uv;
uniform sampler2D u_image;
uniform float u_progress;
uniform float u_intensity;
void main(){
 vec2 center=v_uv-vec2(0.5);
 float radius=length(center);
 float wave=sin(radius*35.0-u_progress*6.2831853);
 vec2 shift=center/max(radius,0.001)*wave*u_intensity*u_progress*0.055;
 gl_FragColor=texture2D(u_image,clamp(v_uv+shift,vec2(0.0),vec2(1.0)));
}`);
  program=gl.createProgram();if(!program)throw Error("Program unavailable");
  gl.attachShader(program,vertex);gl.attachShader(program,fragment);gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("Shader linking failed");
  gl.useProgram(program);
  buffer=gl.createBuffer();texture=gl.createTexture();if(!buffer||!texture)throw Error("WebGL allocation failed");
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
  const position=gl.getAttribLocation(program,"a_position");if(position<0)throw Error("Shader position unavailable");
  gl.enableVertexAttribArray(position);gl.vertexAttribPointer(position,2,gl.FLOAT,false,0,0);
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
  gl.uniform1i(gl.getUniformLocation(program,"u_image"),0);
  const progress=gl.getUniformLocation(program,"u_progress"),intensity=gl.getUniformLocation(program,"u_intensity");
  if(gl.getError()!==gl.NO_ERROR)throw Error("WebGL setup failed");
  return (ctx,t,k)=>{
   if(gl.isContextLost())return false;
   gl.viewport(0,0,w,h);gl.uniform1f(progress,t);gl.uniform1f(intensity,k);
   gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
   if(gl.getError()!==gl.NO_ERROR)return false;
   ctx.drawImage(surface,0,0,w,h);return true;
  };
 }catch(error){
  if(texture)gl.deleteTexture(texture);if(buffer)gl.deleteBuffer(buffer);
  if(program)gl.deleteProgram(program);return null;
 }finally{if(vertex)gl.deleteShader(vertex);if(fragment)gl.deleteShader(fragment);}
}
// Fixed 36-vertex cube, no model loader or user executable shader.
function cubeRenderer(image,w,h){
 const surface=offscreen(w,h),gl=surface.getContext("webgl",{alpha:false,depth:true,antialias:true,preserveDrawingBuffer:true});
 if(!gl)return null;
 let program,buffer,texture;
 const shaders=[];
 try{
  function compile(type,code){
   const s=gl.createShader(type);if(!s)throw Error("Shader unavailable");
   shaders.push(s);gl.shaderSource(s,code);gl.compileShader(s);
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error("Cube shader failed");
   return s;
  }
  const vs=compile(gl.VERTEX_SHADER,`attribute vec3 a_position;
attribute vec2 a_uv;
attribute float a_shade;
uniform float u_angle;
uniform float u_tilt;
uniform float u_aspect;
varying vec2 v_uv;
varying float v_shade;
void main(){
 float c=cos(u_angle),s=sin(u_angle),d=cos(u_tilt),e=sin(u_tilt);
 vec3 p=vec3(c*a_position.x+s*a_position.z,a_position.y,-s*a_position.x+c*a_position.z);
 p=vec3(p.x,d*p.y-e*p.z,e*p.y+d*p.z);
 gl_Position=vec4(p.x*2.6*u_aspect,p.y*2.6,p.z*0.65,4.5+p.z);
 v_uv=a_uv;v_shade=a_shade;
}`);
  const fs=compile(gl.FRAGMENT_SHADER,`precision mediump float;
uniform sampler2D u_image;
varying vec2 v_uv;
varying float v_shade;
void main(){vec4 tex=texture2D(u_image,v_uv);gl_FragColor=vec4(tex.rgb*v_shade,1.0);}`);
  program=gl.createProgram();if(!program)throw Error("Program unavailable");
  gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("Cube link failed");
  gl.useProgram(program);
  const faces=[
   [[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],1],
   [[1,-1,-1],[-1,-1,-1],[-1,1,-1],[1,1,-1],.72],
   [[-1,-1,-1],[-1,-1,1],[-1,1,1],[-1,1,-1],.82],
   [[1,-1,1],[1,-1,-1],[1,1,-1],[1,1,1],.88],
   [[-1,1,1],[1,1,1],[1,1,-1],[-1,1,-1],.95],
   [[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],.65]
  ],uv=[[0,0],[1,0],[1,1],[0,1]],vertices=[];
  for(const face of faces)for(const i of [0,1,2,0,2,3])vertices.push(...face[i],...uv[i],face[4]);
  buffer=gl.createBuffer();texture=gl.createTexture();if(!buffer||!texture)throw Error("Cube allocation failed");
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);
  for(const [name,size,offset] of [["a_position",3,0],["a_uv",2,12],["a_shade",1,20]]){
   const location=gl.getAttribLocation(program,name);if(location<0)throw Error("Attribute unavailable");
   gl.enableVertexAttribArray(location);gl.vertexAttribPointer(location,size,gl.FLOAT,false,24,offset);
  }
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
  gl.uniform1i(gl.getUniformLocation(program,"u_image"),0);
  gl.uniform1f(gl.getUniformLocation(program,"u_aspect"),h/w);
  const angle=gl.getUniformLocation(program,"u_angle"),tilt=gl.getUniformLocation(program,"u_tilt");
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  if(gl.getError()!==gl.NO_ERROR)throw Error("Cube setup failed");
  return (ctx,t,k)=>{
   if(gl.isContextLost())return false;
   gl.viewport(0,0,w,h);gl.clearColor(16/255,28/255,33/255,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform1f(angle,.3+t*(.7+5*k));gl.uniform1f(tilt,.25+.4*k);
   gl.drawArrays(gl.TRIANGLES,0,36);
   if(gl.getError()!==gl.NO_ERROR)return false;
   ctx.drawImage(surface,0,0,w,h);return true;
  };
 }catch(error){
  if(texture)gl.deleteTexture(texture);if(buffer)gl.deleteBuffer(buffer);if(program)gl.deleteProgram(program);return null;
 }finally{for(const shader of shaders)gl.deleteShader(shader);}
}
// Independent fixed geometry: each texture is a two-triangle card in 3D space.
function carouselRenderer(images,w,h){
 const surface=offscreen(w,h),gl=surface.getContext("webgl",{alpha:false,depth:true,antialias:true,preserveDrawingBuffer:true});
 if(!gl)return null;
 const shaders=[],textures=[];let program,buffer;
 try{
  function compile(type,code){
   const shader=gl.createShader(type);if(!shader)throw Error("Shader unavailable");
   shaders.push(shader);gl.shaderSource(shader,code);gl.compileShader(shader);
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error("Carousel shader failed");
   return shader;
  }
  const vertex=compile(gl.VERTEX_SHADER,`attribute vec2 a_position;
attribute vec2 a_uv;
uniform float u_angle;
uniform float u_aspect;
uniform float u_zoom;
uniform float u_radius;
varying vec2 v_uv;
varying float v_shade;
void main(){
 float c=cos(u_angle),s=sin(u_angle);
 float x=a_position.x*c+u_radius*s;
 float z=-a_position.x*s+u_radius*(1.0-c);
 float depth=5.0+z;
 gl_Position=vec4(x*3.2*u_aspect*u_zoom,a_position.y*3.2*u_zoom,z*0.45,depth);
 v_uv=a_uv;v_shade=0.65+0.35*max(0.0,c);
}`);
  const fragment=compile(gl.FRAGMENT_SHADER,`precision mediump float;
uniform sampler2D u_image;
varying vec2 v_uv;
varying float v_shade;
void main(){vec4 tex=texture2D(u_image,v_uv);gl_FragColor=vec4(tex.rgb*v_shade,1.0);}`);
  program=gl.createProgram();if(!program)throw Error("Program unavailable");
  gl.attachShader(program,vertex);gl.attachShader(program,fragment);gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("Carousel link failed");
  gl.useProgram(program);
  buffer=gl.createBuffer();if(!buffer)throw Error("Buffer unavailable");
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1.35,-.76,0,0,1.35,-.76,1,0,-1.35,.76,0,1,1.35,.76,1,1]),gl.STATIC_DRAW);
  for(const [name,offset] of [["a_position",0],["a_uv",8]]){
   const location=gl.getAttribLocation(program,name);if(location<0)throw Error("Attribute unavailable");
   gl.enableVertexAttribArray(location);gl.vertexAttribPointer(location,2,gl.FLOAT,false,16,offset);
  }
  gl.activeTexture(gl.TEXTURE0);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  for(const image of images){
   const texture=gl.createTexture();if(!texture)throw Error("Texture unavailable");
   textures.push(texture);gl.bindTexture(gl.TEXTURE_2D,texture);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
  }
  gl.uniform1i(gl.getUniformLocation(program,"u_image"),0);
  gl.uniform1f(gl.getUniformLocation(program,"u_aspect"),h/w);
  const angle=gl.getUniformLocation(program,"u_angle"),zoom=gl.getUniformLocation(program,"u_zoom"),radius=gl.getUniformLocation(program,"u_radius");
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  if(gl.getError()!==gl.NO_ERROR)throw Error("Carousel setup failed");
  return (ctx,t,k,panel,magnification)=>{
   if(gl.isContextLost())return false;
   gl.viewport(0,0,w,h);gl.clearColor(16/255,28/255,33/255,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform1f(zoom,magnification);gl.uniform1f(radius,1.7+.5*k);
   for(let i=0;i<textures.length;i++){
    gl.bindTexture(gl.TEXTURE_2D,textures[i]);
    gl.uniform1f(angle,(i-panel)*2*Math.PI/textures.length+(t-.5)*.9*k);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
   }
   if(gl.getError()!==gl.NO_ERROR)return false;
   ctx.drawImage(surface,0,0,w,h);return true;
  };
 }catch(error){
  for(const texture of textures)gl.deleteTexture(texture);
  if(buffer)gl.deleteBuffer(buffer);if(program)gl.deleteProgram(program);return null;
 }finally{for(const shader of shaders)gl.deleteShader(shader);}
}
// Bounded perspective projection of server-normalized triangles. Painter sorting
// is suitable for simple meshes, not a general depth-buffered rendering engine.
const meshColors={teal:[92,202,178],slate:[157,182,209],sand:[222,182,113],rose:[218,135,157]};
const meshLights={front:[0,0,1],side:[.8660254,0,.5],top:[0,.8660254,.5]};
function drawMesh(ctx,mesh,w,h,progress,intensity,zoom,appearance){
 const yaw=.25+progress*5.8,tilt=.15+intensity*.65,c=Math.cos(yaw),s=Math.sin(yaw),d=Math.cos(tilt),e=Math.sin(tilt);
 const points=mesh.vertices.map(([x,y,z])=>{const a=x*c+z*s,b=z*c-x*s;return [a,y*d-b*e,y*e+b*d];});
 const project=([x,y,z])=>[w/2+x*h*.9*zoom/(4+z),h/2-y*h*.9*zoom/(4+z)];
 const triangles=mesh.faces.map(face=>({face,depth:face.reduce((sum,i)=>sum+points[i][2],0)/3})).sort((a,b)=>b.depth-a.depth);
 ctx.fillStyle="#101c21";ctx.fillRect(0,0,w,h);
 for(const {face} of triangles){
  const [a,b,c]=face.map(i=>points[i]),u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);
  const normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
  const shade=appearance.ambient+(1-appearance.ambient)*Math.abs(normal.reduce((sum,n,i)=>sum+n*appearance.light[i],0))/Math.max(1e-10,Math.hypot(...normal));
  ctx.beginPath();face.forEach((i,j)=>{const [x,y]=project(points[i]);if(j)ctx.lineTo(x,y);else ctx.moveTo(x,y);});ctx.closePath();
  ctx.fillStyle="rgb("+appearance.color.map(v=>Math.round(v*shade)).join(",")+")";ctx.fill();ctx.strokeStyle="#c9f0e6";ctx.lineWidth=1;ctx.stroke();
 }
}
// Fixed shader for validated local triangle geometry. Unlike the Canvas painter
// fallback, the GPU depth buffer resolves overlapping triangles per pixel.
function meshRenderer(mesh,w,h){
 const surface=offscreen(w,h),gl=surface.getContext("webgl",{alpha:false,depth:true,antialias:true,preserveDrawingBuffer:true});
 if(!gl)return null;
 let program,buffer;const shaders=[];
 try{
  function compile(type,code){
   const s=gl.createShader(type);if(!s)throw Error("Shader unavailable");
   shaders.push(s);gl.shaderSource(s,code);gl.compileShader(s);
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error("Mesh shader failed");
   return s;
  }
  const vs=compile(gl.VERTEX_SHADER,`attribute vec3 a_position;
attribute vec3 a_normal;
uniform float u_yaw;
uniform float u_tilt;
uniform float u_aspect;
uniform float u_zoom;
uniform vec3 u_light;
uniform float u_ambient;
varying float v_shade;
vec3 rotate(vec3 p){
 float c=cos(u_yaw),s=sin(u_yaw),d=cos(u_tilt),e=sin(u_tilt);
 p=vec3(p.x*c+p.z*s,p.y,p.z*c-p.x*s);
 return vec3(p.x,p.y*d-p.z*e,p.y*e+p.z*d);
}
void main(){
 vec3 p=rotate(a_position),n=rotate(a_normal);
 gl_Position=vec4(p.x*1.8*u_aspect*u_zoom,p.y*1.8*u_zoom,p.z*0.65,4.0+p.z);
 v_shade=u_ambient+(1.0-u_ambient)*abs(dot(n,u_light));
}`);
  const fs=compile(gl.FRAGMENT_SHADER,`precision mediump float;
varying float v_shade;
uniform vec3 u_color;
void main(){gl_FragColor=vec4(u_color*v_shade,1.0);}`);
  program=gl.createProgram();if(!program)throw Error("Program unavailable");
  gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("Mesh link failed");
  gl.useProgram(program);
  const vertices=[];
  for(const face of mesh.faces){
   const [a,b,c]=face.map(i=>mesh.vertices[i]),u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);
   const cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],length=Math.hypot(...cross);
   if(length<1e-10)throw Error("Invalid mesh triangle");
   const normal=cross.map(n=>n/length);
   for(const i of face)vertices.push(...mesh.vertices[i],...normal);
  }
  buffer=gl.createBuffer();if(!buffer)throw Error("Mesh buffer unavailable");
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);
  for(const [name,offset] of [["a_position",0],["a_normal",12]]){
   const location=gl.getAttribLocation(program,name);if(location<0)throw Error("Attribute unavailable");
   gl.enableVertexAttribArray(location);gl.vertexAttribPointer(location,3,gl.FLOAT,false,24,offset);
  }
  gl.uniform1f(gl.getUniformLocation(program,"u_aspect"),h/w);
  const yaw=gl.getUniformLocation(program,"u_yaw"),tilt=gl.getUniformLocation(program,"u_tilt"),zoom=gl.getUniformLocation(program,"u_zoom"),light=gl.getUniformLocation(program,"u_light"),ambient=gl.getUniformLocation(program,"u_ambient"),surfaceColor=gl.getUniformLocation(program,"u_color");
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  if(gl.getError()!==gl.NO_ERROR)throw Error("Mesh setup failed");
  return (ctx,t,k,magnification,appearance)=>{
   if(gl.isContextLost())return false;
   gl.viewport(0,0,w,h);gl.clearColor(16/255,28/255,33/255,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform1f(yaw,.25+t*5.8);gl.uniform1f(tilt,.15+k*.65);gl.uniform1f(zoom,magnification);gl.uniform3fv(light,appearance.light);gl.uniform1f(ambient,appearance.ambient);gl.uniform3fv(surfaceColor,appearance.color.map(v=>v/255));
   gl.drawArrays(gl.TRIANGLES,0,mesh.faces.length*3);
   if(gl.getError()!==gl.NO_ERROR)return false;
   ctx.drawImage(surface,0,0,w,h);return true;
  };
 }catch(error){
  if(buffer)gl.deleteBuffer(buffer);if(program)gl.deleteProgram(program);return null;
 }finally{for(const shader of shaders)gl.deleteShader(shader);}
}
async function mount(root){
 const el=id=>root.querySelector('[data-motion-control="'+id+'"]');
 const canvas=el("stage"),ctx=canvas.getContext("2d",{alpha:false}),W=canvas.width,H=canvas.height;
 const motionPreference=matchMedia("(prefers-reduced-motion: reduce)");
 let images=[],sampleCache=new Map(),shader=null,progress=Number(el("progress").value)/100,pointer={x:0,y:0},frame=0;
 const mesh=["obj-mesh-viewer","gltf-mesh-viewer"].includes(root.dataset.effect)?JSON.parse(root.dataset.mesh):null;
 const settings=()=>({effect:root.dataset.effect,intensity:Number(el("intensity").value)/100,panel:Number(el("panel")?.value||0)});
 function stop(){if(frame)cancelAnimationFrame(frame);frame=0;}
 function cover(g,img,x,y,w,h,scale=1,dx=0,dy=0){const factor=Math.max(w/(img.width||img.naturalWidth),h/(img.height||img.naturalHeight))*scale,dw=img.width*factor,dh=img.height*factor;g.save();g.beginPath();g.rect(x,y,w,h);g.clip();g.drawImage(img,x+(w-dw)/2+dx,y+(h-dh)/2+dy,dw,dh);g.restore();}
function source(i){return images[i%images.length];}
function pixels(i,w,h){const key=i+":"+w+":"+h;if(sampleCache.has(key))return sampleCache.get(key);const c=offscreen(w,h),g=c.getContext("2d",{willReadFrequently:true});cover(g,source(i),0,0,w,h);const a=g.getImageData(0,0,w,h).data;sampleCache.set(key,a);return a;}
function color(a,i){return "rgb("+a[i]+","+a[i+1]+","+a[i+2]+")";}
function draw(){
 if(mesh){const tilt=Number(el("intensity").value)/100,zoom=Number(el("zoom").value)/100,appearance={color:meshColors[el("color").value]||meshColors.teal,light:meshLights[el("light").value]||meshLights.front,ambient:clamp(Number(el("ambient").value)/100,.2,.8)};
  if(shader&&shader(ctx,progress,tilt,zoom,appearance))root.dataset.renderer="webgl-mesh";
  else{drawMesh(ctx,mesh,W,H,progress,tilt,zoom,appearance);root.dataset.renderer="canvas2d-mesh";}
  el("effect-description").textContent="Perspective triangle mesh. Rotate with progress; adjust tilt and zoom.";return;}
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
 case "product-carousel-3d":{
  const zoom=Number(el("zoom").value)/100;
  if(shader&&shader(ctx,t,k,c.panel,zoom)){root.dataset.renderer="webgl";break;}
  root.dataset.renderer="canvas2d";
  const dw=W*.65*zoom,dh=H*.65*zoom;cover(ctx,source(c.panel),(W-dw)/2,(H-dh)/2,dw,dh);break;}
 case "textured-cube":{
  if(shader&&shader(ctx,t,k)){root.dataset.renderer="webgl";break;}
  root.dataset.renderer="canvas2d";cover(ctx,source(0),W*.2,H*.1,W*.6,H*.8);break;}
 case "shader-mosaic":{
  if(shader&&shader(ctx,t,k)){root.dataset.renderer="webgl";break;}
  root.dataset.renderer="canvas2d";
  const n=Math.max(8,Math.round(120-112*t*k)),src=offscreen(n,n),g=src.getContext("2d");
  g.drawImage(source(0),0,0,n,n);ctx.save();ctx.imageSmoothingEnabled=false;ctx.drawImage(src,0,0,W,H);ctx.restore();break;}
 case "shader-ripple":{
  if(shader&&shader(ctx,t,k)){root.dataset.renderer="webgl";break;}
  root.dataset.renderer="canvas2d";
  const src=source(0);
  for(let y=0;y<H;y+=3){const h=Math.min(3,H-y),dx=Math.sin((y-H/2)*.065-t*6.283)*k*t*32;const left=Math.max(0,dx),right=Math.min(W,W+dx);if(right>left)ctx.drawImage(src,left-dx,y,right-left,h,left,y,right-left,h);}
  break;}
 case "dither-explosion":{
  const cols=72,rows=40,a=pixels(0,cols,rows),bayer=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5],cw=W/cols,ch=H/rows;
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const i=(y*cols+x)*4,l=(a[i]*.2126+a[i+1]*.7152+a[i+2]*.0722)/255,threshold=(bayer[(y%4)*4+x%4]+.5)/16;ctx.fillStyle=l>threshold?"#e6eee9":"#273b35";const f=t*k,dx=(x-cols/2)*f*5+Math.sin(y*17+x)*f*20,dy=(y-rows/2)*f*5;ctx.fillRect(x*cw+dx,y*ch+dy,Math.max(2,cw*(1-f*.6)),Math.max(2,ch*(1-f*.6)));}break;}
 }
 canvas.setAttribute("aria-label",descriptions[c.effect]||"Motion preview");
}

 const originals=Array.from(root.querySelectorAll(".forge-motion-source img"));
 await Promise.all(originals.map(async img=>{await img.decode();}));
 images=originals.map(img=>{const c=offscreen(W,H);cover(c.getContext("2d"),img,0,0,W,H);return c;});
 if(root.dataset.effect==="product-carousel-3d"){try{shader=carouselRenderer(images,W,H);}catch(error){shader=null;}}
 if(["shader-ripple","shader-mosaic","textured-cube"].includes(root.dataset.effect)){try{shader=root.dataset.effect==="textured-cube"?cubeRenderer(source(0),W,H):imageShaderRenderer(source(0),W,H,root.dataset.effect);}catch(error){shader=null;}}
 function setProgress(v){progress=clamp(v,0,1);el("progress").value=Math.round(progress*100);draw();}
 function play(){stop();if(motionPreference.matches||el("reduced").checked){setProgress(1);return;}const start=performance.now(),duration=Number(root.dataset.duration);function tick(now){setProgress((now-start)/duration);if(progress<1)frame=requestAnimationFrame(tick);else frame=0;}frame=requestAnimationFrame(tick);}
 for(const id of ["progress","intensity","panel","reduced"])el(id)?.addEventListener("input",()=>{stop();progress=Number(el("progress").value)/100;draw();});
 if(mesh){try{shader=meshRenderer(mesh,W,H);}catch(error){shader=null;}}
 if(mesh)for(const id of ["zoom","color","light","ambient"])el(id).addEventListener("input",()=>{stop();draw();});
 if(root.dataset.effect==="product-carousel-3d"){
  const select=el("panel");
  function step(delta){stop();select.value=String((Number(select.value)+delta+images.length)%images.length);setProgress(.5);}
  el("previous").addEventListener("click",()=>step(-1));el("next").addEventListener("click",()=>step(1));
  el("zoom").addEventListener("input",()=>{stop();draw();});
 }
 el("play").addEventListener("click",play);el("pause").addEventListener("click",stop);
 canvas.addEventListener("pointermove",e=>{if(root.dataset.effect!=="3d-parallax"||motionPreference.matches||el("reduced").checked)return;const r=canvas.getBoundingClientRect();pointer={x:clamp((e.clientX-r.left)/r.width*2-1,-1,1),y:clamp((e.clientY-r.top)/r.height*2-1,-1,1)};draw();});
 canvas.addEventListener("pointerleave",()=>{pointer={x:0,y:0};draw();});
 motionPreference.addEventListener("change",()=>{stop();draw();});
 document.addEventListener("visibilitychange",()=>{if(document.hidden)stop();});
 draw();el("interactive").hidden=false;root.dataset.ready="true";
}
for(const root of document.querySelectorAll(".forge-site-motion"))mount(root).catch(()=>{root.querySelector('[data-motion-control="effect-description"]').textContent="Interactive preview unavailable; authored description remains available.";});
})();
