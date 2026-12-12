"""Optional isolated framework source export. No runtime installation or code execution in Forge."""
import io,json,re,zipfile
from html.parser import HTMLParser
from forge_assembly import assemble
from forge_manifest import finalize
from forge_quality import audit
from forge_site_motion import TAG
from pathlib import Path

TARGETS={"react":{"react":"19.3.1","react-dom":"19.3.1"},"react-client":{"react":"19.3.1","react-dom":"19.3.1","esbuild":"0.25.12"},"vue":{"vue":"3.5.47","@vue/server-renderer":"3.5.47"},"vue-client":{"vue":"3.5.47","@vue/server-renderer":"3.5.47","esbuild":"0.25.12"},"tailwind":{"tailwindcss":"4.1.18","@tailwindcss/cli":"4.1.18"},"next":{"next":"16.5.1","react":"19.3.1","react-dom":"19.3.1"},"next-client":{"next":"16.5.1","react":"19.3.1","react-dom":"19.3.1","esbuild":"0.25.12"}}
VOID={"img","input","br","hr"}
TAGS=set("header main nav a h1 h2 h3 h4 h5 h6 p section article aside div span ul ol li strong em small blockquote code pre hr br button footer figure figcaption dl dt dd details summary table caption tbody tr th td form label input select option textarea img canvas".split())
ATTR=set("class id title role type name value required maxlength minlength min max step autocomplete action method href src alt width height scope hidden checked selected disabled open multiple size for".split())
class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root=[]
        self.stack=[]
    def handle_starttag(self,tag,attrs):
        if tag not in TAGS or len(self.stack)>40:
            raise ValueError("Unsupported framework source element")
        props={}
        for key,value in attrs:
            if key in props or (key not in ATTR and not re.fullmatch(r"(?:data|aria)-[a-z0-9-]+",key)):
                raise ValueError("Unsupported framework attribute")
            props[key]=value
        node={"tag":tag,"attrs":props,"children":[]}
        (self.stack[-1]["children"] if self.stack else self.root).append(node)
        if tag not in VOID:
            self.stack.append(node)
    def handle_endtag(self,tag):
        if not self.stack or self.stack[-1]["tag"]!=tag:
            raise ValueError("Unbalanced framework source")
        self.stack.pop()
    def handle_startendtag(self,tag,attrs):
        if tag not in VOID:
            raise ValueError("Unsupported self closing element")
        self.handle_starttag(tag,attrs)
    def handle_data(self,data):
        (self.stack[-1]["children"] if self.stack else self.root).append(data)

def source(page):
    head,body=page.split("<body>",1)
    body,tail=body.rsplit("</body>",1)
    motion=TAG in body
    if motion:
        body=body.replace(TAG,"")
    parser=Tree()
    parser.feed(body)
    parser.close()
    if parser.stack:
        raise ValueError("Incomplete framework source")
    return {"head":head+"<body>","nodes":parser.root,"tail":(TAG if motion else "")+"</body>"+tail}

