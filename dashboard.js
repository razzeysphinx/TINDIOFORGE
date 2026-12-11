"use strict";
let token="";
const el=id=>document.getElementById(id);
const message=value=>{el("message").textContent=value;};
async function api(path,data){
 const headers={};if(token)headers.Authorization="Bearer "+token;
 if(data!==undefined)headers["Content-Type"]="application/json";
 const r=await fetch(path,{method:data===undefined?"GET":"POST",headers,body:data===undefined?undefined:JSON.stringify(data)});
 if(!r.ok)throw Error("Request failed ("+r.status+")");
 return r.json();
}
function bind(id,fn){el(id).addEventListener("submit",async e=>{e.preventDefault();try{await fn(Object.fromEntries(new FormData(e.target)));}catch(err){message(err.message);}});}
async function search(q=""){
 const rows=await api("/catalog?q="+encodeURIComponent(q));el("rows").replaceChildren();el("catalog-table").hidden=rows.length===0;el("catalog-empty").hidden=rows.length!==0;
 for(const row of rows){const tr=document.createElement("tr");for(const value of [row.id+' · '+row.name,row.category,row.sha,row.license,row.status]){const td=document.createElement("td");td.textContent=value;tr.append(td);}el("rows").append(tr);}
 message(rows.length+" resource versions");
}
bind("login",async data=>{token=(await api("/login",data)).token;el("login").reset();const who=await api("/identity");el("identity").textContent=who.username+" · "+who.role;el("signin").hidden=true;el("workspace").hidden=false;el("admin").hidden=who.role!=="admin";el("admin-nav").hidden=who.role!=="admin";await search();await loadCollections();await loadProjects();await loadUpstream();await loadDesigns();await loadProfiles();await loadMotion();await loadComponents();await loadMedia();await loadStarters();await loadAuditCatalog();syncCanvas();});
bind("search",data=>search(data.q));
bind("register",async data=>{await api("/resources",data);el("register").reset();await search();});
el("logout").addEventListener("click",async()=>{try{await api("/logout",{});}catch(err){message(err.message);}finally{token="";el("upstream-frame").srcdoc="";el("upstream-list").replaceChildren();el("resource-frame").srcdoc="";currentProject=null;savedProjects=[];el("saved-projects").replaceChildren(new Option("New project",""));el("generator").reset();el("collection-list").replaceChildren();el("preview").srcdoc="";el("rows").replaceChildren();el("identity").textContent="";el("workspace").hidden=true;el("signin").hidden=false;}});

bind("review",async data=>{data.resource_id=Number(data.resource_id);data.approve=data.approve==="true";await api("/review",data);el("review").reset();await search();await loadUpstream();el("upstream-frame").srcdoc="";previewGeneration++;el("preview").srcdoc="";});

function brief(){const data=Object.fromEntries(new FormData(el("generator")));data.items=data.items.split("\n").map(s=>s.trim()).filter(Boolean);data.fragment_ids=Array.from(el("project-fragments").selectedOptions,o=>Number(o.value));data.design=designBrief();data.content=contentBrief();data.effect=projectEffect;data.component_blocks=projectComponents;data.business_settings=businessBrief();data.commerce=el("commerce-config").value.trim()?JSON.parse(el("commerce-config").value):null;data.pages=projectPages;data.media=projectMedia;data.canvas_motion=siteMotion;data.sections=sectionOrder.filter(s=>enabledSections.has(s));data.canvas=canvasBrief();return data;}
bind("generator",async()=>{await renderProjectPreview();message("Preview generated");});
el("export").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const result=await api("/generate",brief());const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:"application/zip"}));const a=document.createElement("a");a.href=url;a.download="forge-project.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);message("Export generated");}catch(err){message(err.message);}});

bind("discover",async data=>{const result=await api("/discover",data);await search();message(result.new_version?"New version quarantined":"Version already registered");});
async function loadCollections(){const rows=await api("/collections");el("collection-list").replaceChildren();for(const row of rows){const li=document.createElement("li");li.textContent=row.collection+" · "+row.id+" · "+row.name+" · "+row.sha;el("collection-list").append(li);}}
bind("collection",async data=>{data.resource_id=Number(data.resource_id);await api("/collections/add",data);await loadCollections();});
el("remove-collection").addEventListener("click",async()=>{try{if(!el("collection").reportValidity())return;const data=Object.fromEntries(new FormData(el("collection")));data.resource_id=Number(data.resource_id);await api("/collections/remove",data);await loadCollections();}catch(err){message(err.message);}});

let currentProject=null;
let savedProjects=[];
async function loadProjects(){savedProjects=await api("/projects");const select=el("saved-projects");select.replaceChildren(new Option("New project",""));for(const p of savedProjects)select.add(new Option(p.brief.name,String(p.id)));select.value=currentProject?String(currentProject.id):"";el("duplicate-project").disabled=!currentProject;await loadHistory();}
el("saved-projects").addEventListener("change",async()=>{currentProject=savedProjects.find(p=>String(p.id)===el("saved-projects").value)||null;el("generator").reset();el("preview").srcdoc="";if(currentProject){for(const [k,v] of Object.entries(currentProject.brief)){const field=el("generator").elements.namedItem(k);if(field)field.value=Array.isArray(v)?v.join("\n"):v;}}try{await loadHistory();}catch(err){message(err.message);}});
el("save-project").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const data={brief:brief()};if(currentProject){data.project_id=currentProject.id;data.revision=currentProject.revision;}currentProject=await api("/projects/save",data);await loadProjects();message("Project saved");}catch(err){message(err.message);}});

async function loadHistory(){
 const select=el("revision-history");select.replaceChildren();select.disabled=true;el("restore-revision").disabled=true;
 el("duplicate-project").disabled=!currentProject;
 if(!currentProject)return;
 const rows=await api("/projects/history",{project_id:currentProject.id});
 for(const row of rows)select.add(new Option("Revision "+row.revision+" · "+row.brief.name,String(row.revision)));
 select.disabled=!rows.length;el("restore-revision").disabled=!rows.length;
}
el("restore-revision").addEventListener("click",async()=>{
 try{
 if(!currentProject)return;
 currentProject=await api("/projects/restore",{project_id:currentProject.id,revision:currentProject.revision,target_revision:Number(el("revision-history").value)});
 await loadProjects();
 const saved=savedProjects.find(p=>p.id===currentProject.id);
 for(const [k,v] of Object.entries(saved.brief)){const field=el("generator").elements.namedItem(k);if(field)field.value=Array.isArray(v)?v.join("\n"):v;}
 setSections(saved.brief);setFragments(saved.brief);applyDesign(saved.brief.design);applyContent(saved.brief.content);applyEffect(saved.brief.effect);applyComponents(saved.brief.component_blocks);applyBusiness(saved.brief.business_settings);applyCommerce(saved.brief.commerce);applyPages(saved.brief.pages);applyMedia(saved.brief.media);applySiteMotion(saved.brief.canvas_motion);applyCanvas(saved.brief.canvas);el("preview").srcdoc="";message("Revision restored");
 }catch(err){message(err.message);}
});

bind("resource-preview",async data=>{data.resource_id=Number(data.resource_id);el("resource-frame").srcdoc="";el("resource-frame").srcdoc=(await api("/resource-preview",data)).html;});

const defaultSections=["catalog","information","request"];
const availableSections=[...defaultSections,"faq","about"];
let sectionOrder=[...availableSections];
let enabledSections=new Set(defaultSections);
function renderSections(){
 const list=el("section-order");list.replaceChildren();
 sectionOrder.forEach((s,i)=>{
 const li=document.createElement("li"),label=document.createElement("label"),check=document.createElement("input");
 li.draggable=true;li.addEventListener("dragstart",e=>e.dataTransfer.setData("text/plain",s));li.addEventListener("dragover",e=>e.preventDefault());li.addEventListener("drop",e=>{e.preventDefault();const from=sectionOrder.indexOf(e.dataTransfer.getData("text/plain"));if(from>=0&&from!==i){const [item]=sectionOrder.splice(from,1);sectionOrder.splice(i,0,item);renderSections();queuePreview();}});
 check.type="checkbox";check.checked=enabledSections.has(s);check.addEventListener("change",()=>{if(check.checked)enabledSections.add(s);else enabledSections.delete(s);queuePreview();});
 label.append(check,document.createTextNode(" "+s));li.append(label);
 for(const delta of [-1,1]){const b=document.createElement("button");b.type="button";b.textContent=delta===-1?"Move up":"Move down";b.setAttribute("aria-label",b.textContent+" "+s);b.disabled=i+delta<0||i+delta>=sectionOrder.length;b.addEventListener("click",()=>{[sectionOrder[i],sectionOrder[i+delta]]=[sectionOrder[i+delta],sectionOrder[i]];renderSections();queuePreview();});li.append(b);}
 list.append(li);
 });
}
function setSections(brief){const active=brief?.sections||defaultSections;sectionOrder=[...active,...availableSections.filter(s=>!active.includes(s))];enabledSections=new Set(active);renderSections();}
renderSections();
el("saved-projects").addEventListener("change",()=>{setSections(currentProject?.brief);setFragments(currentProject?.brief);applyDesign(currentProject?.brief?.design);applyContent(currentProject?.brief?.content);applyEffect(currentProject?.brief?.effect);applyComponents(currentProject?.brief?.component_blocks);applyBusiness(currentProject?.brief?.business_settings);applyCommerce(currentProject?.brief?.commerce);applyPages(currentProject?.brief?.pages);applyMedia(currentProject?.brief?.media);applySiteMotion(currentProject?.brief?.canvas_motion);applyCanvas(currentProject?.brief?.canvas);});
el("logout").addEventListener("click",()=>{setSections(null);setFragments(null);applyDesign(null);applyContent(null);applyEffect(null);applyComponents(null);applyBusiness(null);applyCommerce(null);applyPages(null);applyMedia(null);applySiteMotion(null);applyCanvas(null);el("revision-history").replaceChildren();el("revision-history").disabled=true;el("restore-revision").disabled=true;});

async function loadUpstream(){const rows=await api("/upstream");const select=el("upstream-list"), project=el("project-fragments"), selected=Array.from(project.selectedOptions,o=>Number(o.value));select.replaceChildren(new Option("Choose fragment",""));project.replaceChildren();for(const row of rows){const label=row.path+" @ "+row.sha.slice(0,8);select.add(new Option(label+(row.exportable?"":" (preview only)"),String(row.id)));if(row.exportable)project.add(new Option(label,String(row.id)));}setFragments({fragment_ids:selected});syncCanvas();}
bind("upstream-import",async data=>{data.resource_id=Number(data.resource_id);await api("/upstream/import",data);await loadUpstream();message("Reviewed HTML fragment imported");});
bind("upstream-preview",async data=>{el("upstream-frame").srcdoc="";el("upstream-frame").srcdoc=(await api("/upstream/preview",{fragment_id:Number(data.fragment_id)})).html;});

function setFragments(brief){const selected=brief?.fragment_ids||[],project=el("project-fragments");for(const option of Array.from(project.options))if(option.dataset.unavailable)option.remove();for(const option of project.options)option.selected=selected.includes(Number(option.value));for(const id of selected){if(Array.from(project.options).some(o=>Number(o.value)===id))continue;const option=new Option("Unavailable or revoked fragment #"+id,String(id),false,true);option.disabled=true;option.dataset.unavailable="1";project.add(option);}updateUnavailable();}
function updateUnavailable(){const count=el("project-fragments").querySelectorAll("[data-unavailable]").length;el("fragment-warning").textContent=count?count+" unavailable selection(s) preserved. Preview/export will reject these until approved again or explicitly removed.":"";el("remove-unavailable").disabled=!count;}
el("remove-unavailable").addEventListener("click",()=>{for(const option of el("project-fragments").querySelectorAll("[data-unavailable]"))option.remove();updateUnavailable();queuePreview();message("Unavailable components explicitly removed from draft");});