BUILD=r'''import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.dirname(here);
const out=path.join(root,'framework-site');
const input=JSON.parse(fs.readFileSync(path.join(here,'pages.json'),'utf8'));
const packageManifest=JSON.parse(fs.readFileSync(path.join(here,'package.json'),'utf8'));
const lock=JSON.parse(fs.readFileSync(path.join(here,'package-lock.json'),'utf8'));
for(const [name,version] of Object.entries(packageManifest.dependencies)){if(lock.packages?.['node_modules/'+name]?.version!==version)throw Error('Direct build dependency version mismatch: '+name);}
const target=input.target;
const interactive=['react-client','vue-client','next-client'].includes(target);
const nextTarget=['next','next-client'].includes(target);
const bundle='forge-'+target+'.js';
const bool=new Set(['required','hidden','checked','selected','disabled','open','multiple']);
const aliases={class:'className',for:'htmlFor',maxlength:'maxLength',minlength:'minLength',autocomplete:'autoComplete'};
let render;
if(nextTarget){
 execFileSync(process.execPath,[path.join(here,'node_modules/next/dist/bin/next'),'build','--webpack'],{cwd:here,stdio:'inherit',env:{...process.env,NEXT_TELEMETRY_DISABLED:'1'}});
 render=async(nodes,name)=>{
  const slug=name.slice(0,-5),built=fs.readFileSync(path.join(here,'out',name),'utf8');
  const start='<div data-forge-next-root="'+slug+'">',end='<span data-forge-next-end="'+slug+'"></span>';
  const a=built.indexOf(start),b=built.indexOf(end,a+start.length);
  if(a<0||b<0||built.indexOf(start,a+1)>=0)throw Error('Next export marker missing or ambiguous: '+name);
  return built.slice(a+start.length,b);
 };
}else if(target==='react'||target==='react-client'){
 const {createElement:h}=await import('react');
 const {renderToStaticMarkup}=await import('react-dom/server');
 const node=(n,i=0)=>{
  if(typeof n==='string')return n;
  const props={key:i};
  for(const [k,v] of Object.entries(n.attrs)){
   const key=k==='value'&&n.tag==='input'?'defaultValue':k==='checked'&&n.tag==='input'?'defaultChecked':aliases[k]||k;
   props[key]=bool.has(k)?true:v??'';
  }
  return h(n.tag,props,...n.children.map(node));
 };
 render=async nodes=>nodes.map((n,i)=>typeof n==='string'?n.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'):renderToStaticMarkup(node(n,i))).join('');
}else if(target==='vue'||target==='vue-client'){
 const {h,createSSRApp,Fragment}=await import('vue');
 const {renderToString}=await import('@vue/server-renderer');
 const node=n=>typeof n==='string'?n:h(n.tag,Object.fromEntries(Object.entries(n.attrs).map(([k,v])=>[k,bool.has(k)?true:v??''])),n.children.length?n.children.map(node):undefined);
 render=async nodes=>renderToString(createSSRApp({render:()=>h(Fragment,null,nodes.map(node))}));
 }else if(target==='tailwind'){
 const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const voids=new Set(['img','input','br','hr']);
 const utility={main:'min-w-0',img:'max-w-full',canvas:'max-w-full',p:'wrap-break-word',h1:'text-balance',h2:'text-balance'};
 const node=n=>{
  if(typeof n==='string')return esc(n);
  const attrs={...n.attrs};
  if(utility[n.tag])attrs.class=[attrs.class,utility[n.tag]].filter(Boolean).join(' ');
  const start='<'+n.tag+Object.entries(attrs).map(([k,v])=>' '+k+(v===null?'':'="'+esc(v)+'"')).join('')+'>';
  return start+(voids.has(n.tag)?'':n.children.map(node).join('')+'</'+n.tag+'>');
 };
 render=async nodes=>nodes.map(node).join('');
}else throw Error('Unknown target');
if(fs.existsSync(out))throw Error('Remove or rename framework-site before rebuilding.');
fs.mkdirSync(out);
try{
 for(const name of input.files){
  if(!/^(?:licenses\/)?[A-Za-z0-9_.-]+$/.test(name)||name.split('/').some(p=>p==='.'||p==='..'))throw Error('Invalid file path');
  const dest=path.join(out,name);
  fs.mkdirSync(path.dirname(dest),{recursive:true});
  fs.copyFileSync(path.join(root,name),dest);
 }
 for(const [name,page] of Object.entries(input.pages)){
  if(!/^[a-z0-9-]+\.html$/.test(name))throw Error('Invalid page');
  const body=await render(page.nodes,name);
  const enhancement=interactive&&name==='index.html'?'<script src="'+bundle+'" defer></script>':'';
  fs.writeFileSync(path.join(out,name),page.head+body+enhancement+page.tail);
 }
 if(interactive){
  const {build}=await import('esbuild');
  await build({entryPoints:[path.join(here,target==='vue-client'?'client.js':'client.jsx')],bundle:true,minify:true,platform:'browser',format:'iife',target:['es2020'],outfile:path.join(out,bundle),define:{'process.env.NODE_ENV':'"production"','__VUE_OPTIONS_API__':'false','__VUE_PROD_DEVTOOLS__':'false','__VUE_PROD_HYDRATION_MISMATCH_DETAILS__':'false'},legalComments:'inline'});
  fs.copyFileSync(path.join(here,'LICENSE-esbuild.txt'),path.join(out,'FRAMEWORK_BUILD_TOOL_LICENSE.txt'));
  fs.appendFileSync(path.join(out,'style.css'),'\n.forge-react-catalog{grid-column:1/-1;min-width:0}.forge-react-estimate{margin-block:1rem}');
 }
 if(target==='tailwind'){
  // Explicit static utilities only. No source scanning of arbitrary project/user files.
  const css=path.join(here,'tailwind.input.css'),compiled=path.join(out,'tailwind.css');
  execFileSync(process.execPath,[path.join(here,'node_modules/@tailwindcss/cli/dist/index.mjs'),'-i',css,'-o',compiled,'--minify'],{cwd:here,stdio:'inherit'});
  const generated=fs.readFileSync(compiled,'utf8');
  if(!generated.includes('.min-w-0')||!generated.includes('.max-w-full'))throw Error('Tailwind utilities missing');
  fs.appendFileSync(path.join(out,'style.css'),'\n'+generated);
  fs.unlinkSync(compiled);
 }
 fs.writeFileSync(path.join(out,'FRAMEWORK_BUILD.json'),JSON.stringify({target,dependencies:packageManifest.dependencies,mode:interactive?'Client enhancement with native form fallback; Python business server retained':target==='tailwind'?'compiled Tailwind utility layer plus original CSS; Python business server retained':target==='next'?'Next static export markup; no Next runtime or hydration; Python business server retained':'static server rendering; no hydration; Python business server retained',quality:'QUALITY.json reports original generated source before framework build; browser tests are separate'},null,2));
 fs.copyFileSync(path.join(here,'package-lock.json'),path.join(out,'FRAMEWORK_LOCK.json'));
 fs.copyFileSync(path.join(here,'LICENSE-'+target+'.txt'),path.join(out,'FRAMEWORK_LICENSE.txt'));
 if(nextTarget)fs.copyFileSync(path.join(here,'LICENSE-react.txt'),path.join(out,'FRAMEWORK_REACT_LICENSE.txt'));
 // Recompute export hashes because HTML was rebuilt. Never retain stale hashes.
 const crypto=await import('node:crypto');
 const manifest=JSON.parse(fs.readFileSync(path.join(root,'DEPENDENCIES.json'),'utf8'));
 if(interactive){manifest.target='html-css+'+target+'+python-stdlib';manifest.runtime.browser_bundle=bundle;manifest.runtime.browser_dependencies=target==='vue-client'?{vue:packageManifest.dependencies.vue}:{react:packageManifest.dependencies.react,'react-dom':packageManifest.dependencies['react-dom']};}
 manifest.files=[...input.files,'FRAMEWORK_BUILD.json','FRAMEWORK_LOCK.json','FRAMEWORK_LICENSE.txt',...(nextTarget?['FRAMEWORK_REACT_LICENSE.txt']:[]),...(interactive?[bundle,'FRAMEWORK_BUILD_TOOL_LICENSE.txt']:[])].filter(n=>n!=='DEPENDENCIES.json').sort().map(name=>{const b=fs.readFileSync(path.join(out,name));return {path:name,sha256:crypto.createHash('sha256').update(b).digest('hex'),bytes:b.length};});
 fs.writeFileSync(path.join(out,'DEPENDENCIES.json'),JSON.stringify(manifest,null,2));
}catch(e){fs.rmSync(out,{recursive:true,force:true});throw e;}
console.log('Built independent '+target+' static site: '+out);
'''