el("recommend").addEventListener("click",async()=>{
 try{
 const field=el("generator").elements.namedItem("industry");
 const result=await api("/recommend",{industry:field.value});
 el("generator").elements.namedItem("accent").value=result.accent;
 setSections(result);
 el("generator").elements.namedItem("layout").value=result.layout;
 setFragments({fragment_ids:result.components.map(c=>c.id)});syncCanvas();
 el("blueprint-reason").textContent=result.catalog_label+" · "+result.information_label+" · "+result.components.length+" compatible approved fragments. "+result.method;
 }catch(err){message(err.message);}
});

async function loadJobs(){el("job-results").textContent=JSON.stringify(await api("/jobs"),null,2);}
bind("job-create",async data=>{await api("/jobs/create",{resource_ids:data.ids.split(",").map(s=>Number(s.trim()))});await loadJobs();});
bind("job-step",async data=>{await api("/jobs/step",{job_id:Number(data.job_id)});await loadJobs();await search();});
el("job-cancel").addEventListener("click",async()=>{try{await api("/jobs/cancel",{job_id:Number(el("job-step").elements.namedItem("job_id").value)});await loadJobs();}catch(err){message(err.message);}});
el("job-refresh").addEventListener("click",async()=>{try{await loadJobs();}catch(err){message(err.message);}});
bind("inventory",async data=>{data.resource_id=Number(data.resource_id);el("inventory-results").textContent=JSON.stringify(await api("/inventory/scan",data),null,2);});
el("logout").addEventListener("click",()=>{el("job-results").textContent="";el("inventory-results").textContent="";});

const designDefaults={font:"system",density:"balanced",radius:"square",motion:"none",body_size:"standard",heading_size:"standard",content_width:"standard"};
let presets=[];
function designBrief(){return Object.fromEntries(Object.keys(designDefaults).map(k=>[k,el("design-"+k).value]));}
function applyDesign(design){for(const [k,v] of Object.entries({...designDefaults,...design}))el("design-"+k).value=v;}
async function loadDesigns(){presets=await api("/designs");const select=el("design-presets");select.replaceChildren(new Option("Choose preset",""));for(const preset of presets)select.add(new Option(preset.name,String(preset.id)));}
el("design-presets").addEventListener("change",()=>{const preset=presets.find(p=>String(p.id)===el("design-presets").value);if(preset){applyDesign(preset.design);el("generator").elements.namedItem("accent").value=preset.accent;el("design-name").value=preset.name;}});
el("save-design").addEventListener("click",async()=>{try{await api("/designs/save",{name:el("design-name").value,accent:el("generator").elements.namedItem("accent").value,design:designBrief()});await loadDesigns();message("Design system saved");}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{presets=[];el("design-presets").replaceChildren();el("design-name").value="";});

bind("manifest",async data=>{data.resource_id=Number(data.resource_id);el("manifest-results").textContent=JSON.stringify(await api("/versions/manifest",data),null,2);});
bind("activate-version",async data=>{data.resource_id=Number(data.resource_id);await api("/versions/activate",data);message("Active version updated");});
el("quality").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;el("quality-results").textContent=JSON.stringify(await api("/quality",brief()),null,2);}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{el("manifest-results").textContent="";el("quality-results").textContent="";});