NEXT_PAGE=r'''import React from "react";
import data from "../pages.json";
const bool=new Set(["required","hidden","checked","selected","disabled","open","multiple"]);
const aliases={class:"className",for:"htmlFor",maxlength:"maxLength",minlength:"minLength",autocomplete:"autoComplete"};
function node(n,i=0){
 if(typeof n==="string")return n;
 const props={key:i};
 for(const [k,v] of Object.entries(n.attrs)){
  const key=k==="value"&&n.tag==="input"?"defaultValue":k==="checked"&&n.tag==="input"?"defaultChecked":aliases[k]||k;
  props[key]=bool.has(k)?true:v??"";
 }
 return React.createElement(n.tag,props,...n.children.map(node));
}
export function ForgePage({slug}){
 return React.createElement("div",{"data-forge-next-root":slug},...data.pages[slug+".html"].nodes.map(node),React.createElement("span",{"data-forge-next-end":slug,key:"forge-end"}));
}
'''
CLIENT_HELPERS=r'''import project from './public-project.json';
export function chooseField(item){
 const select=document.querySelector('form[action="/request"] select[name="item"]');
 if(select&&Array.from(select.options).some(o=>o.value===item))return select;
 const cart=document.querySelector('form[action="/cart"]');
 if(!cart||!project.commerce)return null;
 for(const v of project.commerce.variants){
  if(v.item===item){
   const field=cart.elements.namedItem('qty-'+v.sku);
   if(field&&!field.disabled)return field;
  }
 }
 return null;
}
export function chooseItem(item){
 const field=chooseField(item);
 if(!field)return false;
 if(field.tagName==='SELECT'){field.value=item;field.dispatchEvent(new Event('change',{bubbles:true}));}
 field.focus();
 field.scrollIntoView({block:'nearest'});
 return true;
}
// Only public service eligibility and durations are exposed; no capacity,
 // stock, customer records or real-time availability claims.
export function bookingSummary(form){
 const field=name=>form.elements.namedItem(name),item=field('item')?.value||'',provider=field('provider');
 let eligible=[];
 if(provider){
  eligible=project.booking.providers.filter(p=>p.services.includes(item)).map(p=>p.name);
  for(const option of provider.options){const valid=!option.value||eligible.includes(option.value);option.disabled=!valid;option.hidden=!valid;}
  if(!eligible.includes(provider.value))provider.value='';
 }
 return {item,provider:provider?.value||'',eligible:eligible.length,date:field('date')?.value||'',time:field('time')?.value||'',party:field('party')?.value||'',duration:Object.prototype.hasOwnProperty.call(project.booking.durations,item)?project.booking.durations[item]:null};
}
export function bindBooking(form,update){
 const refresh=()=>update(bookingSummary(form));
 const reset=()=>queueMicrotask(refresh);
 form.addEventListener('input',refresh);form.addEventListener('change',refresh);form.addEventListener('reset',reset);refresh();
 return ()=>{form.removeEventListener('input',refresh);form.removeEventListener('change',refresh);form.removeEventListener('reset',reset);
  const provider=form.elements.namedItem('provider');if(provider)for(const option of provider.options){option.disabled=false;option.hidden=false;}
 };
}
// Schedule compatibility is not availability: never include private capacity or live records.
export function bookingHoursHint(summary){
 const hours=project.booking.hours;
 if(!hours)return '';
 if(!summary.date)return 'Choose a date to review configured operating hours.';
 if(project.booking.providers.length&&!summary.provider)return 'Choose a provider to review their configured hours.';
 const date=new Date(summary.date+'T00:00:00Z');
 if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==summary.date)return 'Choose a valid date.';
 const day=['sun','mon','tue','wed','thu','fri','sat'][date.getUTCDay()];
 const ranges=Object.hasOwn(hours.exceptions,summary.date)?hours.exceptions[summary.date]:(hours.weekly[day]||[]);
 const providerRanges=Object.hasOwn(hours.provider_weekly,summary.provider)?(hours.provider_weekly[summary.provider][day]||[]):null;
 if(!ranges.length)return 'Business closed on the requested date.';
 if(providerRanges&&!providerRanges.length)return 'Provider closed on the requested weekday.';
 if(!summary.time)return 'Configured business hours: '+ranges.map(pair=>pair.join('–')).join(', ')+'. Choose a time.';
 if(!/^\d{2}:\d{2}$/.test(summary.time))return 'Choose a valid time.';
 const minute=value=>{const [h,m]=value.split(':').map(Number);return h*60+m;};
 const start=minute(summary.time),end=start+(summary.duration??1),fits=windows=>windows.some(([a,b])=>minute(a)<=start&&end<=minute(b));
 if(start%hours.step!==0)return 'Requested time does not match the configured '+hours.step+'-minute booking grid.';
 if(end>1440||!fits(ranges))return 'Requested service does not fit configured business hours.';
 if(providerRanges&&!fits(providerRanges))return 'Requested service does not fit configured provider hours.';
 return 'Requested time fits configured hours only; availability is not checked.';
}
export function bookingLines(summary){
 return [ ['Service',summary.item||'Not selected'],['Requested date',summary.date||'Not selected'],['Requested time',summary.time||'Not selected'],
 ...(project.booking.providers.length?[['Provider',summary.provider||'Not selected'],['Eligible providers',String(summary.eligible)]]:[]),
 ...(summary.party?[['Party size',summary.party]]:[]),...(summary.duration!==null?[['Configured duration',summary.duration+' minutes']]:[]),...(project.booking.hours?[['Schedule review',bookingHoursHint(summary)]]:[]) ];
}
export function cartSummary(form){
 let total=0,quantity=0;
 const lines=[],invalid=[];
 for(const v of project.commerce.variants){
  const field=form.elements.namedItem('qty-'+v.sku);
  const raw=field?field.value:'';
  const valid=raw===''||(/^[0-9]{1,3}$/.test(raw)&&Number(raw)<=100);
  if(!valid){invalid.push(v.item+' — '+v.label);continue;}
  const qty=Number(raw);
  if(qty>0){
   const subtotal=qty*v.price_minor;
   total+=subtotal;quantity+=qty;
   lines.push({sku:v.sku,label:v.item+' — '+v.label,quantity:qty,subtotal,editable:!field.disabled});
  }
 }
 return {total,quantity,lines,invalid};
}
export function setCartQuantity(form,sku,quantity){
 if(!project.commerce.variants.some(v=>v.sku===sku)||!Number.isInteger(quantity)||quantity<0||quantity>100)return;
 const field=form.elements.namedItem('qty-'+sku);
 if(!field||field.disabled)return;
 field.value=String(quantity);form.dispatchEvent(new Event('input',{bubbles:true}));
}
export function clearCart(form){
 for(const v of project.commerce.variants){
  const field=form.elements.namedItem('qty-'+v.sku);
  if(field&&!field.disabled)field.value='0';
 }
 form.dispatchEvent(new Event('input',{bubbles:true}));
}
export async function requestEstimate(form,signal){
 const response=await fetch("/estimate",{method:"POST",headers:{"Accept":"application/json"},body:new URLSearchParams(new FormData(form)),signal});
 if(!response.ok)throw Error("Estimate unavailable; check your selections.");return response.json();
}
export function estimateMoney(amount,currency){return currency+" "+Math.floor(amount/100)+"."+String(amount%100).padStart(2,"0");}
export function estimateLines(result){return [result.item+" × "+result.quantity,"Unit price: "+estimateMoney(result.unit_minor,result.currency),"Items subtotal: "+estimateMoney(result.subtotal_minor,result.currency),"Add-on: "+estimateMoney(result.addon_minor,result.currency),...(result.addon_lines||[]).map(line=>line.label+": "+estimateMoney(line.amount_minor,result.currency))];}
export function bindEstimate(form,update){
 let pending=null;const rules=[["addon",project.application?.addon],...(project.application?.extra_addons||[]).map(rule=>["addon-"+rule.id,rule])].filter(([key,rule])=>rule&&form.elements.namedItem(key));
 const conditions=()=>{const item=form.elements.namedItem("item").value,raw=form.elements.namedItem("quantity").value,quantity=/^[1-9][0-9]{0,2}$/.test(raw)?Number(raw):0;for(const [key,rule] of rules){const addon=form.elements.namedItem(key),allowed=rule.eligible_items.includes(item)&&quantity>=rule.minimum_quantity&&quantity<=project.application.max_quantity;addon.disabled=!allowed;if(!allowed)addon.checked=false;}};

 const invalidate=()=>{pending?.abort();pending=null;conditions();update({state:"idle"});};
 const submit=async e=>{e.preventDefault();pending?.abort();const controller=new AbortController();pending=controller;update({state:"loading"});try{const result=await requestEstimate(form,controller.signal);if(pending===controller)update({state:"ready",result});}catch(error){if(pending===controller)update({state:"error"});}finally{if(pending===controller)pending=null;}};
 form.addEventListener("submit",submit);form.addEventListener("input",invalidate);form.addEventListener("change",invalidate);const reset=()=>queueMicrotask(invalidate);form.addEventListener("reset",reset);conditions();return ()=>{pending?.abort();pending=null;for(const [key] of rules)form.elements.namedItem(key).disabled=false;form.removeEventListener("submit",submit);form.removeEventListener("input",invalidate);form.removeEventListener("change",invalidate);form.removeEventListener("reset",reset);};
}
export function estimateText(state){return state.state==="ready"?"Estimated total: "+estimateMoney(state.result.total_minor,state.result.currency):state.state==="loading"?"Calculating estimate…":state.state==="error"?"Estimate unavailable; check your selections.":"Calculate to see your estimate."}
export function money(amount){return project.commerce.currency+' '+Math.floor(amount/100)+'.'+String(amount%100).padStart(2,'0');}
'''
REACT_CLIENT=r'''import React,{useState,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import project from './public-project.json';
import {chooseField,chooseItem,cartSummary,setCartQuantity,clearCart,money,bindBooking,bookingLines,bindEstimate,estimateText,estimateLines} from './client-helpers.js';

function EstimateApplication({form}){
 const [state,setState]=useState({state:'idle'});
 useEffect(()=>bindEstimate(form,setState),[form]);
 return <section aria-label="Application estimate result"><h2>Estimate result</h2><p role="status">{estimateText(state)}</p>{state.state==='ready'&&<ul aria-label="Estimate breakdown">{estimateLines(state.result).map((line,i)=><li key={i}>{line}</li>)}</ul>}</section>;
}
const estimate=document.querySelector('form[action="/estimate"]');
if(estimate){const root=document.createElement('div');estimate.after(root);createRoot(root).render(<EstimateApplication form={estimate}/>);}
function CatalogSearch(){
 const [query,setQuery]=useState('');
 const filtered=project.items.filter(item=>item.toLowerCase().includes(query.trim().toLowerCase()));
 return <section aria-label="Interactive catalog search"><h2>Find a catalog item</h2><label>Search catalog <input type="search" value={query} onChange={e=>setQuery(e.target.value)}/></label><button type="button" onClick={()=>setQuery('')} disabled={!query}>Clear catalog search</button><p role="status">{filtered.length} matching items</p><ul>{filtered.map((item,i)=><li key={i}>{item}{chooseField(item)&&<button type="button" onClick={()=>chooseItem(item)}>Choose {item}</button>}</li>)}</ul></section>;
}
function BookingReview({form}){
 const [summary,setSummary]=useState(null);
 useEffect(()=>bindBooking(form,setSummary),[form]);
 return <section aria-label="Interactive booking review"><h2>Review requested booking</h2>{summary&&<dl>{bookingLines(summary).map(([label,value])=><React.Fragment key={label}><dt>{label}</dt><dd>{value}</dd></React.Fragment>)}</dl>}<p role="status">Request only. Availability and acceptance are confirmed by the business; no booking is confirmed here.</p></section>;
}
function CartEstimate({form}){
 const [summary,setSummary]=useState({total:0,quantity:0,lines:[],invalid:[]});
 useEffect(()=>{
  function update(){setSummary(cartSummary(form));}
  const reset=()=>queueMicrotask(update);
  form.addEventListener('input',update);form.addEventListener('change',update);form.addEventListener('reset',reset);update();
  return ()=>{form.removeEventListener('input',update);form.removeEventListener('change',update);form.removeEventListener('reset',reset);};
 },[form]);
 return <section aria-label="Interactive cart estimate"><h2>Estimated items total</h2><p role="status">{money(summary.total)}</p><p>{summary.quantity} items selected</p>{summary.lines.length>0&&<ul>{summary.lines.map(line=><li key={line.sku}><span>{line.label} × {line.quantity}: {money(line.subtotal)}</span> <button type="button" aria-label={'Decrease '+line.label} disabled={!line.editable} onClick={()=>setCartQuantity(form,line.sku,line.quantity-1)}>−</button> <button type="button" aria-label={'Increase '+line.label} disabled={!line.editable||line.quantity>=100} onClick={()=>setCartQuantity(form,line.sku,line.quantity+1)}>+</button> <button type="button" aria-label={'Remove '+line.label} disabled={!line.editable} onClick={()=>setCartQuantity(form,line.sku,0)}>Remove</button></li>)}</ul>}{summary.invalid.length>0&&<p role="alert">Correct invalid quantities before submitting: {summary.invalid.join(', ')}. Total excludes invalid entries.</p>}<button type="button" disabled={!summary.quantity&&!summary.invalid.length} onClick={()=>clearCart(form)}>Clear cart quantities</button><p>Estimate only. The server validates quantities and calculates the submitted total; no payment is collected.</p></section>;
}
const main=document.querySelector('main');
if(main&&project.items.length){
 const root=document.createElement('div');
 root.className='forge-react-catalog';
 main.prepend(root);
 createRoot(root).render(<CatalogSearch/>);
}
const booking=document.querySelector('form[action="/request"]');
if(booking&&project.booking){
 const root=document.createElement('div');root.className='forge-react-estimate';booking.after(root);
 createRoot(root).render(<BookingReview form={booking}/>);
}
const cart=document.querySelector('form[action="/cart"]');
if(cart&&project.commerce){
 const root=document.createElement('div');
 root.className='forge-react-estimate';
 cart.before(root);
 createRoot(root).render(<CartEstimate form={cart}/>);
}
'''
VUE_CLIENT=r'''import {createApp,h,ref,computed,onMounted,onUnmounted} from 'vue';
import project from './public-project.json';
import {chooseField,chooseItem,cartSummary,setCartQuantity,clearCart,money,bindBooking,bookingLines,bindEstimate,estimateText,estimateLines} from './client-helpers.js';
const EstimateApplication={props:['form'],setup(props){
 const state=ref({state:'idle'});let cleanup;onMounted(()=>{cleanup=bindEstimate(props.form,value=>state.value=value);});onUnmounted(()=>cleanup?.());
 return ()=>h('section',{'aria-label':'Application estimate result'},[h('h2','Estimate result'),h('p',{role:'status'},estimateText(state.value)),state.value.state==='ready'?h('ul',{'aria-label':'Estimate breakdown'},estimateLines(state.value.result).map((line,i)=>h('li',{key:i},line))):null]);
}};
const estimate=document.querySelector('form[action="/estimate"]');
if(estimate){const root=document.createElement('div');estimate.after(root);createApp(EstimateApplication,{form:estimate}).mount(root);}
const CatalogSearch={
 setup(){
  const query=ref('');
  const filtered=computed(()=>project.items.filter(item=>item.toLowerCase().includes(query.value.trim().toLowerCase())));
  return ()=>h('section',{'aria-label':'Interactive catalog search'},[
   h('h2','Find a catalog item'),
   h('label',['Search catalog ',h('input',{type:'search',value:query.value,onInput:e=>query.value=e.target.value})]),
   h('button',{type:'button',disabled:!query.value,onClick:()=>query.value=''},'Clear catalog search'),
   h('p',{role:'status'},filtered.value.length+' matching items'),
   h('ul',filtered.value.map((item,i)=>h('li',{key:i},[item,chooseField(item)?h('button',{type:'button',onClick:()=>chooseItem(item)},'Choose '+item):null])))
  ]);
 }
};
const BookingReview={
 props:['form'],
 setup(props){
  const summary=ref(null);let cleanup;
  onMounted(()=>{cleanup=bindBooking(props.form,value=>summary.value=value);});
  onUnmounted(()=>cleanup?.());
  return ()=>h('section',{'aria-label':'Interactive booking review'},[
   h('h2','Review requested booking'),
   summary.value?h('dl',bookingLines(summary.value).flatMap(([label,value])=>[h('dt',{key:label+'-label'},label),h('dd',{key:label+'-value'},value)])):null,
   h('p',{role:'status'},'Request only. Availability and acceptance are confirmed by the business; no booking is confirmed here.')
  ]);
 }
};
const CartEstimate={
 props:['form'],
 setup(props){
  const summary=ref({total:0,quantity:0,lines:[],invalid:[]});
  function update(){summary.value=cartSummary(props.form);}
  const reset=()=>queueMicrotask(update);
  onMounted(()=>{for(const event of ['input','change'])props.form.addEventListener(event,update);props.form.addEventListener('reset',reset);update();});
  onUnmounted(()=>{for(const event of ['input','change'])props.form.removeEventListener(event,update);props.form.removeEventListener('reset',reset);});
  return ()=>h('section',{'aria-label':'Interactive cart estimate'},[
   h('h2','Estimated items total'),
   h('p',{role:'status'},money(summary.value.total)),
   h('p',summary.value.quantity+' items selected'),
   summary.value.lines.length?h('ul',summary.value.lines.map(line=>h('li',{key:line.sku},[h('span',line.label+' × '+line.quantity+': '+money(line.subtotal)), ' ', h('button',{type:'button','aria-label':'Decrease '+line.label,disabled:!line.editable,onClick:()=>setCartQuantity(props.form,line.sku,line.quantity-1)},'−'),' ',h('button',{type:'button','aria-label':'Increase '+line.label,disabled:!line.editable||line.quantity>=100,onClick:()=>setCartQuantity(props.form,line.sku,line.quantity+1)},'+'),' ',h('button',{type:'button','aria-label':'Remove '+line.label,disabled:!line.editable,onClick:()=>setCartQuantity(props.form,line.sku,0)},'Remove')]))):null,
   summary.value.invalid.length?h('p',{role:'alert'},'Correct invalid quantities before submitting: '+summary.value.invalid.join(', ')+'. Total excludes invalid entries.'):null,
   h('button',{type:'button',disabled:!summary.value.quantity&&!summary.value.invalid.length,onClick:()=>clearCart(props.form)},'Clear cart quantities'),
   h('p','Estimate only. The server validates quantities and calculates the submitted total; no payment is collected.')
  ]);
 }
};
const main=document.querySelector('main');
if(main&&project.items.length){
 const root=document.createElement('div');
 root.className='forge-react-catalog';
 main.prepend(root);
 createApp(CatalogSearch).mount(root);
}
const booking=document.querySelector('form[action="/request"]');
if(booking&&project.booking){
 const root=document.createElement('div');root.className='forge-react-estimate';booking.after(root);
 createApp(BookingReview,{form:booking}).mount(root);
}
const cart=document.querySelector('form[action="/cart"]');
if(cart&&project.commerce){
 const root=document.createElement('div');
 root.className='forge-react-estimate';
 cart.before(root);
 createApp(CartEstimate,{form:cart}).mount(root);
}
'''
def adapt(files,target):
    if not isinstance(target,str) or target not in TARGETS:
        raise ValueError("Unsupported framework target")
    report=audit(files)
    if report["passed"]!=report["total"]:
        raise ValueError("Resolve static QA before framework export")
    original=dict(files)
    pages={name:source(value) for name,value in files.items() if name.endswith(".html")}
    original["framework/package.json"]=json.dumps({"name":"forge-generated-"+target,"version":"1.0.0","private":True,"type":"module","scripts":{"build":"node build.mjs"},"dependencies":TARGETS[target]},indent=2)
    original["framework/pages.json"]=json.dumps({"target":target,"files":sorted(files),"pages":pages},ensure_ascii=False)
    original["framework/build.mjs"]=BUILD
    original["framework/LICENSE-"+target+".txt"]=Path(__file__).with_name("framework_"+("react" if target=="react-client" else "vue" if target=="vue-client" else "next" if target=="next-client" else target)+"_LICENSE.txt").read_text(encoding="utf-8")
    if target in {"react-client","vue-client","next-client"}:
        project=json.loads(files["project.json"])
        commerce=project.get("commerce")
        public_commerce={"currency":commerce["currency"],"variants":[{k:v[k] for k in ("sku","item","label","price_minor")} for v in commerce["variants"]]} if commerce and "request" in project["sections"] else None
        from forge_industries import profile
        settings=project["business_settings"]
        booking=None
        if "request" in project["sections"] and not commerce and profile(project["industry"])["module"] in {"appointment","reservation"}:
            booking={"providers":[{"name":name,"services":row["services"]} for name,row in settings["providers"].items()],
                     "durations":{item:settings["service_minutes"].get(item,settings["slot_minutes"]) for item in project["items"] if settings["service_minutes"].get(item,settings["slot_minutes"]) is not None}}
            if settings["hours"] is not None:
                booking["hours"]=settings["hours"]
        original["framework/public-project.json"]=json.dumps({"items":project["items"] if "catalog" in project["sections"] else [],"commerce":public_commerce,"booking":booking,"application":project.get("application")},ensure_ascii=False)
        original["framework/client.js" if target=="vue-client" else "framework/client.jsx"]=VUE_CLIENT if target=="vue-client" else REACT_CLIENT
        original["framework/client-helpers.js"]=CLIENT_HELPERS
        original["framework/LICENSE-esbuild.txt"]=Path(__file__).with_name("framework_esbuild_LICENSE.txt").read_text(encoding="utf-8")
    if target in {"next","next-client"}:
        original["framework/LICENSE-react.txt"]=Path(__file__).with_name("framework_react_LICENSE.txt").read_text(encoding="utf-8")
        original["framework/next.config.mjs"]="export default {output:'export',images:{unoptimized:true},experimental:{cpus:1}};\n"
        original["framework/lib/forge-page.js"]=NEXT_PAGE
        for name in pages:
            slug=name[:-5]
            original["framework/pages/"+slug+".js"]="import {ForgePage} from '../lib/forge-page';\nexport default function Page(){return <ForgePage slug="+json.dumps(slug)+" />;}\n"
    if target=="tailwind":
        original["framework/tailwind.input.css"]='@import "tailwindcss/theme.css" layer(theme);\n@import "tailwindcss/utilities.css" layer(utilities) source(none);\n@source inline("min-w-0 max-w-full wrap-break-word text-balance");\n'
    original["framework/README.md"]="Optional "+target+" isolated build adapter. Install pinned direct dependencies explicitly with npm install --ignore-scripts inside framework/, inspect the generated lockfile and audit before reuse, then npm run build. Run python server.py in ../framework-site/. React-client, Vue-client and Next-client add bundled first-party catalog selection, itemized cart estimates and booking review with service-aware provider filtering; existing native forms and server validation remain intact if JavaScript is unavailable. No full-page hydration or live development server. The Tailwind target adds a small compiled utility layer while retaining original CSS; it is not a complete utility-class conversion. Next and Next-client perform a Next.js static export, then retain the server-rendered page markup and original business runtime, without Next bootstrap scripts or hydration. Next-client adds the same isolated React client enhancements. Original static export works without Node. Framework build dependencies are not included in the archive and their transitive versions are not pinned until installation. No automatic installation in Forge."
    original["FRAMEWORK_SOURCE.json"]=json.dumps({"target":target,"dependencies":TARGETS[target],"license":"MIT","mode":"Next static-export markup with isolated React client enhancement" if target=="next-client" else "React client enhancement" if target=="react-client" else "Vue client enhancement" if target=="vue-client" else "compiled Tailwind utility layer" if target=="tailwind" else "Next static-export markup" if target=="next" else "static server rendering","runtime":"Python business server; no Node required after build","source":{"next-client":"https://github.com/vercel/next.js/tree/v16.5.1","vue-client":"https://github.com/vuejs/core/tree/v3.5.47","react-client":"https://github.com/react/react/tree/v19.3.1","react":"https://github.com/react/react/tree/v19.3.1","vue":"https://github.com/vuejs/core/tree/v3.5.47","tailwind":"https://github.com/tailwindlabs/tailwindcss/tree/v4.1.18","next":"https://github.com/vercel/next.js/tree/v16.5.1"}[target]},indent=2)
    return finalize(original,json.loads(files["THIRD_PARTY.json"]))

def export_framework(service,token,brief,target):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,value in adapt(assemble(service,token,brief),target).items():
            z.writestr(name,value)
    return out.getvalue()