async function loadSchedules(){el("schedule-results").textContent=JSON.stringify(await api("/schedules"),null,2);}
bind("schedule",async data=>{data.resource_id=Number(data.resource_id);data.interval_hours=Number(data.interval_hours);data.enabled=data.enabled==="true";await api("/schedules/set",data);await loadSchedules();});
el("schedule-refresh").addEventListener("click",async()=>{try{await loadSchedules();}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{el("schedule-results").textContent="";});

async function loadProfiles(){const rows=await api("/profiles");const select=el("generator").elements.namedItem("industry"), prior=select.value;select.replaceChildren(...rows.map(p=>new Option(p.label,p.id)));select.value=prior||"restaurant";}
function contentBrief(){return {information:el("content-information").value,about:el("content-about").value,faq:el("content-faq").value.split("\n").filter(s=>s.trim()).map(line=>{const index=line.indexOf("|");return {question:index<0?line:line.slice(0,index).trim(),answer:index<0?"":line.slice(index+1).trim()};})};}
function applyContent(content){el("content-information").value=content?.information||"";el("content-about").value=content?.about||"";el("content-faq").value=(content?.faq||[]).map(row=>row.question+" | "+row.answer).join("\n");}

let projectEffect=null;
let motionCatalog=[];
let lastMotion=null;
async function loadMotion(){motionCatalog=await api("/motion");el("motion-effect").replaceChildren(...motionCatalog.map(row=>new Option(row.name,row.id)));motionControls();}
function motionConfig(){const form=el("motion-playground"),data=Object.fromEntries(new FormData(form));return {effect:data.effect,color:data.color,duration:Number(data.duration),intensity:Number(data.intensity??form.elements.namedItem("intensity").value),reduced:form.elements.namedItem("reduced").checked};}
function applyEffect(config){projectEffect=config||null;el("active-effect").textContent=projectEffect?"Project effect: "+projectEffect.effect:"No project effect selected";}
bind("motion-playground",async()=>{lastMotion=await api("/motion/preview",motionConfig());el("motion-frame").srcdoc=lastMotion.html;el("motion-source").textContent=lastMotion.markup+"\n\n"+lastMotion.css;el("motion-description").textContent=motionCatalog.find(r=>r.id===lastMotion.config.effect)?.description||"";});
el("motion-apply").addEventListener("click",async()=>{try{const result=await api("/motion/preview",motionConfig());applyEffect(result.config);queuePreview();message("Effect applied to project");}catch(err){message(err.message);}});
el("motion-remove").addEventListener("click",()=>{applyEffect(null);queuePreview();});
el("motion-download").addEventListener("click",async()=>{try{const result=await api("/motion/preview",motionConfig());const url=URL.createObjectURL(new Blob([JSON.stringify(result.config,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="forge-motion.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{lastMotion=null;el("motion-frame").srcdoc="";el("motion-source").textContent="";el("motion-description").textContent="";});

let projectComponents=[];
let componentEditIndex=-1;
let previewGeneration=0;
let previewTimer=null;
async function loadComponents(){const rows=await api("/components");el("component-type").replaceChildren(...rows.map(row=>new Option(row.name,row.id)));}
function componentBrief(){const data=Object.fromEntries(new FormData(el("component-editor")));return {component:data.component,title:data.title,rows:data.rows.split("\n").filter(s=>s.trim()).map(line=>{const i=line.indexOf("|");return {label:i<0?line:line.slice(0,i).trim(),value:i<0?"":line.slice(i+1).trim()};})};}
bind("component-editor",async()=>{el("component-frame").srcdoc=(await api("/components/preview",componentBrief())).html;});
el("component-add").addEventListener("click",async()=>{try{const result=await api("/components/preview",componentBrief());if(componentEditIndex>=0){projectComponents[componentEditIndex]=result.config;componentEditIndex=-1;}else{if(projectComponents.length>=5)throw Error("Maximum five components");projectComponents.push(result.config);}renderProjectComponents();queuePreview();message("Project component saved");}catch(err){message(err.message);}});
function renderProjectComponents(){const list=el("project-components");list.replaceChildren();projectComponents.forEach((block,i)=>{const li=document.createElement("li");li.append(document.createTextNode(block.title+" ("+block.component+") "));for(const action of ["Edit","Move up","Move down","Remove"]){const button=document.createElement("button");button.type="button";button.textContent=action;button.setAttribute("aria-label",action+" component "+(i+1));button.disabled=(action==="Move up"&&i===0)||(action==="Move down"&&i===projectComponents.length-1);button.addEventListener("click",()=>{if(action==="Edit"){componentEditIndex=i;const form=el("component-editor");form.elements.namedItem("component").value=block.component;form.elements.namedItem("title").value=block.title;form.elements.namedItem("rows").value=block.rows.map(r=>r.label+" | "+r.value).join("\n");form.scrollIntoView({block:"center"});return;}componentEditIndex=-1;if(action==="Remove"){remapComponentLayout(i,null);projectComponents.splice(i,1);}else{const target=i+(action==="Move up"?-1:1);remapComponentLayout(i,target);[projectComponents[i],projectComponents[target]]=[projectComponents[target],projectComponents[i]];}renderProjectComponents();queuePreview();});li.append(button);}list.append(li);});}
function applyComponents(blocks){projectComponents=Array.isArray(blocks)?structuredClone(blocks):[];componentEditIndex=-1;renderProjectComponents();}
async function renderProjectPreview(){const generation=++previewGeneration;const result=await api("/preview",{...brief(),preview_page:el("preview-page").value});if(generation===previewGeneration&&token)el("preview").srcdoc=result.html;}
function queuePreview(){syncCanvas();clearTimeout(previewTimer);if(!el("live-preview").checked||!token)return;previewTimer=setTimeout(()=>{if(el("generator").checkValidity())renderProjectPreview().catch(err=>message(err.message));},350);}
el("generator").addEventListener("input",queuePreview);
el("generator").addEventListener("change",queuePreview);
el("live-preview").addEventListener("change",queuePreview);
for(const button of document.querySelectorAll("[data-viewport]"))button.addEventListener("click",()=>{const value=button.dataset.viewport;el("preview").style.width=value==="full"?"100%":value+"px";el("preview").style.maxWidth="100%";});
el("logout").addEventListener("click",()=>{previewGeneration++;clearTimeout(previewTimer);el("live-preview").checked=false;el("component-editor").reset();el("component-frame").srcdoc="";});

async function vulnerabilityAction(path){try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);el("vulnerability-results").textContent=JSON.stringify(await api(path,data),null,2);}catch(err){message(err.message);}}
el("vulnerability-scan").addEventListener("click",()=>vulnerabilityAction("/vulnerabilities/scan"));
el("vulnerability-read").addEventListener("click",()=>vulnerabilityAction("/vulnerabilities/get"));
el("logout").addEventListener("click",()=>{el("vulnerability-results").textContent="";});

function businessBrief(){const capacity=el("slot-capacity").value;const stock={};for(const line of el("stock-config").value.split("\n").filter(s=>s.trim())){const i=line.lastIndexOf("|");if(i<0||!line.slice(i+1).trim())throw Error("Stock rows require item | quantity");const key=line.slice(0,i).trim();if(Object.hasOwn(stock,key))throw Error("Duplicate stock item");Object.defineProperty(stock,key,{value:Number(line.slice(i+1).trim()),enumerable:true});}const minutes=el("slot-minutes").value;const durations=Object.create(null);for(const line of el("service-minutes").value.split("\n").filter(s=>s.trim())){const i=line.lastIndexOf("|");if(i<0||!line.slice(i+1).trim())throw Error("Duration rows require item | minutes");const key=line.slice(0,i).trim();if(Object.hasOwn(durations,key))throw Error("Duplicate duration item");durations[key]=Number(line.slice(i+1).trim());}const providers=Object.create(null);for(const line of el("providers-config").value.split("\n").filter(s=>s.trim())){const parts=line.split("|").map(s=>s.trim());if(parts.length<3||parts.some(s=>!s)||Object.hasOwn(providers,parts[0]))throw Error("Provider rows require provider | capacity | services");providers[parts[0]]={capacity:Number(parts[1]),services:parts.slice(2)};}return {slot_capacity:capacity===""?null:Number(capacity),stock,slot_minutes:minutes===""?null:Number(minutes),service_minutes:durations,providers,hours:el("hours-config").value.trim()?JSON.parse(el("hours-config").value):null};}
function applyBusiness(settings){el("hours-config").value=settings?.hours?JSON.stringify(settings.hours,null,2):"";el("slot-capacity").value=settings?.slot_capacity??"";el("providers-config").value=Object.entries(settings?.providers||{}).map(([k,v])=>[k,v.capacity,...v.services].join(" | ")).join("\n");el("slot-minutes").value=settings?.slot_minutes??"";el("service-minutes").value=Object.entries(settings?.service_minutes||{}).map(([k,v])=>k+" | "+v).join("\n");el("stock-config").value=Object.entries(settings?.stock||{}).map(([k,v])=>k+" | "+v).join("\n");}

el("seed-references").addEventListener("click",async()=>{try{const rows=await api("/seed/references",{});await search();message(rows.length+" curated references registered or already present; approvals unchanged");}catch(err){message(err.message);}});

function motionControls(){const row=motionCatalog.find(r=>r.id===el("motion-effect").value);const field=el("motion-playground").elements.namedItem("intensity");field.disabled=row?.intensity_adjustable===false;el("motion-description").textContent=row?.description||"";}
el("motion-effect").addEventListener("change",motionControls);

let projectPages=[];
let pageEditIndex=-1;
function renderPages(){const list=el("project-pages"),picker=el("preview-page"),selected=picker.value;list.replaceChildren();picker.replaceChildren(new Option("Home","index.html"));projectPages.forEach((page,i)=>{picker.add(new Option(page.title,page.slug+".html"));const li=document.createElement("li");li.append(document.createTextNode(page.title+" / "+page.slug+" "));for(const action of ["Edit","Move up","Move down","Remove"]){const b=document.createElement("button");b.type="button";b.textContent=action;b.setAttribute("aria-label",action+" page "+page.title);b.disabled=(action==="Move up"&&i===0)||(action==="Move down"&&i===projectPages.length-1);b.addEventListener("click",()=>{if(action==="Edit"){pageEditIndex=i;for(const k of ["slug","title","body"])el("page-editor").elements.namedItem(k).value=page[k];el("page-nav-label").value=page.nav_label||"";el("page-description").value=page.description||"";el("page-show-nav").checked=page.show_in_nav!==false;el("page-components-config").value=page.component_blocks?JSON.stringify(page.component_blocks,null,2):"";el("page-canvas-config").value=page.canvas?JSON.stringify(page.canvas,null,2):"";}else{if(action==="Remove")projectPages.splice(i,1);else{const target=i+(action==="Move up"?-1:1);[projectPages[i],projectPages[target]]=[projectPages[target],projectPages[i]];}pageEditIndex=-1;el("page-editor").reset();renderPages();queuePreview();}});li.append(b);}list.append(li);});picker.value=Array.from(picker.options).some(o=>o.value===selected)?selected:"index.html";}
function applyPages(pages){projectPages=Array.isArray(pages)?structuredClone(pages):[];pageEditIndex=-1;el("page-editor").reset();el("preview-page").value="index.html";renderPages();}
bind("page-editor",async data=>{if(pageEditIndex<0&&projectPages.length>=6)throw Error("Maximum six pages");if(projectPages.some((p,i)=>p.slug===data.slug&&i!==pageEditIndex)||["index","style","server","request","project","tokens","quality","motion","components","licenses"].includes(data.slug))throw Error("Choose a unique non-reserved slug");data.nav_label=el("page-nav-label").value.trim();data.description=el("page-description").value.trim();data.show_in_nav=el("page-show-nav").checked;const components=el("page-components-config").value.trim(),canvas=el("page-canvas-config").value.trim();if(components)data.component_blocks=JSON.parse(components);if(canvas)data.canvas=JSON.parse(canvas);const checked=await api("/pages/validate",{page:data});if(pageEditIndex<0)projectPages.push(checked);else projectPages[pageEditIndex]=checked;pageEditIndex=-1;el("page-editor").reset();renderPages();queuePreview();message("Page saved to current draft");});
el("new-page").addEventListener("click",()=>{pageEditIndex=-1;el("page-editor").reset();});
el("preview-page").addEventListener("change",()=>{if(el("generator").reportValidity())renderProjectPreview().catch(err=>message(err.message));});

async function inventoryAction(path,download=false){try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);const result=await api(path,data);el("inventory-results").textContent=JSON.stringify(result,null,2);if(download){const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="forge-sbom.cdx.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}}catch(err){message(err.message);}}
el("lockfile-read").addEventListener("click",()=>inventoryAction("/inventory/lockfile"));
el("sbom-download").addEventListener("click",()=>inventoryAction("/inventory/sbom",true));

el("compatibility").addEventListener("click",async()=>{try{const b=brief();el("quality-results").textContent=JSON.stringify(await api("/compatibility",{fragment_ids:b.fragment_ids,component_blocks:b.component_blocks,layout:b.layout}),null,2);}catch(err){message(err.message);}});

let projectMedia=null;
let mediaRows=[];
async function loadMedia(){mediaRows=await api("/media");for(const id of ["media-first","media-second","media-delete-id"]){const select=el(id),prior=select.value;select.replaceChildren(new Option("Choose image",""),...mediaRows.map(a=>new Option(a.name,String(a.id))));if(mediaRows.some(a=>String(a.id)===prior))select.value=prior;}const picker=el("site-motion-assets");const ids=siteMotion?.asset_ids||[];picker.replaceChildren(...mediaRows.map(a=>new Option(a.name,String(a.id),false,ids.includes(a.id))));}
async function encodeImage(file){if(!file||!["image/png","image/jpeg","image/webp"].includes(file.type)||file.size>6*1024*1024)throw Error("Choose PNG, JPEG or WebP up to 6 MB");const image=await createImageBitmap(file);try{if(image.width*image.height>16000000)throw Error("Image exceeds 16 megapixels");const scale=Math.min(1,320/image.width,320/image.height),c=document.createElement("canvas");c.width=Math.max(1,Math.round(image.width*scale));c.height=Math.max(1,Math.round(image.height*scale));const ctx=c.getContext("2d",{alpha:false});ctx.fillStyle="#fff";ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(image,0,0,c.width,c.height);return c.toDataURL("image/png").split(",")[1];}finally{image.close();}}
bind("media-upload",async data=>{const png=await encodeImage(el("media-file").files[0]);await api("/media/upload",{name:data.name,alt:data.alt,png,authorized:el("media-rights").checked});el("media-upload").reset();await loadMedia();message("Local image stored");});
function applyMedia(config){projectMedia=config||null;el("media-active").textContent=projectMedia?"Project image effect: "+projectMedia.mode:"No image effect selected.";const form=el("media-effect");form.elements.namedItem("title").value=projectMedia?.title||"";form.elements.namedItem("mode").value=projectMedia?.mode||"image-reveal";el("media-first").value=String(projectMedia?.asset_ids?.[0]||"");el("media-second").value=String(projectMedia?.asset_ids?.[1]||"");}
bind("media-effect",async data=>{const first=Number(el("media-first").value),second=Number(el("media-second").value);if(!first||(data.mode!=="image-reveal"&&(!second||second===first)))throw Error("Choose distinct images for the selected effect");applyMedia({mode:data.mode,title:data.title,asset_ids:data.mode==="image-reveal"?[first]:[first,second]});queuePreview();message("Image effect applied");});
el("media-remove").addEventListener("click",()=>{applyMedia(null);queuePreview();});
el("logout").addEventListener("click",()=>{mediaRows=[];el("media-upload").reset();el("media-first").replaceChildren();el("media-second").replaceChildren();});

bind("media-delete",async()=>{const id=Number(el("media-delete-id").value);if(projectMedia?.asset_ids.includes(id)||siteMotion?.asset_ids.includes(id))throw Error("Remove the image from the current draft first");await api("/media/remove",{id});el("media-delete").reset();await loadMedia();message("Unused image deleted");});
el("logout").addEventListener("click",()=>{el("media-delete").reset();el("media-delete-id").replaceChildren();});

el("vulnerability-start").addEventListener("click",async()=>{try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);const result=await api("/vulnerabilities/start",data);el("advisory-job").elements.namedItem("id").value=result.id;el("vulnerability-results").textContent=JSON.stringify(result,null,2);}catch(err){message(err.message);}});
async function advisoryAction(path){try{const form=el("advisory-job");if(!form.reportValidity())return;const id=Number(form.elements.namedItem("id").value);el("vulnerability-results").textContent=JSON.stringify(await api(path,{id}),null,2);}catch(err){message(err.message);}}
bind("advisory-job",()=>advisoryAction("/vulnerabilities/step"));
el("advisory-status").addEventListener("click",()=>advisoryAction("/vulnerabilities/status"));
el("advisory-cancel").addEventListener("click",()=>advisoryAction("/vulnerabilities/cancel"));

let canvasState=[],canvasUndo=[],canvasRedo=[];
function clearCanvasHistory(){canvasUndo=[];canvasRedo=[];}
function rememberCanvas(){canvasUndo.push(structuredClone(canvasState));if(canvasUndo.length>30)canvasUndo.shift();canvasRedo=[];}
function remapComponentLayout(from,to){clearCanvasHistory();if(to===null){canvasState=canvasState.filter(b=>b.key!=="component:"+from);for(const b of canvasState)if(b.key.startsWith("component:")&&Number(b.key.slice(10))>from)b.key="component:"+(Number(b.key.slice(10))-1);}else{for(const b of canvasState){if(b.key==="component:"+from)b.key="component:"+to;else if(b.key==="component:"+to)b.key="component:"+from;}}}
function moveCanvas(from,to){if(from<0||to<0||from===to||to>=canvasState.length)return;rememberCanvas();const [entry]=canvasState.splice(from,1);canvasState.splice(to,0,entry);queuePreview();}
function canvasKeys(){const labels=new Map();for(const s of sectionOrder.filter(s=>enabledSections.has(s)))labels.set("section:"+s,"Section: "+s);projectComponents.forEach((b,i)=>labels.set("component:"+i,"Component: "+b.title));if(projectEffect)labels.set("effect","Motion: "+projectEffect.effect);for(const o of el("project-fragments").selectedOptions)labels.set("fragment:"+o.value,"Imported: "+o.textContent);if(projectMedia)labels.set("media","Media: "+projectMedia.title);if(siteMotion)labels.set("canvas-motion","Canvas: "+siteMotion.title);return labels;}
function syncCanvas(render=true){const labels=canvasKeys();if(canvasState.length!==labels.size||canvasState.some(b=>!labels.has(b.key)))clearCanvasHistory();canvasState=canvasState.filter(b=>labels.has(b.key));for(const key of labels.keys())if(!canvasState.some(b=>b.key===key))canvasState.push({key,span:"full"});let grouped=false,subgrouped=false,outer=null,inner=null;for(const b of canvasState){if(b.group==="continue"&&!grouped)b.group="start";if(b.group!=="continue"){subgrouped=false;inner=null;outer=b.group==="start"?b:null;}grouped=["start","continue"].includes(b.group);if(b.group!=="start")delete b.group_span;if(!grouped){delete b.subgroup;delete b.subgroup_span;}else{if(b.subgroup==="continue"&&!subgrouped)b.subgroup="start";if(b.subgroup!=="continue")inner=b.subgroup==="start"?b:null;subgrouped=["start","continue"].includes(b.subgroup);if(b.subgroup!=="start")delete b.subgroup_span;}if(b.key==="section:request"){if(outer)delete outer.group_span;if(inner)delete inner.subgroup_span;}}if(render)renderCanvas(labels);return labels;}
function canvasBrief(){syncCanvas(false);return el("canvas-enabled").checked?structuredClone(canvasState):null;}
function applyCanvas(plan){clearCanvasHistory();el("canvas-enabled").checked=Array.isArray(plan);canvasState=Array.isArray(plan)?structuredClone(plan):[];syncCanvas();}
function renderCanvas(labels){const list=el("canvas-list"),opened=new Set(Array.from(list.querySelectorAll("li[data-key]")).filter(li=>li.querySelector("details")?.open).map(li=>li.dataset.key)),active=list.contains(document.activeElement)?document.activeElement.getAttribute("aria-label"):null;list.hidden=!el("canvas-enabled").checked;el("canvas-tools").hidden=list.hidden;list.replaceChildren();if(list.hidden)return;canvasState.forEach((b,i)=>{const li=document.createElement("li");li.dataset.key=b.key;li.draggable=true;li.append(document.createTextNode(labels.get(b.key)+" "));const label=document.createElement("label"),select=document.createElement("select");label.append(document.createTextNode("Width: "),select);select.setAttribute("aria-label","Width for "+labels.get(b.key));select.replaceChildren(...["full","half","third","quarter"].map(s=>new Option(s,s)));select.value=b.span;select.disabled=b.key==="section:request";select.addEventListener("change",()=>{rememberCanvas();b.span=select.value;queuePreview();});li.append(label);const settings=document.createElement("details");settings.open=opened.has(b.key);const summary=document.createElement("summary");summary.textContent="Responsive and style properties";settings.append(summary);for(const [key,options] of Object.entries({tablet:["auto","full","half","third","quarter"],mobile:["auto","full","half"],padding:["none","small","medium","large"],align:["start","center","end"],surface:["plain","panel"],group:["none","start","continue"],group_span:["full","half","third","quarter"],subgroup:["none","start","continue"],subgroup_span:["full","half","third","quarter"]})){const lab=document.createElement("label"),sel=document.createElement("select");lab.append(document.createTextNode(key+" "),sel);sel.setAttribute("aria-label",key+" for "+labels.get(b.key));sel.replaceChildren(...options.map(v=>new Option(v,v)));sel.value=b[key]||options[0];sel.disabled=(b.key==="section:request"&&["tablet","mobile","group_span","subgroup_span"].includes(key))||(key==="group_span"&&b.group!=="start")||(key==="subgroup"&&!["start","continue"].includes(b.group))||(key==="subgroup_span"&&b.subgroup!=="start");sel.addEventListener("change",()=>{rememberCanvas();b[key]=sel.value;queuePreview();});settings.append(lab);}li.append(settings);for(const delta of [-1,1]){const button=document.createElement("button");button.type="button";button.textContent=delta===-1?"Move up":"Move down";button.setAttribute("aria-label","Layout "+button.textContent+" "+labels.get(b.key));button.disabled=i+delta<0||i+delta>=canvasState.length;button.addEventListener("click",()=>moveCanvas(i,i+delta));li.append(button);}li.addEventListener("dragstart",e=>e.dataTransfer.setData("text/plain",b.key));li.addEventListener("dragover",e=>e.preventDefault());li.addEventListener("drop",e=>{e.preventDefault();const from=canvasState.findIndex(x=>x.key===e.dataTransfer.getData("text/plain"));moveCanvas(from,i);});list.append(li);});el("canvas-undo").disabled=!canvasUndo.length;el("canvas-redo").disabled=!canvasRedo.length;renderCanvasBoard(labels);if(active)Array.from(list.querySelectorAll("[aria-label]")).find(e=>e.getAttribute("aria-label")===active&&!e.disabled)?.focus({preventScroll:true});}
el("canvas-enabled").addEventListener("change",()=>syncCanvas());

let analyzedPlan=null;
bind("intelligence-brief",async data=>{analyzedPlan=await api("/intelligence/plan",{text:data.text});el("intelligence-result").textContent=JSON.stringify(analyzedPlan,null,2);el("apply-plan").disabled=!analyzedPlan.blueprint;message(analyzedPlan.blueprint?"Plan ready for review":"Choose an explicit industry in the brief");});
el("intelligence-brief").addEventListener("input",()=>{analyzedPlan=null;el("apply-plan").disabled=true;el("intelligence-result").textContent="";});
el("apply-plan").addEventListener("click",()=>{if(!analyzedPlan?.blueprint)return;const plan=analyzedPlan,form=el("generator"),b=plan.blueprint;for(const [key,value] of Object.entries(plan.fields)){const field=form.elements.namedItem(key);if(field&&!field.value.trim()&&(Array.isArray(value)?value.length:value))field.value=Array.isArray(value)?value.join("\n"):value;}form.elements.namedItem("industry").value=b.industry;form.elements.namedItem("accent").value=b.accent;form.elements.namedItem("layout").value=b.layout;applyDesign(plan.design);setSections(b);setFragments({fragment_ids:b.components.map(c=>c.id)});queuePreview();message("Reviewed plan applied; existing nonempty business text preserved");});
el("logout").addEventListener("click",()=>{analyzedPlan=null;el("intelligence-brief").reset();el("intelligence-result").textContent="";el("apply-plan").disabled=true;});

el("pipfile-read").addEventListener("click",async()=>{try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);data.kind="pipfile";el("inventory-results").textContent=JSON.stringify(await api("/inventory/lockfile",data),null,2);}catch(err){message(err.message);}});

let siteMotion=null;
const siteModes=["exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion"];
el("site-motion-mode").replaceChildren(...siteModes.map(x=>new Option(x,x)));
function applySiteMotion(config){siteMotion=config||null;const f=el("site-motion");f.reset();if(config){for(const key of ["title","mode","intensity","progress","duration"])f.elements.namedItem(key).value=config[key];for(const option of el("site-motion-assets").options)option.selected=config.asset_ids.includes(Number(option.value));}el("site-motion-status").textContent=config?"Project Canvas effect: "+config.mode:"No Canvas effect selected.";}
bind("site-motion",async data=>{const ids=Array.from(el("site-motion-assets").selectedOptions,o=>Number(o.value));if(!ids.length||ids.length>4||(["before-after-hero","3d-parallax"].includes(data.mode)&&ids.length<2))throw Error("Choose 1–4 images; comparison and parallax require two");applySiteMotion({title:data.title,mode:data.mode,asset_ids:ids,intensity:Number(data.intensity),progress:Number(data.progress),duration:Number(data.duration)});queuePreview();message("Canvas effect applied");});
el("site-motion-remove").addEventListener("click",()=>{applySiteMotion(null);queuePreview();});
el("logout").addEventListener("click",()=>el("site-motion-assets").replaceChildren());

el("framework-export").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const target=el("framework-target").value,result=await api("/framework/export",{target,brief:brief()});const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:"application/zip"}));const a=document.createElement("a");a.href=url;a.download="forge-"+target+"-project.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);message("Framework source exported; install/build separately if desired");}catch(err){message(err.message);}});

function applyCommerce(value){el("commerce-config").value=value?JSON.stringify(value,null,2):"";}

let starterRows=[],auditRows=[];
async function loadStarters(){starterRows=await api("/starters");el("starter-pack").replaceChildren(...starterRows.map(row=>new Option(row.name,row.id)));describeStarter();}
function describeStarter(){const row=starterRows.find(r=>r.id===el("starter-pack").value);el("starter-description").textContent=row?row.required_business_information.join(" · ")+" | Suggested components: "+row.suggested_components.map(c=>c.name).join(", "):"";}
el("starter-pack").addEventListener("change",describeStarter);
el("apply-starter").addEventListener("click",()=>{const row=starterRows.find(r=>r.id===el("starter-pack").value);if(!row)return;const f=el("generator");f.elements.namedItem("industry").value=row.industry;f.elements.namedItem("layout").value=row.layout;f.elements.namedItem("accent").value=row.accent;applyDesign(row.design);setSections(row);queuePreview();message("Starter applied; review existing business configuration");});
async function loadAuditCatalog(){auditRows=await api("/audit-catalog");renderAuditCatalog();}
function renderAuditCatalog(){const q=el("audit-search").value.toLowerCase(),list=el("audit-results");list.replaceChildren();for(const row of auditRows.filter(r=>[r.title,r.category,r.path,r.decision].join(" ").toLowerCase().includes(q))){const li=document.createElement("li"),h=document.createElement("strong"),p=document.createElement("p"),a=document.createElement("a");h.textContent=row.title+" · "+row.decision;p.textContent=row.review+" | "+row.license+" | "+row.sha.slice(0,8);a.textContent="Pinned source";a.href=row.source_url;a.target="_blank";a.rel="noopener noreferrer";li.append(h,p,a);if(row.decision==="candidate"&&!el("admin").hidden){const button=document.createElement("button");button.type="button";button.textContent="Register candidate";button.addEventListener("click",async()=>{try{const result=await api("/audit-catalog/register",{id:row.id});await search();message("Candidate #"+result.resource_id+" registered; "+result.status);}catch(err){message(err.message);}});li.append(button);}list.append(li);}}
el("audit-search").addEventListener("input",renderAuditCatalog);
el("logout").addEventListener("click",()=>{starterRows=[];auditRows=[];el("starter-pack").replaceChildren();el("starter-description").textContent="";el("audit-results").replaceChildren();el("audit-search").value="";});

function renderCanvasBoard(labels){const board=el("canvas-board"),viewport=el("canvas-breakpoint").value,spans={full:12,half:6,third:4,quarter:3};board.replaceChildren();let group=null,subgroup=null;const groupWidth=span=>viewport==="mobile"?12:viewport==="tablet"&&["third","quarter"].includes(span)?6:spans[span||"full"];canvasState.forEach((b,i)=>{if(b.group!=="continue")subgroup=null;if(b.group==="start"){group=document.createElement("div");group.className="canvas-map-group";group.setAttribute("role","group");group.setAttribute("aria-label","Nested layout group");group.style.gridColumn="span "+groupWidth(b.group_span);board.append(group);}else if(b.group!=="continue")group=null;if(b.subgroup==="start"&&group){subgroup=document.createElement("div");subgroup.className="canvas-map-group";subgroup.setAttribute("role","group");subgroup.setAttribute("aria-label","Inner layout group");subgroup.style.gridColumn="span "+groupWidth(b.subgroup_span);group.append(subgroup);}else if(b.subgroup!=="continue")subgroup=null;const effective=viewport==="mobile"?(b.mobile&&b.mobile!=="auto"?b.mobile:"full"):viewport==="tablet"?(b.tablet&&b.tablet!=="auto"?b.tablet:["third","quarter"].includes(b.span)?"half":b.span):b.span;const card=document.createElement("button");card.type="button";card.className="canvas-map-card";card.style.gridColumn="span "+spans[effective];card.textContent=labels.get(b.key)+" · "+effective;card.draggable=true;card.addEventListener("click",()=>{const item=Array.from(el("canvas-list").children).find(li=>li.dataset.key===b.key);if(item){item.querySelector("details").open=true;item.querySelector("select:not(:disabled)")?.focus();item.scrollIntoView({block:"nearest"});}});card.addEventListener("dragstart",e=>e.dataTransfer.setData("text/plain",b.key));card.addEventListener("dragover",e=>e.preventDefault());card.addEventListener("drop",e=>{e.preventDefault();moveCanvas(canvasState.findIndex(x=>x.key===e.dataTransfer.getData("text/plain")),i);});(subgroup||group||board).append(card);});}
el("canvas-breakpoint").addEventListener("change",()=>renderCanvasBoard(canvasKeys()));
el("canvas-undo").addEventListener("click",()=>{if(!canvasUndo.length)return;canvasRedo.push(structuredClone(canvasState));canvasState=canvasUndo.pop();queuePreview();});
el("canvas-redo").addEventListener("click",()=>{if(!canvasRedo.length)return;canvasUndo.push(structuredClone(canvasState));canvasState=canvasRedo.pop();queuePreview();});

el("duplicate-project").addEventListener("click",async()=>{try{if(!currentProject)return;const name=el("copy-project-name").value.trim();if(!name)throw Error("Enter a copy name");currentProject=await api("/projects/duplicate",{project_id:currentProject.id,revision:currentProject.revision,name});await loadProjects();el("saved-projects").dispatchEvent(new Event("change"));el("copy-project-name").value="";message("Saved project duplicated");}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{el("copy-project-name").value="";el("duplicate-project").disabled=true;});

el("blank-sections").addEventListener("click",()=>{setSections({sections:[]});queuePreview();message("Default sections removed from draft");});
el("restore-default-sections").addEventListener("click",()=>{setSections({sections:defaultSections});queuePreview();message("Default sections restored");});
let sourceGeneration=0;
function clearSource(){sourceGeneration++;el("source-content").textContent="";el("source-file").replaceChildren();el("source-read").disabled=true;}
el("source-refresh").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;clearSource();const generation=sourceGeneration,rows=await api("/source/list",brief());if(!token||generation!==sourceGeneration)return;el("source-file").replaceChildren(...rows.map(r=>new Option(r.path+" ("+r.bytes+" bytes)",r.path)));el("source-read").disabled=!rows.length;if(rows.some(r=>r.path==="index.html"))el("source-file").value="index.html";message("Generated files listed");}catch(err){message(err.message);}});
el("source-read").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const generation=++sourceGeneration,result=await api("/source/read",{brief:brief(),path:el("source-file").value});if(!token||generation!==sourceGeneration)return;el("source-content").textContent=result.content;message("Generated source inspected");}catch(err){message(err.message);}});
el("source-file").addEventListener("change",()=>{sourceGeneration++;el("source-content").textContent="";});
el("saved-projects").addEventListener("change",clearSource);
el("logout").addEventListener("click",clearSource);
