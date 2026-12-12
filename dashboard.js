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
bind("login",async data=>{token=(await api("/login",data)).token;el("login").reset();const who=await api("/identity");el("identity").textContent=who.username+" · "+who.role;el("signin").hidden=true;el("workspace").hidden=false;el("admin").hidden=who.role!=="admin";el("admin-nav").hidden=who.role!=="admin";await search();await loadCollections();await loadTemplates();await loadProjects();await loadUpstream();await loadDesigns();await loadProfiles();await loadMotion();await loadComponents();await loadComponentPresets();await loadSectionPresets();await loadStylePresets();await loadMedia();await loadStarters();await loadAuditCatalog();await refreshScenarioSuites();await refreshApplicationPresets();await refreshBusinessPresets();syncCanvas();});
async function refreshAccountSessions(){
 const session=token,result=await api("/account/sessions");
 if(session&&session===token)el("account-session-status").textContent=result.active_sessions+" active local session(s).";
}
el("account-session-refresh").addEventListener("click",()=>refreshAccountSessions().catch(err=>message(err.message)));
el("account-revoke-others").addEventListener("click",async()=>{
 const session=token;
 try{await api("/account/revoke-others",{});if(session===token)await refreshAccountSessions();}catch(err){message(err.message);}
});
bind("account-password",async data=>{
 if(data.confirm!=="yes")throw Error("Confirm password change");
 const session=token;
 try{
  await api("/account/password",{current_password:data.current_password,new_password:data.new_password});
  if(session===token){el("account-password").reset();el("logout").click();}
 }finally{el("account-password").reset();}
});
el("logout").addEventListener("click",()=>{el("account-password").reset();el("account-session-status").textContent="";});
bind("search",data=>search(data.q));
bind("register",async data=>{await api("/resources",data);el("register").reset();await search();});
el("logout").addEventListener("click",async()=>{try{await api("/logout",{});}catch(err){message(err.message);}finally{token="";el("upstream-frame").srcdoc="";el("upstream-list").replaceChildren();el("resource-frame").srcdoc="";currentProject=null;savedProjects=[];el("saved-projects").replaceChildren(new Option("New project",""));el("generator").reset();el("collection-list").replaceChildren();el("preview").srcdoc="";el("rows").replaceChildren();el("identity").textContent="";el("workspace").hidden=true;el("signin").hidden=false;}});

bind("review",async data=>{data.resource_id=Number(data.resource_id);data.approve=data.approve==="true";await api("/review",data);el("review").reset();await search();await loadUpstream();el("upstream-frame").srcdoc="";previewGeneration++;el("preview").srcdoc="";});

function brief(){const data=Object.fromEntries(new FormData(el("generator")));data.items=data.items.split("\n").map(s=>s.trim()).filter(Boolean);data.fragment_ids=Array.from(el("project-fragments").selectedOptions,o=>Number(o.value));data.design=designBrief();data.content=contentBrief();data.effect=projectEffect;data.component_blocks=projectComponents;data.business_settings=businessBrief();data.commerce=el("commerce-config").value.trim()?JSON.parse(el("commerce-config").value):null;data.application=applicationBrief();data.pages=projectPages;data.media=projectMedia;data.canvas_motion=siteMotion;data.sections=sectionOrder.filter(s=>enabledSections.has(s));data.canvas=canvasBrief();return data;}
bind("generator",async()=>{await renderProjectPreview();message("Preview generated");});
el("export").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const result=await api("/generate",brief());const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:"application/zip"}));const a=document.createElement("a");a.href=url;a.download="forge-project.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);message("Export generated");}catch(err){message(err.message);}});

bind("discover",async data=>{const result=await api("/discover",data);await search();message(result.new_version?"New version quarantined":"Version already registered");});
async function loadCollections(){const rows=await api("/collections");el("collection-list").replaceChildren();for(const row of rows){const li=document.createElement("li");li.textContent=row.collection+" · "+row.id+" · "+row.name+" · "+row.sha;el("collection-list").append(li);}}
bind("collection",async data=>{data.resource_id=Number(data.resource_id);await api("/collections/add",data);await loadCollections();});
el("remove-collection").addEventListener("click",async()=>{try{if(!el("collection").reportValidity())return;const data=Object.fromEntries(new FormData(el("collection")));data.resource_id=Number(data.resource_id);await api("/collections/remove",data);await loadCollections();}catch(err){message(err.message);}});

let currentProject=null;
let savedProjects=[];
async function loadProjects(){savedProjects=await api("/projects");const select=el("saved-projects");select.replaceChildren(new Option("New project",""));for(const p of savedProjects)select.add(new Option(p.brief.name,String(p.id)));select.value=currentProject?String(currentProject.id):"";el("duplicate-project").disabled=!currentProject;await loadHistory();await loadArchivedProjects();}
el("saved-projects").addEventListener("change",async()=>{currentProject=savedProjects.find(p=>String(p.id)===el("saved-projects").value)||null;el("generator").reset();resetLibrarySearch("template","grid");el("preview").srcdoc="";if(currentProject){for(const [k,v] of Object.entries(currentProject.brief)){const field=el("generator").elements.namedItem(k);if(field)field.value=Array.isArray(v)?v.join("\n"):v;}}try{await loadHistory();}catch(err){message(err.message);}});
el("save-project").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const data={brief:brief()};if(currentProject){data.project_id=currentProject.id;data.revision=currentProject.revision;}currentProject=await api("/projects/save",data);await loadProjects();message("Project saved");}catch(err){message(err.message);}});

let historyEpoch=0,historyOffset=0;
function clearRevisionComparison(){el("revision-comparison").textContent="";el("application-suite-history-result").textContent="";}
function clearHistory(){historyEpoch++;historyOffset=0;const select=el("revision-history");select.replaceChildren();select.disabled=true;for(const id of ["restore-revision","compare-revision","history-newer","history-older"])el(id).disabled=true;el("history-status").textContent="";clearRevisionComparison();}
async function loadHistory(offset=0){
 clearHistory();const epoch=historyEpoch,session=token,project=currentProject;
 el("duplicate-project").disabled=!project;el("archive-project").disabled=!project;
 if(!project)return;
 const result=await api("/projects/history/page",{project_id:project.id,limit:50,offset});
 if(epoch!==historyEpoch||session!==token||currentProject!==project)return;
 historyOffset=offset;const select=el("revision-history");
 for(const row of result.rows)select.add(new Option("Revision "+row.revision+" · "+row.name,String(row.revision)));
 select.disabled=!result.rows.length;el("restore-revision").disabled=!result.rows.length;el("compare-revision").disabled=!result.rows.length;
 el("history-newer").disabled=offset===0;el("history-older").disabled=offset+50>=result.total;
 el("history-status").textContent=result.total+" saved revisions; showing "+(result.rows.length?offset+1:0)+"–"+(offset+result.rows.length)+".";
}
for(const [id,delta] of [["history-newer",-50],["history-older",50]])el(id).addEventListener("click",()=>loadHistory(Math.max(0,historyOffset+delta)).catch(err=>message(err.message)));
el("revision-history").addEventListener("change",clearRevisionComparison);
el("compare-revision").addEventListener("click",async()=>{
 const session=token,project=currentProject,epoch=historyEpoch,selected=Number(el("revision-history").value);
 if(!project||!selected)return;
 clearRevisionComparison();
 try{
  const result=await api("/projects/history/compare",{project_id:project.id,from_revision:selected,to_revision:project.revision});
  if(session!==token||project!==currentProject||epoch!==historyEpoch||selected!==Number(el("revision-history").value))return;
  el("revision-comparison").textContent="Revision "+result.from_revision+" → "+result.to_revision+" (saved snapshots only)\n"+(result.changes.length?result.changes.map(row=>row.field+": "+row.change).join("\n"):"No changed top-level fields.");
 }catch(err){if(session===token&&project===currentProject&&epoch===historyEpoch)message(err.message);}
});
el("restore-revision").addEventListener("click",async()=>{
 try{
 if(!currentProject)return;
 currentProject=await api("/projects/restore",{project_id:currentProject.id,revision:currentProject.revision,target_revision:Number(el("revision-history").value)});
 await loadProjects();
 const saved=savedProjects.find(p=>p.id===currentProject.id);
 resetLibrarySearch("template");
 for(const [k,v] of Object.entries(saved.brief)){const field=el("generator").elements.namedItem(k);if(field)field.value=Array.isArray(v)?v.join("\n"):v;}
 setSections(saved.brief);setFragments(saved.brief);applyDesign(saved.brief.design);applyContent(saved.brief.content);applyEffect(saved.brief.effect);applyComponents(saved.brief.component_blocks);applyBusiness(saved.brief.business_settings);applyCommerce(saved.brief.commerce);applyApplication(saved.brief.application);applyPages(saved.brief.pages);applyMedia(saved.brief.media);applySiteMotion(saved.brief.canvas_motion);applyCanvas(saved.brief.canvas);el("preview").srcdoc="";message("Revision restored");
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
el("saved-projects").addEventListener("change",()=>{setSections(currentProject?.brief);setFragments(currentProject?.brief);applyDesign(currentProject?.brief?.design);applyContent(currentProject?.brief?.content);applyEffect(currentProject?.brief?.effect);applyComponents(currentProject?.brief?.component_blocks);applyBusiness(currentProject?.brief?.business_settings);applyCommerce(currentProject?.brief?.commerce);applyApplication(currentProject?.brief?.application);applyPages(currentProject?.brief?.pages);applyMedia(currentProject?.brief?.media);applySiteMotion(currentProject?.brief?.canvas_motion);applyCanvas(currentProject?.brief?.canvas);});
el("logout").addEventListener("click",()=>{setSections(null);setFragments(null);applyDesign(null);applyContent(null);applyEffect(null);applyComponents(null);applyBusiness(null);applyCommerce(null);applyApplication(null);applyPages(null);applyMedia(null);applySiteMotion(null);applyCanvas(null);clearHistory();});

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
 resetLibrarySearch("template");el("generator").elements.namedItem("layout").value=result.layout;
 setFragments({fragment_ids:result.components.map(c=>c.id)});syncCanvas();
 el("blueprint-reason").textContent=result.catalog_label+" · "+result.information_label+" · "+result.components.length+" compatible approved fragments. Suggested original blocks: "+result.first_party_components.map(c=>c.name).join(", ")+". Required information: "+result.required_business_information.join("; ")+". "+result.method;
 }catch(err){message(err.message);}
});

async function loadJobs(){el("job-results").textContent=JSON.stringify(await api("/jobs"),null,2);}
bind("job-create",async data=>{await api("/jobs/create",{resource_ids:data.ids.split(",").map(s=>Number(s.trim()))});await loadJobs();});
bind("job-step",async data=>{await api("/jobs/step",{job_id:Number(data.job_id)});await loadJobs();await search();});
el("job-cancel").addEventListener("click",async()=>{try{await api("/jobs/cancel",{job_id:Number(el("job-step").elements.namedItem("job_id").value)});await loadJobs();}catch(err){message(err.message);}});
el("job-refresh").addEventListener("click",async()=>{try{await loadJobs();}catch(err){message(err.message);}});
bind("inventory",async data=>{data.resource_id=Number(data.resource_id);el("inventory-results").textContent=JSON.stringify(await api("/inventory/scan",data),null,2);});
el("logout").addEventListener("click",()=>{el("job-results").textContent="";el("inventory-results").textContent="";});

const designDefaults={palette:"paper",line_height:"standard",heading_font:"inherit",font:"system",density:"balanced",radius:"square",motion:"none",body_size:"standard",heading_size:"standard",content_width:"standard"};
let presets=[];
function designBrief(){return Object.fromEntries(Object.keys(designDefaults).map(k=>[k,el("design-"+k).value]));}
function applyDesign(design){for(const [k,v] of Object.entries({...designDefaults,...design}))el("design-"+k).value=v;invalidateSectionTheme();}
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

let businessProfiles=[];
async function loadProfiles(){const rows=await api("/profiles");businessProfiles=rows;const select=el("generator").elements.namedItem("industry"), prior=select.value;select.replaceChildren(...rows.map(p=>new Option(p.label,p.id)));select.value=prior||"restaurant";syncBusinessObservation();}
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
const libraryRows={template:[],component:[]};
function libraryControls(kind){
    return {select:kind==="template"?el("generator").elements.namedItem("layout"):el(kind==="page-component"?"page-component-type":"component-type"),search:el(kind+"-search"),status:el(kind+"-search-status"),rows:libraryRows[kind==="template"?"template":"component"]};
}
function filterLibrary(kind,preferred){
    const {select,search,status,rows}=libraryControls(kind),prior=preferred||select.value;
    const words=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches=rows.filter(row=>words.every(w=>(row.name+" "+row.description+" "+row.id+" "+(row.pattern||"")).toLowerCase().includes(w)));
    const current=rows.find(row=>row.id===prior);
    const retained=current&&!matches.includes(current);
    const visible=retained?[current,...matches]:matches;
    select.replaceChildren(...visible.map(row=>new Option(row.name,row.id)));
    if(current)select.value=current.id;
    status.textContent=matches.length+" matching "+(kind==="template"?"layouts":"components")+(retained?"; current selection retained":"");
}
function resetLibrarySearch(kind,preferred){libraryControls(kind).search.value="";filterLibrary(kind,preferred);}
async function loadTemplates(){const session=token,rows=await api("/templates");if(!token||session!==token)return;libraryRows.template=rows;resetLibrarySearch("template","grid");}
async function loadComponents(){const session=token,rows=await api("/components");if(!token||session!==token)return;libraryRows.component=rows;resetLibrarySearch("component");resetLibrarySearch("page-component");}
for(const kind of ["template","component","page-component"])el(kind+"-search").addEventListener("input",()=>filterLibrary(kind));
el("logout").addEventListener("click",()=>{libraryRows.template=[];libraryRows.component=[];for(const kind of ["template","component","page-component"])resetLibrarySearch(kind);});
function componentBrief(){const data=Object.fromEntries(new FormData(el("component-editor")));return {component:data.component,title:data.title,rows:data.rows.split("\n").filter(s=>s.trim()).map(line=>{const i=line.indexOf("|");return {label:i<0?line:line.slice(0,i).trim(),value:i<0?"":line.slice(i+1).trim()};})};}
bind("component-editor",async()=>{el("component-frame").srcdoc=(await api("/components/preview",componentBrief())).html;});
el("component-add").addEventListener("click",async()=>{
 const button=el("component-add");if(button.disabled)return;button.disabled=true;
 const session=token,blocks=projectComponents,index=componentEditIndex,original=blocks[index],count=blocks.length,config=componentBrief();
 try{
  if(index<0&&count>=maxAuthoredComponents)throw Error("Maximum twelve components");
  const result=await api("/components/preview",config);
  if(!token||session!==token||blocks!==projectComponents||index!==componentEditIndex||blocks.length!==count||blocks[index]!==original||JSON.stringify(componentBrief())!==JSON.stringify(config))return;
  rememberCanvas();if(index>=0)blocks[index]=result.config;else blocks.push(result.config);
  componentEditIndex=-1;renderProjectComponents();queuePreview();message("Project component saved");
 }catch(err){if(session===token)message(err.message);}finally{button.disabled=false;}
});
// Only normalized, authored component content enters the session clipboard.
let componentClipboard=null;
function componentClipboardControls(){
 for(const scope of ["home","page"]){
  const size=(scope==="home"?projectComponents:pageVisualBlocks).length;
  el(scope+"-component-clipboard-status").textContent=componentClipboard?"Copied component: "+componentClipboard.title:"No component copied.";
  el(scope+"-component-paste").disabled=!componentClipboard||size>=maxAuthoredComponents;
  el(scope+"-component-clipboard-clear").disabled=!componentClipboard;
  el("component-preset-insert-"+scope).disabled=!el("component-presets").value||size>=maxAuthoredComponents;
 }
 refreshSectionSelection();
}
const maxAuthoredComponents=12;
function appendComponentCopy(scope,source,sourceIndex=null){
 const page=scope==="page",blocks=page?pageVisualBlocks:projectComponents,plan=page?pageVisualLayout:canvasState;
 if(!source||blocks.length>=maxAuthoredComponents){message("Maximum twelve components");return;}
 const copy=structuredClone(source),key="component:"+blocks.length;
 // Duplicate into the original sibling list; paste without geometry at the root.
 const tree=layoutTree(plan);
 function insert(nodes){
  const i=nodes.findIndex(n=>n.block?.key==="component:"+sourceIndex);
  if(i>=0){nodes.splice(i+1,0,{block:{...nodes[i].block,key}});return true;}
  return nodes.some(n=>n.children&&insert(n.children));
 }
 if(sourceIndex===null||!insert(tree))tree.push({block:{key,span:"full"}});
 (page?pageVisualSnapshot:rememberCanvas)();blocks.push(copy);
 if(page){pageVisualEpoch++;pageVisualLayout=flattenLayoutTree(tree);clearPageComponent();refreshPageVisual();}
 else{canvasState=flattenLayoutTree(tree);componentEditIndex=-1;renderProjectComponents();queuePreview();}
 message(sourceIndex===null?"Component pasted into draft":"Component duplicated in draft");
}
function componentCopyButtons(scope,block,index,count,li){
 for(const [action,label] of [["copy","Copy"],["duplicate","Duplicate"]]){
  const button=document.createElement("button");button.type="button";button.textContent=label;button.setAttribute("aria-label",label+" "+(scope==="page"?"page ":"")+"component "+(index+1));
  button.disabled=action==="duplicate"&&count>=maxAuthoredComponents;
  button.addEventListener("click",()=>{
   if(action==="copy"){componentClipboard=structuredClone(block);componentClipboardControls();message("Component copied");}
   else appendComponentCopy(scope,block,index);
  });
  li.append(button);
 }
}
for(const scope of ["home","page"]){
 el(scope+"-component-paste").addEventListener("click",()=>{if(componentClipboard)appendComponentCopy(scope,componentClipboard);});
 el(scope+"-component-clipboard-clear").addEventListener("click",()=>{componentClipboard=null;componentClipboardControls();});
}
el("logout").addEventListener("click",()=>{componentClipboard=null;componentClipboardControls();});
function renderProjectComponents(){const list=el("project-components");list.replaceChildren();projectComponents.forEach((block,i)=>{const li=document.createElement("li");li.append(document.createTextNode(block.title+" ("+block.component+") "));for(const action of ["Edit","Move up","Move down","Remove"]){const button=document.createElement("button");button.type="button";button.textContent=action;button.setAttribute("aria-label",action+" component "+(i+1));button.disabled=(action==="Move up"&&i===0)||(action==="Move down"&&i===projectComponents.length-1);button.addEventListener("click",()=>{if(action==="Edit"){resetLibrarySearch("component",block.component);componentEditIndex=i;const form=el("component-editor");form.elements.namedItem("component").value=block.component;form.elements.namedItem("title").value=block.title;form.elements.namedItem("rows").value=block.rows.map(r=>r.label+" | "+r.value).join("\n");form.scrollIntoView({block:"center"});return;}rememberCanvas();componentEditIndex=-1;inspectorSelection.home=null;if(action==="Remove"){remapComponentLayout(i,null);projectComponents.splice(i,1);}else{const target=i+(action==="Move up"?-1:1);remapComponentLayout(i,target);[projectComponents[i],projectComponents[target]]=[projectComponents[target],projectComponents[i]];}renderProjectComponents();queuePreview();});li.append(button);}componentCopyButtons("home",block,i,projectComponents.length,li);list.append(li);});componentClipboardControls();}
function applyComponents(blocks){inspectorSelection.home=null;projectComponents=Array.isArray(blocks)?structuredClone(blocks):[];componentEditIndex=-1;renderProjectComponents();}
async function renderProjectPreview(){const generation=++previewGeneration,session=token;const result=await api("/preview",{...brief(),preview_page:el("preview-page").value});if(generation===previewGeneration&&session===token&&token)el("preview").srcdoc=result.html;}
function queuePreview(){previewGeneration++;syncCanvas();clearTimeout(previewTimer);if(!el("live-preview").checked||!token)return;previewTimer=setTimeout(()=>{if(el("generator").checkValidity())renderProjectPreview().catch(err=>message(err.message));},350);}
el("generator").addEventListener("input",queuePreview);
el("generator").addEventListener("change",queuePreview);
el("live-preview").addEventListener("change",queuePreview);
function setPreviewViewport(value){if(!["390","768","1280","full"].includes(value))return;el("preview").style.width=value==="full"?"100%":value+"px";el("preview").style.maxWidth="none";el("preview-scroll").scrollLeft=0;for(const b of document.querySelectorAll("[data-viewport]"))b.setAttribute("aria-pressed",String(b.dataset.viewport===value));el("preview-size-note").textContent=value==="full"?"Full available width.":"Fixed "+value+" CSS pixel viewport. Scroll horizontally to inspect the full preview.";}for(const button of document.querySelectorAll("[data-viewport]"))button.addEventListener("click",()=>setPreviewViewport(button.dataset.viewport));setPreviewViewport("full");
el("logout").addEventListener("click",()=>{previewGeneration++;clearTimeout(previewTimer);setPreviewViewport("full");el("live-preview").checked=false;el("component-editor").reset();el("component-frame").srcdoc="";});

async function vulnerabilityAction(path){try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);el("vulnerability-results").textContent=JSON.stringify(await api(path,data),null,2);}catch(err){message(err.message);}}
el("vulnerability-scan").addEventListener("click",()=>vulnerabilityAction("/vulnerabilities/scan"));
el("vulnerability-read").addEventListener("click",()=>vulnerabilityAction("/vulnerabilities/get"));
el("logout").addEventListener("click",()=>{el("vulnerability-results").textContent="";});

function businessBrief(){const capacity=el("slot-capacity").value;const stock={};for(const line of el("stock-config").value.split("\n").filter(s=>s.trim())){const i=line.lastIndexOf("|");if(i<0||!line.slice(i+1).trim())throw Error("Stock rows require item | quantity");const key=line.slice(0,i).trim();if(Object.hasOwn(stock,key))throw Error("Duplicate stock item");Object.defineProperty(stock,key,{value:Number(line.slice(i+1).trim()),enumerable:true});}const minutes=el("slot-minutes").value;const durations=Object.create(null);for(const line of el("service-minutes").value.split("\n").filter(s=>s.trim())){const i=line.lastIndexOf("|");if(i<0||!line.slice(i+1).trim())throw Error("Duration rows require item | minutes");const key=line.slice(0,i).trim();if(Object.hasOwn(durations,key))throw Error("Duplicate duration item");durations[key]=Number(line.slice(i+1).trim());}const providers=Object.create(null);for(const line of el("providers-config").value.split("\n").filter(s=>s.trim())){const parts=line.split("|").map(s=>s.trim());if(parts.length<3||parts.some(s=>!s)||Object.hasOwn(providers,parts[0]))throw Error("Provider rows require provider | capacity | services");providers[parts[0]]={capacity:Number(parts[1]),services:parts.slice(2)};}return {slot_capacity:capacity===""?null:Number(capacity),stock,slot_minutes:minutes===""?null:Number(minutes),service_minutes:durations,providers,hours:el("hours-config").value.trim()?JSON.parse(el("hours-config").value):null};}
function applyBusiness(settings,fromPreset=false){if(!fromPreset){loadedBusinessPreset=null;businessPresetUndo=null;businessPresetEpoch++;el("business-preset-name").value="";businessPresetControls();}el("hours-config").value=settings?.hours?JSON.stringify(settings.hours,null,2):"";el("slot-capacity").value=settings?.slot_capacity??"";el("providers-config").value=Object.entries(settings?.providers||{}).map(([k,v])=>[k,v.capacity,...v.services].join(" | ")).join("\n");el("slot-minutes").value=settings?.slot_minutes??"";el("service-minutes").value=Object.entries(settings?.service_minutes||{}).map(([k,v])=>k+" | "+v).join("\n");el("stock-config").value=Object.entries(settings?.stock||{}).map(([k,v])=>k+" | "+v).join("\n");}

el("seed-references").addEventListener("click",async()=>{try{const rows=await api("/seed/references",{});await search();message(rows.length+" curated references registered or already present; approvals unchanged");}catch(err){message(err.message);}});

function motionControls(){const row=motionCatalog.find(r=>r.id===el("motion-effect").value);const field=el("motion-playground").elements.namedItem("intensity");field.disabled=row?.intensity_adjustable===false;el("motion-description").textContent=row?.description||"";}
el("motion-effect").addEventListener("change",motionControls);

let projectPages=[];
let pageEditIndex=-1;
let navDraft=[],navSource=null,navBusy=false;
function navRows(pages){return pages.map(p=>({slug:p.slug,nav_label:p.nav_label||"",show_in_nav:p.show_in_nav!==false}));}
function navChanged(){return JSON.stringify(navDraft)!==JSON.stringify(navRows(projectPages));}
function refreshNavPreview(){
 const preview=el("navigation-preview");preview.replaceChildren();
 for(const name of ["Home",...navDraft.filter(r=>r.show_in_nav).map(r=>r.nav_label.trim()||projectPages.find(p=>p.slug===r.slug)?.title||r.slug)]){
  const li=document.createElement("li");li.textContent=name;preview.append(li);
 }
 el("navigation-apply").disabled=navBusy||!navChanged();el("navigation-discard").disabled=navBusy||!navChanged();
}
function renderNavigation(){
 const list=el("navigation-editor");list.replaceChildren();
 navDraft.forEach((row,i)=>{
  const page=projectPages.find(p=>p.slug===row.slug),group=document.createElement("fieldset"),legend=document.createElement("legend");legend.textContent=page?.title||row.slug;group.append(legend);
  const label=document.createElement("label"),input=document.createElement("input");label.textContent="Link label ";input.value=row.nav_label;input.maxLength=60;input.setAttribute("aria-label","Navigation label for "+row.slug);input.disabled=navBusy;label.append(input);group.append(label);
  const visibility=document.createElement("label"),check=document.createElement("input");check.type="checkbox";check.checked=row.show_in_nav;check.disabled=navBusy;check.setAttribute("aria-label","Show navigation link for "+row.slug);visibility.append(check,document.createTextNode(" Show link"));group.append(visibility);
  for(const control of [input,check])for(const event of ["input","change"])control.addEventListener(event,e=>e.stopPropagation());
  input.addEventListener("keydown",e=>{if(e.key==="Enter")e.preventDefault();});
  input.addEventListener("input",()=>{row.nav_label=input.value;refreshNavPreview();});
  check.addEventListener("change",()=>{row.show_in_nav=check.checked;refreshNavPreview();});
  for(const delta of [-1,1]){
   const b=document.createElement("button");b.type="button";b.textContent=delta<0?"Move up":"Move down";b.setAttribute("aria-label",b.textContent+" navigation link "+row.slug);b.disabled=navBusy||i+delta<0||i+delta>=navDraft.length;
   b.addEventListener("click",()=>{[navDraft[i],navDraft[i+delta]]=[navDraft[i+delta],navDraft[i]];renderNavigation();Array.from(list.querySelectorAll("button")).find(x=>x.getAttribute("aria-label")===b.getAttribute("aria-label")&&!x.disabled)?.focus();});group.append(b);
  }
  list.append(group);
 });
 refreshNavPreview();
}
function resetNavigation(){navSource=projectPages;navDraft=navRows(projectPages);renderNavigation();}
el("navigation-discard").addEventListener("click",resetNavigation);
el("navigation-apply").addEventListener("click",async()=>{
 if(navBusy||!navChanged())return;
 const session=token,source=navSource,original=JSON.stringify(projectPages),draft=structuredClone(navDraft);
 if(pageEditIndex>=0){message("Save or close the current page edit first");return;}
 navBusy=true;renderNavigation();
 try{
  const checked=await api("/pages/navigation/validate",{pages:draft});
  if(!token||session!==token||source!==projectPages||original!==JSON.stringify(projectPages)||pageEditIndex>=0)return;
  if(checked.length!==projectPages.length||checked.some(r=>!projectPages.some(p=>p.slug===r.slug)))throw Error("Navigation pages changed");
  projectPages=checked.map(r=>({...projectPages.find(p=>p.slug===r.slug),nav_label:r.nav_label,show_in_nav:r.show_in_nav}));
  renderPages();queuePreview();message("Navigation changes applied to draft");
 }catch(err){if(session===token)message(err.message);}
 finally{navBusy=false;renderNavigation();}
});
function openPageDraft(page,index){
 pageEditIndex=index;
 for(const k of ["slug","title","body"])el("page-editor").elements.namedItem(k).value=page[k];
 el("page-nav-label").value=page.nav_label||"";el("page-description").value=page.description||"";el("page-show-nav").checked=page.show_in_nav!==false;
 loadPageVisual(page);
}
function duplicatePageDraft(page){
 if(projectPages.length>=6){message("Maximum six additional pages");return;}
 const copy=structuredClone(page);
 let count=1;
 do{const suffix=count===1?"-copy":"-copy-"+count;copy.slug=page.slug.slice(0,48-suffix.length).replace(/-+$/,"")+suffix;count++;}while(projectPages.some(p=>p.slug===copy.slug));
 copy.title=page.title.slice(0,95).trimEnd()+" copy";copy.nav_label="";copy.show_in_nav=false;
 openPageDraft(copy,-1);message("Page copy ready to edit; save to add it");el("page-editor").elements.namedItem("slug").focus();
}
function renderPages(){
 const list=el("project-pages"),picker=el("preview-page"),selected=picker.value;
 list.replaceChildren();picker.replaceChildren(new Option("Home","index.html"));
 projectPages.forEach((page,i)=>{
  picker.add(new Option(page.title,page.slug+".html"));const li=document.createElement("li");li.append(document.createTextNode(page.title+" / "+page.slug+" "));
  for(const action of ["Edit","Duplicate","Move up","Move down","Remove"]){
   const b=document.createElement("button");b.type="button";b.textContent=action;b.setAttribute("aria-label",action+" page "+page.title);
   b.disabled=(action==="Move up"&&i===0)||(action==="Move down"&&i===projectPages.length-1)||(action==="Duplicate"&&projectPages.length>=6);
   b.addEventListener("click",()=>{
    if(!b.isConnected||projectPages[i]!==page)return;
    if(action==="Edit"){openPageDraft(page,i);return;}
    if(action==="Duplicate"){duplicatePageDraft(page);return;}
    if(action==="Remove")projectPages.splice(i,1);else{const target=i+(action==="Move up"?-1:1);[projectPages[i],projectPages[target]]=[projectPages[target],projectPages[i]];}
    pageEditIndex=-1;el("page-editor").reset();loadPageVisual(null);renderPages();queuePreview();
   });li.append(b);
  }list.append(li);
 });
 picker.value=Array.from(picker.options).some(o=>o.value===selected)?selected:"index.html";resetNavigation();
}
function applyPages(pages){projectPages=Array.isArray(pages)?structuredClone(pages):[];pageEditIndex=-1;el("page-editor").reset();loadPageVisual(null);el("preview-page").value="index.html";renderPages();}
function pageDraftFingerprint(){return JSON.stringify([Object.fromEntries(new FormData(el("page-editor"))),el("page-nav-label").value,el("page-description").value,el("page-show-nav").checked,el("page-components-config").value,el("page-canvas-config").value]);}
let pageSaveBusy=false;
bind("page-editor",async data=>{
 if(pageSaveBusy)return;
 if(pageEditIndex<0&&projectPages.length>=6)throw Error("Maximum six pages");
 if(projectPages.some((p,i)=>p.slug===data.slug&&i!==pageEditIndex)||["index","style","server","request","project","tokens","quality","motion","components","licenses"].includes(data.slug))throw Error("Choose a unique non-reserved slug");
 const session=token,source=projectPages,original=JSON.stringify(source),index=pageEditIndex,epoch=pageVisualEpoch,fingerprint=pageDraftFingerprint();
 data.nav_label=el("page-nav-label").value.trim();data.description=el("page-description").value.trim();data.show_in_nav=el("page-show-nav").checked;
 const components=el("page-components-config").value.trim(),canvas=el("page-canvas-config").value.trim();
 if(components)data.component_blocks=JSON.parse(components);if(canvas)data.canvas=JSON.parse(canvas);
 pageSaveBusy=true;
 try{
  const checked=await api("/pages/validate",{page:data});
  if(!token||session!==token)return;
  if(source!==projectPages||original!==JSON.stringify(projectPages)||index!==pageEditIndex||epoch!==pageVisualEpoch||fingerprint!==pageDraftFingerprint()){message("Page draft changed during validation; save again");return;}
  if(index<0)projectPages.push(checked);else projectPages[index]=checked;
  pageEditIndex=-1;el("page-editor").reset();loadPageVisual(null);renderPages();queuePreview();message("Page saved to current draft");
 }finally{pageSaveBusy=false;}
});
el("new-page").addEventListener("click",()=>{pageEditIndex=-1;el("page-editor").reset();loadPageVisual(null);});
el("preview-page").addEventListener("change",()=>{if(el("generator").reportValidity())renderProjectPreview().catch(err=>message(err.message));});

async function inventoryAction(path,download=false){try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);const result=await api(path,data);el("inventory-results").textContent=JSON.stringify(result,null,2);if(download){const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="forge-sbom.cdx.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}}catch(err){message(err.message);}}
bind("inventory-compare",async data=>{
 const session=token,form=el("inventory-compare"),snapshot=JSON.stringify(data);
 data.resource_id=Number(data.resource_id);
 const result=await api("/inventory/compare",data);
 if(token&&session===token&&snapshot===JSON.stringify(Object.fromEntries(new FormData(form))))el("inventory-results").textContent=JSON.stringify(result,null,2);
});
el("lockfile-read").addEventListener("click",()=>inventoryAction("/inventory/lockfile"));
el("gomod-read").addEventListener("click",()=>inventoryAction("/inventory/gomod"));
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
function builderState(scope){
 const page=scope==="page";
 return structuredClone({blocks:page?pageVisualBlocks:projectComponents,layout:page?pageVisualLayout:canvasState,enabled:el(page?"page-layout-enabled":"canvas-enabled").checked,selection:inspectorSelection[scope]});
}
function rememberCanvas(){canvasUndo.push(builderState("home"));if(canvasUndo.length>30)canvasUndo.shift();canvasRedo=[];}
function restoreBuilder(scope,state){
 const page=scope==="page";
 // Clear uncommitted inspector drafts and legacy editor targets.
 inlineDrafts[scope]=null;inspectorSelection[scope]=state.selection;
 if(page){pageVisualEpoch++;pageVisualBlocks=state.blocks;pageVisualLayout=state.layout;el("page-layout-enabled").checked=state.enabled;clearPageComponent();refreshPageVisual();}
 else{projectComponents=state.blocks;canvasState=state.layout;el("canvas-enabled").checked=state.enabled;componentEditIndex=-1;renderProjectComponents();queuePreview();}
}
function builderHistory(scope,redo=false){
 const page=scope==="page",undo=page?pageVisualUndo:canvasUndo,forward=page?pageVisualRedo:canvasRedo,source=redo?forward:undo,target=redo?undo:forward;
 if(!source.length)return;target.push(builderState(scope));if(target.length>30)target.shift();restoreBuilder(scope,source.pop());
}
function builderHistoryControls(scope){
 const page=scope==="page";
 el(page?"page-layout-undo":"canvas-undo").disabled=!(page?pageVisualUndo:canvasUndo).length;
 el(page?"page-layout-redo":"canvas-redo").disabled=!(page?pageVisualRedo:canvasRedo).length;
}
function removeComponentFromLayout(plan,index){
 const tree=layoutTree(plan);
 function prune(nodes){
  return nodes.flatMap(node=>{
   if(node.children){const children=prune(node.children);return children.length?[{...node,children}]:[];}
   const key=node.block.key;
   if(key==="component:"+index)return [];
   if(key.startsWith("component:")&&Number(key.slice(10))>index)return [{block:{...node.block,key:"component:"+(Number(key.slice(10))-1)}}];
   return [node];
  });
 }
 return flattenLayoutTree(prune(tree));
}
function remapComponentLayout(from,to){if(to===null){canvasState=removeComponentFromLayout(canvasState,from);}else{for(const b of canvasState){if(b.key==="component:"+from)b.key="component:"+to;else if(b.key==="component:"+to)b.key="component:"+from;}}}
function canvasKeys(){const labels=new Map();for(const s of sectionOrder.filter(s=>enabledSections.has(s)))labels.set("section:"+s,"Section: "+s);projectComponents.forEach((b,i)=>labels.set("component:"+i,"Component: "+b.title));if(projectEffect)labels.set("effect","Motion: "+projectEffect.effect);for(const o of el("project-fragments").selectedOptions)labels.set("fragment:"+o.value,"Imported: "+o.textContent);if(projectMedia)labels.set("media","Media: "+projectMedia.title);if(siteMotion)labels.set("canvas-motion","Canvas: "+siteMotion.title);if(el("application-enabled").checked)labels.set("application","Application: estimate");return labels;}
const layoutSpans={full:12,half:6,third:4,quarter:3};
function layoutWidth(b,key){if(key==='mobile_column')return b.mobile==='half'?6:12;if(key==='tablet_column')return b.tablet&&b.tablet!=='auto'?layoutSpans[b.tablet]:['third','quarter'].includes(b.span)?6:layoutSpans[b.span];return layoutSpans[b.span];}
function columnOptions(b,key){return ['auto',...Array.from({length:13-layoutWidth(b,key)},(_,i)=>String(i+1))];}
function normalizeColumns(b){for(const key of ['column','tablet_column','mobile_column'])if(b[key]&&!columnOptions(b,key).includes(b[key]))delete b[key];}
function layoutGridColumn(b,viewport,span){const key=viewport==='mobile'?'mobile_column':viewport==='tablet'?'tablet_column':'column',start=b[key];return start&&start!=='auto'?start+' / span '+span:'span '+span;}
// Additional structured groups use start:span / continue, bounded to eight total levels.
const extraGroupLimit=6;
function normalizeNested(plan){let previous=[];for(const b of plan){let active=[];if(!["start","continue"].includes(b.subgroup)){delete b.nested;previous=[];continue;}const levels=Array.isArray(b.nested)?b.nested.slice(0,extraGroupLimit):[];let canContinue=b.group==="continue"&&b.subgroup==="continue";for(let i=0;i<levels.length;i++){let mode=levels[i];if(mode==="continue"&&canContinue&&previous[i]){active.push(previous[i]);}else{if(mode==="continue")mode="start:full";if(!/^start:(full|half|third|quarter)$/.test(mode))break;levels[i]=mode;active.push({block:b,index:i});canContinue=false;}}if(active.length)b.nested=levels.slice(0,active.length);else delete b.nested;if(b.key==="section:request")for(const origin of active)origin.block.nested[origin.index]="start:full";previous=active;}}
function nestedControls(container,b,label,snapshot,refresh){if(!["start","continue"].includes(b.subgroup))return;const levels=b.nested||[];for(let i=0;i<Math.min(extraGroupLimit,levels.length+1);i++){const lab=document.createElement("label"),sel=document.createElement("select");lab.append(document.createTextNode("Group level "+(i+3)+" "),sel);sel.setAttribute("aria-label","Group level "+(i+3)+" for "+label);const options=[["none","None"],["continue","Continue previous group"],...["full","half","third","quarter"].map(v=>["start:"+v,"Start "+v+" group"])];sel.replaceChildren(...options.map(([v,t])=>new Option(t,v)));sel.value=levels[i]||"none";sel.addEventListener("change",()=>{snapshot();const next=(b.nested||[]).slice();if(sel.value==="none")next.length=i;else next[i]=sel.value;if(next.length)b.nested=next;else delete b.nested;refresh();});container.append(lab);}}
// Decode the validated flat start/continue representation into a temporary tree.
// Moving sibling subtrees does not change group membership or group width.
function layoutTree(plan){
    const root=[],stack=[];
    for(const b of plan){
        const modes=[];
        if(["start","continue"].includes(b.group))modes.push(b.group==="start"?"start:"+(b.group_span||"full"):"continue");
        if(["start","continue"].includes(b.subgroup))modes.push(b.subgroup==="start"?"start:"+(b.subgroup_span||"full"):"continue");
        modes.push(...(b.nested||[]));
        let common=0;
        while(common<modes.length&&modes[common]==="continue"&&common<stack.length)common++;
        stack.length=common;
        for(const mode of modes.slice(common)){
            const node={width:mode.slice(6),children:[]};
            (stack.length?stack[stack.length-1].children:root).push(node);
            stack.push(node);
        }
        const block={...b};
        for(const key of ["group","group_span","subgroup","subgroup_span","nested"])delete block[key];
        (stack.length?stack[stack.length-1].children:root).push({block});
    }
    return root;
}
function flattenLayoutTree(root){
    const result=[];let previous=[];
    function visit(nodes,path){
        for(const node of nodes){
            if(node.children){visit(node.children,[...path,node]);continue;}
            const b={...node.block};
            const mode=(group,i)=>previous[i]===group?"continue":"start";
            if(path[0]){b.group=mode(path[0],0);if(b.group==="start"&&path[0].width!=="full")b.group_span=path[0].width;}
            if(path[1]){b.subgroup=mode(path[1],1);if(b.subgroup==="start"&&path[1].width!=="full")b.subgroup_span=path[1].width;}
            if(path.length>2)b.nested=path.slice(2).map((g,i)=>mode(g,i+2)==="continue"?"continue":"start:"+g.width);
            result.push(b);previous=path;
        }
    }
    visit(root,[]);return result;
}
// Each rendered map/list owns a tree and drag scope. Cross-parent or stale
// drags cannot alter grouping; explicit indent/outdent remain the only reparenting UI.
let activeLayoutDrag=null;
function attachSiblingDrag(source,target,scope,nodes,node,commit){
 source.draggable=true;
 const valid=()=>activeLayoutDrag?.scope===scope&&activeLayoutDrag.nodes===nodes&&activeLayoutDrag.node!==node&&activeLayoutDrag.source.isConnected&&target.isConnected;
 function clear(){for(const e of document.querySelectorAll(".forge-drop-target"))e.classList.remove("forge-drop-target");activeLayoutDrag=null;}
 source.addEventListener("dragstart",e=>{
  if(e.target!==source&&e.target.closest?.("input,select,textarea,button")){e.preventDefault();return;}
  clear();activeLayoutDrag={scope,nodes,node,source};
  e.dataTransfer.effectAllowed="move";e.dataTransfer.setData("text/plain","Forge layout sibling");e.stopPropagation();
 });
 source.addEventListener("dragend",clear);
 target.addEventListener("dragover",e=>{if(!valid())return;e.preventDefault();e.stopPropagation();e.dataTransfer.dropEffect="move";target.classList.add("forge-drop-target");});
 target.addEventListener("dragleave",e=>{if(!target.contains(e.relatedTarget))target.classList.remove("forge-drop-target");});
 target.addEventListener("drop",e=>{
  if(!valid())return;
  e.preventDefault();e.stopPropagation();
  const from=nodes.indexOf(activeLayoutDrag.node),to=nodes.indexOf(node);
  clear();if(from<0||to<0||from===to)return;
  commit(()=>{const [moved]=nodes.splice(from,1);nodes.splice(to,0,moved);});
 });
}
function siblingEditor(plan,snapshot,apply){
 const tree=layoutTree(plan),positions=new Map(),scope={};
 function index(nodes){for(const node of nodes){if(node.children)index(node.children);else positions.set(node.block.key,{nodes,node});}}
 index(tree);
 function commit(change){snapshot();change();apply(flattenLayoutTree(tree));}
 function allowed(key,delta){const p=positions.get(key);if(!p)return false;const i=p.nodes.indexOf(p.node)+delta;return !!delta&&i>=0&&i<p.nodes.length;}
 return {allowed,move(key,delta){if(!allowed(key,delta))return;const {nodes,node}=positions.get(key),i=nodes.indexOf(node);commit(()=>{[nodes[i],nodes[i+delta]]=[nodes[i+delta],nodes[i]];});},
 attach(element,key){const p=positions.get(key);if(p)attachSiblingDrag(element,element,scope,p.nodes,p.node,commit);}};
}
el("logout").addEventListener("click",()=>{activeLayoutDrag=null;});
function firstLayerKey(node){return node.block?node.block.key:firstLayerKey(node.children[0]);}
function layerGroupDepth(node){return node.children?1+Math.max(0,...node.children.map(layerGroupDepth)):0;}
function layerContainsRequest(node){return node.block?node.block.key==="section:request":node.children.some(layerContainsRequest);}
// Session-local style clipboard, deliberately excludes identity, geometry and group membership.
const BLOCK_STYLE_KEYS=["padding","tablet_padding","mobile_padding","min_height","tablet_height","mobile_height","self_align","align","surface","offset","tablet_offset","mobile_offset"];
let blockStyleClipboard=null,stylePresets=[];
function updateStyleClipboard(){
    el("block-style-status").textContent=blockStyleClipboard?"Block style copied; paste into a home or page block.":"No block style copied.";
    for(const button of document.querySelectorAll("[data-paste-block-style]"))button.disabled=!blockStyleClipboard;
    stylePresetControls();
}
function blockStyleActions(parent,b,name,snapshot,refresh){
    const copy=document.createElement("button"),paste=document.createElement("button"),reset=document.createElement("button");
    for(const button of [copy,paste,reset])button.type="button";
    copy.textContent="Copy style";copy.setAttribute("aria-label","Copy style from "+name);
    paste.textContent="Paste style";paste.setAttribute("aria-label","Paste style into "+name);paste.dataset.pasteBlockStyle="";paste.disabled=!blockStyleClipboard;
    reset.textContent="Reset style";reset.setAttribute("aria-label","Reset style for "+name);
    const current=()=>Object.fromEntries(BLOCK_STYLE_KEYS.filter(key=>Object.hasOwn(b,key)).map(key=>[key,b[key]]));
    function applyStyle(style){
        if(BLOCK_STYLE_KEYS.every(key=>b[key]===style[key]))return;
        snapshot();
        for(const key of BLOCK_STYLE_KEYS){delete b[key];if(Object.hasOwn(style,key))b[key]=style[key];}
        refresh();
    }
    copy.addEventListener("click",()=>{blockStyleClipboard=current();updateStyleClipboard();});
    paste.addEventListener("click",()=>{if(blockStyleClipboard)applyStyle(blockStyleClipboard);});
    reset.addEventListener("click",()=>applyStyle({}));
    parent.append(copy,paste,reset);
}
el("block-style-clear").addEventListener("click",()=>{blockStyleClipboard=null;updateStyleClipboard();});
el("logout").addEventListener("click",()=>{blockStyleClipboard=null;updateStyleClipboard();});
// Effective property inspector and bounded direct content editor.
const inspectorSelection={home:null,page:null};
const inlineDrafts={home:null,page:null};
function inlineComponent(scope,key){
 if(!key?.startsWith("component:"))return null;
 const index=Number(key.slice(10)),blocks=scope==="page"?pageVisualBlocks:projectComponents;
 return blocks[index]?{index,blocks,block:blocks[index]}:null;
}
function renderInlineContent(scope,key){
 const panel=el(scope+"-inline-content"),target=inlineComponent(scope,key);
 if(!target){inlineDrafts[scope]=null;panel.hidden=true;panel.replaceChildren();return;}
 panel.hidden=false;
 const old=inlineDrafts[scope];
 if(old&&old.block===target.block&&old.blocks===target.blocks&&old.key===key)return;
 const draft={...target,key,session:token,pageIndex:scope==="page"?pageEditIndex:null};
 inlineDrafts[scope]=draft;panel.replaceChildren();
 const title=document.createElement("h4");title.textContent="Edit selected content";panel.append(title);
 const note=document.createElement("p");note.textContent=scope==="page"?"Apply changes here, then save the page to the project draft.":"Apply changes to the project draft; save the project separately.";panel.append(note);
 function field(label,value,max,multiline=false,parent=panel){
  const wrap=document.createElement("label"),input=document.createElement(multiline?"textarea":"input");
  wrap.textContent=label+" ";input.value=value;input.maxLength=max;input.setAttribute("aria-label",scope+" inline "+label);if(multiline)input.rows=2;
  // Avoid causing the parent generator's live preview to run before Apply.
  for(const event of ["input","change"])input.addEventListener(event,e=>e.stopPropagation());
  if(!multiline)input.addEventListener("keydown",e=>{if(e.key==="Enter")e.preventDefault();});
  wrap.append(input);parent.append(wrap);return input;
 }
 const typeLabel=document.createElement("label"),typeSelect=document.createElement("select"),typeHelp=document.createElement("p");
 typeLabel.textContent="Component pattern ";typeSelect.setAttribute("aria-label",scope+" inline component pattern");
 typeSelect.replaceChildren(...libraryRows.component.map(row=>new Option(row.name+" · "+row.pattern,row.id)));
 if(!componentCatalogRow(target.block.component))typeSelect.add(new Option(target.block.component,target.block.component));
 typeSelect.value=target.block.component;
 function showPattern(){const meta=componentCatalogRow(typeSelect.value);typeHelp.textContent=meta?meta.description+" — Existing title and rows are retained; verify that the content fits the new pattern.":"Current pattern; catalog metadata unavailable.";}
 for(const event of ["input","change"])typeSelect.addEventListener(event,e=>e.stopPropagation());
 typeSelect.addEventListener("change",showPattern);
 typeLabel.append(typeSelect);panel.append(typeLabel,typeHelp);showPattern();
 const heading=field("component title",target.block.title,120);
 const rows=structuredClone(target.block.rows),rowList=document.createElement("div"),add=document.createElement("button"),count=document.createElement("p");
 add.type="button";add.textContent="Add content row";count.setAttribute("role","status");panel.append(count,rowList,add);
 let busy=false,previewEpoch=0;
 const previewButton=document.createElement("button"),previewFrame=document.createElement("iframe"),previewStatus=document.createElement("p");
 previewButton.type="button";previewButton.textContent="Preview inline draft";
 previewFrame.title=scope+" inline draft preview";previewFrame.setAttribute("sandbox","");previewFrame.hidden=true;previewFrame.width="100%";previewFrame.height="300";
 previewStatus.setAttribute("role","status");previewStatus.textContent="Preview uses draft content only; nothing is applied.";
 function invalidatePreview(){previewEpoch++;previewFrame.hidden=true;previewFrame.removeAttribute("srcdoc");previewStatus.textContent="Draft changed; preview again.";}
 const configForDraft=()=>({component:typeSelect.value,title:heading.value,rows:structuredClone(rows)});
 function validDraft(config){if(!config.title.trim()||config.rows.some(r=>!r.label.trim()||!r.value.trim()))throw Error("Enter a title and all row labels and values");}
 function draftIsCurrent(){const current=inlineComponent(scope,key);return !!token&&token===draft.session&&inlineDrafts[scope]===draft&&inspectorSelection[scope]===key&&current?.block===draft.block&&current.blocks===draft.blocks&&(scope!=="page"||pageEditIndex===draft.pageIndex);}
 heading.addEventListener("input",invalidatePreview);typeSelect.addEventListener("change",invalidatePreview);
 previewButton.addEventListener("click",async()=>{
  if(busy||previewButton.disabled)return;
  const epoch=++previewEpoch;previewButton.disabled=true;previewFrame.hidden=true;previewStatus.textContent="Validating preview…";
  try{
   const config=configForDraft();validDraft(config);
   const result=await api("/components/preview",config);
   if(!draftIsCurrent()||epoch!==previewEpoch)return;
   previewFrame.srcdoc=result.html;previewFrame.hidden=false;previewStatus.textContent="Draft preview ready; no changes applied.";
  }catch(err){if(draftIsCurrent()&&epoch===previewEpoch)previewStatus.textContent=err.message;}
  finally{previewButton.disabled=busy;}
 });
 function renderRows(focusIndex=null,focusAction="label"){
  rowList.replaceChildren();count.textContent=rows.length+" of 12 content rows";add.disabled=busy||rows.length>=12;
  rows.forEach((row,i)=>{
   const group=document.createElement("fieldset"),legend=document.createElement("legend");legend.textContent="Content row "+(i+1);group.append(legend);rowList.append(group);
   const label=field("row "+(i+1)+" label",row.label,160,false,group),value=field("row "+(i+1)+" value",row.value,500,true,group);
   label.disabled=value.disabled=busy;
   label.addEventListener("input",()=>{row.label=label.value;invalidatePreview();});value.addEventListener("input",()=>{row.value=value.value;invalidatePreview();});
   for(const [action,caption] of [["up","Move up"],["down","Move down"],["duplicate","Duplicate"],["remove","Remove"]]){
    const button=document.createElement("button");button.type="button";button.textContent=caption;button.setAttribute("aria-label",scope+" "+caption.toLowerCase()+" row "+(i+1));
    button.disabled=busy||(action==="up"&&i===0)||(action==="down"&&i===rows.length-1)||(action==="remove"&&rows.length===1)||(action==="duplicate"&&rows.length===12);
    button.addEventListener("click",()=>{
     if(busy)return;
     invalidatePreview();
     if(action==="duplicate"){rows.splice(i+1,0,{...row});renderRows(i+1);}
     else if(action==="remove"){rows.splice(i,1);renderRows(Math.min(i,rows.length-1));}
     else{const j=i+(action==="up"?-1:1);[rows[i],rows[j]]=[rows[j],rows[i]];renderRows(j,action);}
    });
    group.append(button);
    if(i===focusIndex&&action===focusAction&&!button.disabled)button.focus();
   }
   if(i===focusIndex&&(focusAction==="label"||!group.contains(document.activeElement)))label.focus();
  });
 }
 add.addEventListener("click",()=>{if(!busy&&rows.length<12){invalidatePreview();rows.push({label:"",value:""});renderRows(rows.length-1);}});
 renderRows();
 const actions=document.createElement("div"),save=document.createElement("button"),discard=document.createElement("button");
 save.type=discard.type="button";save.textContent="Apply inline content";discard.textContent="Discard inline changes";
 actions.append(previewButton,save,discard);panel.append(actions,previewStatus,previewFrame);
 const presetName=field("draft preset name","",80),presetSave=document.createElement("button"),presetStatus=document.createElement("p");
 presetSave.type="button";presetSave.textContent="Save inline draft as new preset";presetStatus.setAttribute("role","status");
 presetStatus.textContent="Save a private copy of these fields without applying them to the project.";
 panel.append(presetSave,presetStatus);
 presetSave.addEventListener("click",async()=>{
  if(presetSave.disabled||busy||!draftIsCurrent())return;
  const session=token;const name=presetName.value.trim();presetSave.disabled=true;
  try{
   if(!name)throw Error("Enter a preset name");
   const block=configForDraft();validDraft(block);
   const result=await api("/components/presets/save",{name,block});
   if(!token||token!==session)return;
   await loadComponentPresets(result.id);
   if(!token||token!==session)return;
   if(draftIsCurrent())presetStatus.textContent="Private draft preset saved; project unchanged.";
   message("Component preset saved");
  }catch(err){if(draftIsCurrent())presetStatus.textContent=err.message;}
  finally{presetSave.disabled=false;}
 });
 discard.addEventListener("click",()=>{inlineDrafts[scope]=null;renderInlineContent(scope,key);});
 save.addEventListener("click",async()=>{
  if(save.disabled)return;invalidatePreview();save.disabled=true;discard.disabled=true;previewButton.disabled=true;busy=true;heading.disabled=true;typeSelect.disabled=true;renderRows();
  try{
   const config=configForDraft();validDraft(config);
   const result=await api("/components/preview",config);
   if(!draftIsCurrent())return;
   const current=inlineComponent(scope,key);
   (scope==="page"?pageVisualSnapshot:rememberCanvas)();
   current.blocks[current.index]=result.config;
   inlineDrafts[scope]=null;
   if(scope==="page"){clearPageComponent();refreshPageVisual();}
   else{componentEditIndex=-1;renderProjectComponents();queuePreview();}
   message("Inline content applied to draft");
  }catch(err){if(inlineDrafts[scope]===draft&&token===draft.session)message(err.message);}
  finally{save.disabled=false;discard.disabled=false;busy=false;heading.disabled=false;typeSelect.disabled=false;previewButton.disabled=false;if(inlineDrafts[scope]===draft)renderRows();}
 });
}
function inspectBlock(scope,key){
 inspectorSelection[scope]=key;renderBlockInspector(scope);
}
// All alignment values use the existing validated 12-column fields.
// Batch targets are explicit siblings of the primary selection, never descendants.
function renderAlignment(scope,key){
 const panel=el(scope+"-alignment"),page=scope==="page",plan=page?pageVisualLayout:canvasState,labels=page?pageLabels():canvasKeys();
 const viewport=el(page?"page-layout-viewport":"canvas-breakpoint").value;
 const column=viewport==="mobile"?"mobile_column":viewport==="tablet"?"tablet_column":"column";
 const width=viewport==="mobile"?"mobile":viewport==="tablet"?"tablet":"span";
 panel.replaceChildren();panel.hidden=true;
 if(!key||key==="section:request")return;
 let siblings=[],siblingNodes=null,parent=null,depth=0;
 const tree=layoutTree(plan);
 function search(nodes,level=0,owner=null){
  if(nodes.some(n=>n.block?.key===key)){siblings=nodes.filter(n=>n.block&&n.block.key!=="section:request").map(n=>n.block.key);siblingNodes=nodes;parent=owner;depth=level;return true;}
  return nodes.some(n=>n.children&&search(n.children,level+1,{node:n,siblings:nodes}));
 }
 search(tree);
 const primary=plan.find(b=>b.key===key);
 if(!primary||!siblings.length)return;
 panel.hidden=false;
 const heading=document.createElement("h4");heading.textContent="Align, size and group blocks";panel.append(heading);
 const note=document.createElement("p");note.textContent="Current viewport: "+viewport+". Select additional sibling blocks to apply one undoable change. Request forms and nested group boundaries are protected.";panel.append(note);
 const checks=[];
 for(const id of siblings.filter(k=>k!==key)){
  const label=document.createElement("label"),check=document.createElement("input");check.type="checkbox";check.setAttribute("aria-label",scope+" include "+labels.get(id));
  for(const event of ["input","change"])check.addEventListener(event,e=>e.stopPropagation());label.append(check,document.createTextNode(" Also select "+labels.get(id)));panel.append(label);checks.push({id,check});
 }
 const names={3:"quarter",4:"third",6:"half",12:"full"};
 // Explicit property patch: unset fields are never touched. Use the same
 // enums as the existing row editor and the server's validated canvas.
 const fields=document.createElement("fieldset"),legend=document.createElement("legend");legend.textContent="Edit selected block properties";fields.append(legend);
 const prefix=viewport==="desktop"?"":viewport+"_";
 const definitions=[
  [width,"Width",viewport==="mobile"?["auto","full","half"]:viewport==="tablet"?["auto","full","half","third","quarter"]:["full","half","third","quarter"]],
  [prefix+"padding","Padding",viewport==="desktop"?["none","small","medium","large"]:["auto","none","small","medium","large"]],
  [viewport==="desktop"?"min_height":prefix+"height","Minimum height",viewport==="desktop"?["auto","small","medium","large"]:["inherit","auto","small","medium","large"]],
  [prefix+"offset","Leading space",["none","small","medium","large","extra"]],
  ["surface","Surface (all viewports)",["plain","panel","accent-line","outlined"]],
  ["align","Text alignment (all viewports)",["start","center","end"]],
  ["self_align","Self alignment (all viewports)",["start","center","end","stretch"]]
 ];
 const edits=definitions.map(([property,label,options])=>{
  const wrap=document.createElement("label"),select=document.createElement("select");wrap.textContent=label+" ";select.setAttribute("aria-label",scope+" batch "+label);
  select.replaceChildren(new Option("Leave unchanged",""),...options.map(v=>new Option(v,v)));
  for(const event of ["input","change"])select.addEventListener(event,e=>e.stopPropagation());
  wrap.append(select);fields.append(wrap);return {property,select,options};
 });
 const apply=document.createElement("button");apply.type="button";apply.textContent="Apply selected properties";
 apply.addEventListener("click",()=>{
  if(inspectorSelection[scope]!==key||!apply.isConnected)return;
  const patch=Object.fromEntries(edits.filter(e=>e.options.includes(e.select.value)).map(e=>[e.property,e.select.value]));
  if(!Object.keys(patch).length){message("Choose at least one property");return;}
  const chosen=new Set([key,...checks.filter(x=>x.check.checked).map(x=>x.id)]);
  const targets=plan.filter(b=>chosen.has(b.key));
  const next=targets.map(b=>{const copy={...b,...patch};if(Object.hasOwn(patch,width))normalizeColumns(copy);return copy;});
  if(next.every((b,i)=>JSON.stringify(b)===JSON.stringify(targets[i])))return;
  (page?pageVisualSnapshot:rememberCanvas)();
  for(let i=0;i<targets.length;i++){const b=targets[i];for(const k of Object.keys(patch))b[k]=next[i][k];if(Object.hasOwn(patch,width))for(const k of ["column","tablet_column","mobile_column"]){if(Object.hasOwn(next[i],k))b[k]=next[i][k];else delete b[k];}}
  (page?refreshPageVisual:queuePreview)();message("Selected properties applied to "+targets.length+" block(s)");
 });
 fields.append(apply);panel.append(fields);
 for(const [action,label] of [["start","Align to grid start"],["center","Center on grid"],["end","Align to grid end"],["auto","Reset column placement"],["match","Match selected width"],["responsive-reset","Reset current viewport overrides"],["group","Group selected siblings"],["ungroup","Dissolve immediate group"],["match-style","Match selected block style"],["reset-style","Reset selected block styles"]]){
  const button=document.createElement("button");button.type="button";button.textContent=label;
  if(action==="responsive-reset")button.disabled=viewport==="desktop";
  if(action==="group")button.disabled=depth>=8||siblings.length<2;
  if(action==="ungroup")button.disabled=!parent||layerContainsRequest(parent.node);
  button.addEventListener("click",()=>{
   if(inspectorSelection[scope]!==key||!panel.isConnected||!button.isConnected)return;
   const chosen=new Set([key,...checks.filter(x=>x.check.checked).map(x=>x.id)]);
   const targets=plan.filter(b=>chosen.has(b.key));
   if(action==="group"||action==="ungroup"){
    if(action==="group"){
     if(depth>=8||!siblingNodes)return;
     const positions=siblingNodes.map((n,i)=>n.block&&chosen.has(n.block.key)?i:-1).filter(i=>i>=0);
     if(positions.length<2){message("Select at least two sibling blocks to group");return;}
     if(positions[positions.length-1]-positions[0]+1!==positions.length){message("Select consecutive sibling blocks to preserve layout order");return;}
     (page?pageVisualSnapshot:rememberCanvas)();
     const children=siblingNodes.splice(positions[0],positions.length);
     siblingNodes.splice(positions[0],0,{width:"full",children});
    }else{
     if(!parent||layerContainsRequest(parent.node))return;
     const at=parent.siblings.indexOf(parent.node);
     if(at<0)return;
     (page?pageVisualSnapshot:rememberCanvas)();
     parent.siblings.splice(at,1,...parent.node.children);
    }
    const next=flattenLayoutTree(tree);
    if(page){pageVisualLayout=next;refreshPageVisual();}else{canvasState=next;queuePreview();}
    message(action==="group"?"Selected siblings grouped":"Immediate group dissolved; child order preserved");
    return;
   }
   if(action==="match-style"||action==="reset-style"){
    if(action==="match-style"&&targets.length<2){message("Select at least one additional sibling to match style");return;}
    // Cosmetic snapshots only: all responsive style fields, never widths,
    // columns, identities, content or grouping metadata.
    const style=action==="match-style"?Object.fromEntries(BLOCK_STYLE_KEYS.filter(k=>Object.hasOwn(primary,k)).map(k=>[k,primary[k]])):{};
    const changed=targets.filter(b=>BLOCK_STYLE_KEYS.some(k=>b[k]!==style[k]));
    if(!changed.length){message("Selected block styles already match");return;}
    (page?pageVisualSnapshot:rememberCanvas)();
    for(const b of changed)for(const k of BLOCK_STYLE_KEYS){delete b[k];if(Object.hasOwn(style,k))b[k]=style[k];}
    (page?refreshPageVisual:queuePreview)();
    message("Style applied to "+changed.length+" block(s)");
    return;
   }
   if(action==="match"&&targets.length<2){message("Select at least one additional sibling to match width");return;}
   if(action==="responsive-reset"){
    if(viewport==="desktop")return;
    // Delete only device-specific overrides; keep base styles, the other
    // breakpoint, content, group membership and DOM order unchanged.
    const keys=[width,column,viewport+"_padding",viewport+"_height",viewport+"_offset"];
    const changed=targets.filter(b=>keys.some(k=>Object.hasOwn(b,k)));
    if(!changed.length){message("No "+viewport+" overrides to reset");return;}
    (page?pageVisualSnapshot:rememberCanvas)();
    for(const b of changed)for(const k of keys)delete b[k];
    (page?refreshPageVisual:queuePreview)();
    message("Reset "+viewport+" overrides on "+changed.length+" block(s)");
    return;
   }
   const next=targets.map(b=>{
    const copy={...b},w=layoutWidth(b,column);
    if(action==="match"){copy[width]=names[layoutWidth(primary,column)];normalizeColumns(copy);}
    else if(action==="auto")delete copy[column];
    else copy[column]=String(action==="start"?1:action==="end"?13-w:1+Math.floor((12-w)/2));
    return copy;
   });
   if(next.every((b,i)=>JSON.stringify(b)===JSON.stringify(targets[i])))return;
   (page?pageVisualSnapshot:rememberCanvas)();
   for(let i=0;i<targets.length;i++){const b=targets[i];if(action==="auto"||!Object.hasOwn(next[i],column))delete b[column];else b[column]=next[i][column];if(action==="match")b[width]=next[i][width];}
   (page?refreshPageVisual:queuePreview)();
   message("Block alignment applied to "+targets.length+" block(s)");
  });
  panel.append(button);
 }
}
function renderBlockInspector(scope){
 const page=scope==="page",prefix=page?"page":"home",panel=el(prefix+"-block-inspector"),summary=el(prefix+"-inspector-summary"),edit=el(prefix+"-inspector-edit");
 const enabled=el(page?"page-layout-enabled":"canvas-enabled").checked,plan=page?pageVisualLayout:canvasState,labels=page?pageLabels():canvasKeys(),key=inspectorSelection[scope];
 const b=enabled?plan.find(entry=>entry.key===key):null;
 panel.hidden=!enabled;summary.replaceChildren();edit.disabled=true;
 const board=el(page?"page-layout-board":"canvas-board");
 for(const card of board.querySelectorAll(".canvas-map-card"))card.classList.toggle("inspected-block",!!b&&card.dataset.blockKey===key);
 if(!b){inspectorSelection[scope]=null;summary.textContent="Select a block on the layout map or in the layers panel.";renderInlineContent(scope,null);renderAlignment(scope,null);return;}
 const viewport=el(page?"page-layout-viewport":"canvas-breakpoint").value,column=viewport==="mobile"?"mobile_column":viewport==="tablet"?"tablet_column":"column",p=viewport==="desktop"?"":viewport+"_";
 const pad=p&&b[p+"padding"]&&b[p+"padding"]!=="auto"?b[p+"padding"]:b.padding||"none";
 const height=p&&b[p+"height"]&&b[p+"height"]!=="inherit"?b[p+"height"]:b.min_height||"auto";
 const depth=(["start","continue"].includes(b.group)?1:0)+(["start","continue"].includes(b.subgroup)?1:0)+(b.nested?.length||0);
 const heading=document.createElement("strong");heading.textContent=labels.get(key);summary.append(heading);
 const component=key.startsWith("component:")?(page?pageVisualBlocks:projectComponents)[Number(key.slice(10))]:null;
 const meta=component?componentCatalogRow(component.component):null;
 const rows=[["Block type",meta?meta.name:key.split(":")[0]],["Viewport",viewport],["Grid width",layoutWidth(b,column)+" of 12 columns"],["Column start",b[column]||"auto"],["Group depth",String(depth)],["Padding",pad],["Minimum height",height],["Surface",b.surface||"plain"],["Text alignment",b.align||"start"],["Leading space",b[p+"offset"]||"none"]];
 if(component)rows.push(["Content rows",String(component.rows.length)],["Rendering pattern",meta?.pattern||component.component]);
 const dl=document.createElement("dl");dl.className="forge-inspector-values";
 for(const [label,value] of rows){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=label;dd.textContent=value;dl.append(dt,dd);}summary.append(dl);edit.disabled=!component;renderInlineContent(scope,component?key:null);renderAlignment(scope,key);
}
function componentCatalogRow(id){return libraryRows.component.find(row=>row.id===id);}
for(const scope of ["home","page"]){
 el(scope+"-inspector-edit").addEventListener("click",()=>{
  const key=inspectorSelection[scope];if(!key?.startsWith("component:"))return;
  const index=Number(key.slice(10)),page=scope==="page",list=el(page?"page-component-list":"project-components"),item=list.children[index];
  const button=item?.querySelector("button");if(!button)return;button.click();
  if(page){el("page-component-title").focus();el("page-component-title").scrollIntoView({block:"center"});}
 });
}
el("logout").addEventListener("click",()=>{inspectorSelection.home=null;inspectorSelection.page=null;for(const scope of ["home","page"])renderInlineContent(scope,null);});
const collapsedLayers={"canvas-layers":new Set(),"page-layers":new Set()};
function filterLayers(container){
 const query=el(container.id+"-search").value.trim().toLowerCase();let matches=0;
 function visit(list){let any=false;for(const li of list.children){const own=li.dataset.layerName.toLowerCase().includes(query),nested=li.querySelector(":scope > ul"),child=nested?visit(nested):false;if(own)matches++;li.hidden=!!query&&!own&&!child;if(nested){const toggle=li.querySelector(":scope > .forge-layer-row > [data-layer-toggle]"),collapsed=!query&&collapsedLayers[container.id].has(li.dataset.layerGroup);nested.hidden=collapsed;if(toggle){toggle.textContent=collapsed?"Expand":"Collapse";toggle.setAttribute("aria-expanded",String(!collapsed));toggle.disabled=!!query;}}any=any||!li.hidden;}return any;}
 const list=container.querySelector(":scope > ul");if(list)visit(list);
 el(container.id+"-search-status").textContent=query?matches+" matching layers; ancestors retained. Ordering uses all siblings.":"";
}
for(const id of ["canvas-layers","page-layers"]){const field=el(id+"-search");for(const event of ["input","change"])field.addEventListener(event,e=>{e.stopPropagation();filterLayers(el(id));});for(const action of ["collapse","expand"])el(id+"-"+action).addEventListener("click",()=>{field.value="";const state=collapsedLayers[id];state.clear();if(action==="collapse")for(const li of el(id).querySelectorAll("[data-layer-group]"))state.add(li.dataset.layerGroup);filterLayers(el(id));});}
function renderLayers(container,plan,labels,snapshot,apply,selectBlock){
    const page=container.id==="page-layers",blocks=page?pageVisualBlocks:projectComponents;
    function componentKeys(node){
        return node.children?node.children.flatMap(componentKeys):[node.block.key];
    }
    const tree=layoutTree(plan),dragScope={};
    const oldFocus=container.contains(document.activeElement)?document.activeElement.dataset.layerAction:null;
    container.replaceChildren();
    function renderNodes(nodes,depth,parent=null){
        const list=document.createElement("ul");list.className="forge-layer-list";
        nodes.forEach((node,i)=>{
            const li=document.createElement("li"),row=document.createElement("div");row.className="forge-layer-row";
            const key=firstLayerKey(node),name=node.children?"Group "+(depth+1)+" · "+labels.get(key):labels.get(key);
            const id=(node.children?"group:"+depth+":":"block:")+key;li.dataset.layerName=name;
            const heading=document.createElement("button");heading.type="button";
            heading.textContent=node.children?name+" ("+node.width+")":name;
            heading.setAttribute("aria-label",(node.children?"Select or drag ":"Select layer ")+name);heading.addEventListener("click",()=>selectBlock(key));
            row.append(heading);
            attachSiblingDrag(heading,row,dragScope,nodes,node,change=>{snapshot();change();apply(flattenLayoutTree(tree));});
            for(const delta of [-1,1]){
                const button=document.createElement("button");button.type="button";button.textContent=delta<0?"↑":"↓";
                button.setAttribute("aria-label","Move "+name+(delta<0?" up":" down"));button.dataset.layerAction=id+":"+delta;
                button.disabled=i+delta<0||i+delta>=nodes.length;
                button.addEventListener("click",()=>{snapshot();[nodes[i],nodes[i+delta]]=[nodes[i+delta],nodes[i]];apply(flattenLayoutTree(tree));});
                row.append(button);
            }
            for(const [edge,title,icon] of [[0,"first","⇤"],[nodes.length-1,"last","⇥"]]){
                const button=document.createElement("button");button.type="button";button.textContent=icon;
                button.setAttribute("aria-label","Move "+name+" "+title+" among siblings");button.dataset.layerAction=id+":"+title;button.disabled=i===edge;
                button.addEventListener("click",()=>{if(!button.isConnected||button.disabled)return;snapshot();nodes.splice(i,1);nodes.splice(edge,0,node);apply(flattenLayoutTree(tree));message("Layer moved "+title+" among siblings");});row.append(button);
            }
            const previous=nodes[i-1];
            const indent=document.createElement("button");indent.type="button";indent.textContent="→";
            indent.setAttribute("aria-label","Move "+name+" into previous group");indent.dataset.layerAction=id+":indent";
            indent.disabled=!previous?.children||depth+1+layerGroupDepth(node)>8||(layerContainsRequest(node)&&previous.width!=="full");
            indent.addEventListener("click",()=>{snapshot();nodes.splice(i,1);previous.children.push(node);apply(flattenLayoutTree(tree));});
            const outdent=document.createElement("button");outdent.type="button";outdent.textContent="←";
            outdent.setAttribute("aria-label","Move "+name+" out of group");outdent.dataset.layerAction=id+":outdent";outdent.disabled=!parent;
            outdent.addEventListener("click",()=>{snapshot();nodes.splice(i,1);const at=parent.siblings.indexOf(parent.node);if(nodes.length)parent.siblings.splice(at+1,0,node);else parent.siblings.splice(at,1,node);apply(flattenLayoutTree(tree));});
            row.append(indent,outdent);
            if(node.children){
                li.dataset.layerGroup=id;
                const toggle=document.createElement("button");toggle.type="button";toggle.dataset.layerToggle="";toggle.setAttribute("aria-label","Toggle children of "+name);toggle.addEventListener("click",()=>{const state=collapsedLayers[container.id];if(state.has(id))state.delete(id);else state.add(id);filterLayers(container);});row.append(toggle);
                const protectedGroup=layerContainsRequest(node);
                const width=document.createElement("select");
                width.setAttribute("aria-label","Width of "+name);width.dataset.layerAction=id+":width";
                width.replaceChildren(...Object.keys(layoutSpans).map(v=>new Option(v,v)));
                width.value=node.width;width.disabled=protectedGroup;
                for(const event of ["input","change"])width.addEventListener(event,e=>e.stopPropagation());
                width.addEventListener("change",()=>{
                    if(!width.isConnected||protectedGroup||!Object.hasOwn(layoutSpans,width.value)||width.value===node.width)return;
                    snapshot();node.width=width.value;apply(flattenLayoutTree(tree));
                });
                const dissolve=document.createElement("button");dissolve.type="button";dissolve.textContent="Ungroup";
                dissolve.setAttribute("aria-label","Dissolve "+name);dissolve.dataset.layerAction=id+":dissolve";dissolve.disabled=protectedGroup;
                dissolve.addEventListener("click",()=>{
                    if(!dissolve.isConnected||protectedGroup)return;
                    snapshot();nodes.splice(i,1,...node.children);apply(flattenLayoutTree(tree));message("Group dissolved; child order preserved");
                });
                row.append(width,dissolve);
                const keys=componentKeys(node);
                if(keys.every(k=>k.startsWith("component:")&&blocks[Number(k.slice(10))])){
                    const duplicate=document.createElement("button");duplicate.type="button";duplicate.textContent="Duplicate group";
                    duplicate.setAttribute("aria-label","Duplicate "+name);duplicate.dataset.layerAction=id+":duplicate";
                    duplicate.disabled=blocks.length+keys.length>maxAuthoredComponents;
                    duplicate.addEventListener("click",()=>{
                        if(!duplicate.isConnected||blocks!==(page?pageVisualBlocks:projectComponents)||blocks.length+keys.length>maxAuthoredComponents)return;
                        const copies=keys.map(k=>structuredClone(blocks[Number(k.slice(10))]));
                        const remap=new Map(keys.map((k,index)=>[k,"component:"+(blocks.length+index)]));
                        function clone(n){return n.children?{width:n.width,children:n.children.map(clone)}:{block:{...n.block,key:remap.get(n.block.key)}};}
                        const copy=clone(node);
                        snapshot();nodes.splice(i+1,0,copy);blocks.push(...copies);
                        if(page){pageVisualEpoch++;clearPageComponent();}
                        else{componentEditIndex=-1;renderProjectComponents();}
                        apply(flattenLayoutTree(tree));message("Component group duplicated");
                    });
                    row.append(duplicate);
                    const remove=document.createElement("button");remove.type="button";remove.textContent="Remove group and components";remove.setAttribute("aria-label","Remove components in "+name);remove.dataset.layerAction=id+":remove";
                    remove.addEventListener("click",()=>{
                        if(!remove.isConnected||blocks!==(page?pageVisualBlocks:projectComponents))return;
                        const indices=keys.map(k=>Number(k.slice(10))).sort((a,b)=>b-a);
                        if(indices.some(index=>!blocks[index]))return;
                        snapshot();let next=flattenLayoutTree(tree);
                        for(const index of indices){next=removeComponentFromLayout(next,index);blocks.splice(index,1);}
                        inspectorSelection[page?"page":"home"]=null;
                        if(page){pageVisualEpoch++;clearPageComponent();}else{componentEditIndex=-1;renderProjectComponents();}
                        apply(next);message("Component group removed; undo restores content and layout");
                    });row.append(remove);
                }
            }
            li.append(row);if(node.children)li.append(renderNodes(node.children,depth+1,{node,siblings:nodes}));list.append(li);
        });return list;
    }
    container.append(renderNodes(tree,0));filterLayers(container);
    if(oldFocus){const controls=Array.from(container.querySelectorAll("[data-layer-action]"));const exact=controls.find(b=>b.dataset.layerAction===oldFocus&&!b.disabled),other=controls.find(b=>b.dataset.layerAction.slice(0,b.dataset.layerAction.lastIndexOf(":"))===oldFocus.slice(0,oldFocus.lastIndexOf(":"))&&!b.disabled);(exact||other)?.focus({preventScroll:true});}
}
function deepGroupParent(state,parent,b,groupWidth){if(state.parent!==parent){state.parent=parent;state.groups=[];}const levels=b.nested||[];let common=0;for(const mode of levels){if(mode!=="continue")break;common++;}state.groups.length=common;let target=state.groups[common-1]||parent;for(const mode of levels.slice(common)){const div=document.createElement("div");div.className="canvas-map-group";div.setAttribute("role","group");div.setAttribute("aria-label","Layout group level "+(state.groups.length+3));div.style.gridColumn="span "+groupWidth(mode.slice(6));target.append(div);state.groups.push(div);target=div;}return target;}
function syncCanvas(render=true){const labels=canvasKeys();const externalKeys=keys=>Array.from(keys).filter(key=>!key.startsWith("component:")).sort().join("|");if(externalKeys(canvasState.map(b=>b.key))!==externalKeys(labels.keys()))clearCanvasHistory();canvasState=canvasState.filter(b=>labels.has(b.key));for(const key of labels.keys())if(!canvasState.some(b=>b.key===key))canvasState.push({key,span:"full"});let grouped=false,subgrouped=false,outer=null,inner=null;for(const b of canvasState){normalizeColumns(b);if(b.group==="continue"&&!grouped)b.group="start";if(b.group!=="continue"){subgrouped=false;inner=null;outer=b.group==="start"?b:null;}grouped=["start","continue"].includes(b.group);if(b.group!=="start")delete b.group_span;if(!grouped){delete b.subgroup;delete b.subgroup_span;}else{if(b.subgroup==="continue"&&!subgrouped)b.subgroup="start";if(b.subgroup!=="continue")inner=b.subgroup==="start"?b:null;subgrouped=["start","continue"].includes(b.subgroup);if(b.subgroup!=="start")delete b.subgroup_span;}if(b.key==="section:request"){if(outer)delete outer.group_span;if(inner)delete inner.subgroup_span;}}normalizeNested(canvasState);if(render)renderCanvas(labels);return labels;}
function canvasBrief(){syncCanvas(false);return el("canvas-enabled").checked?structuredClone(canvasState):null;}
function applyCanvas(plan){collapsedLayers["canvas-layers"].clear();el("canvas-layers-search").value="";inspectorSelection.home=null;clearCanvasHistory();el("canvas-enabled").checked=Array.isArray(plan);canvasState=Array.isArray(plan)?structuredClone(plan):[];syncCanvas();}
function renderCanvas(labels){const list=el("canvas-list"),opened=new Set(Array.from(list.querySelectorAll("li[data-key]")).filter(li=>li.querySelector("details")?.open).map(li=>li.dataset.key)),active=list.contains(document.activeElement)?document.activeElement.getAttribute("aria-label"):null;list.hidden=!el("canvas-enabled").checked;el("canvas-tools").hidden=list.hidden;list.replaceChildren();builderHistoryControls("home");if(list.hidden){renderBlockInspector("home");return;}const editor=siblingEditor(canvasState,rememberCanvas,next=>{canvasState=next;queuePreview();});canvasState.forEach((b,i)=>{const li=document.createElement("li");li.dataset.key=b.key;li.draggable=true;li.append(document.createTextNode(labels.get(b.key)+" "));const label=document.createElement("label"),select=document.createElement("select");label.append(document.createTextNode("Width: "),select);select.setAttribute("aria-label","Width for "+labels.get(b.key));select.replaceChildren(...["full","half","third","quarter"].map(s=>new Option(s,s)));select.value=b.span;select.disabled=b.key==="section:request";select.addEventListener("change",()=>{rememberCanvas();b.span=select.value;queuePreview();});li.append(label);const settings=document.createElement("details");settings.open=opened.has(b.key);const summary=document.createElement("summary");summary.textContent="Responsive and style properties";settings.append(summary);for(const [key,options] of Object.entries({tablet:["auto","full","half","third","quarter"],mobile:["auto","full","half"],column:columnOptions(b,"column"),tablet_column:columnOptions(b,"tablet_column"),mobile_column:columnOptions(b,"mobile_column"),offset:["none","small","medium","large","extra"],tablet_offset:["none","small","medium","large","extra"],mobile_offset:["none","small","medium","large","extra"],padding:["none","small","medium","large"],tablet_padding:["auto","none","small","medium","large"],mobile_padding:["auto","none","small","medium","large"],min_height:["auto","small","medium","large"],tablet_height:["inherit","auto","small","medium","large"],mobile_height:["inherit","auto","small","medium","large"],self_align:["start","center","end","stretch"],align:["start","center","end"],surface:["plain","panel","accent-line","outlined"],group:["none","start","continue"],group_span:["full","half","third","quarter"],subgroup:["none","start","continue"],subgroup_span:["full","half","third","quarter"]})){const lab=document.createElement("label"),sel=document.createElement("select");lab.append(document.createTextNode(key+" "),sel);sel.setAttribute("aria-label",key+" for "+labels.get(b.key));sel.replaceChildren(...options.map(v=>new Option(v,v)));sel.value=b[key]||options[0];sel.disabled=(b.key==="section:request"&&["tablet","mobile","group_span","subgroup_span","column","tablet_column","mobile_column"].includes(key))||(key==="group_span"&&b.group!=="start")||(key==="subgroup"&&!["start","continue"].includes(b.group))||(key==="subgroup_span"&&b.subgroup!=="start");sel.addEventListener("change",()=>{rememberCanvas();b[key]=sel.value;queuePreview();});settings.append(lab);}nestedControls(settings,b,labels.get(b.key),rememberCanvas,queuePreview);blockStyleActions(settings,b,labels.get(b.key),rememberCanvas,queuePreview);li.append(settings);for(const delta of [-1,1]){const button=document.createElement("button");button.type="button";button.textContent=delta===-1?"Move up":"Move down";button.setAttribute("aria-label","Layout "+button.textContent+" "+labels.get(b.key));button.disabled=!editor.allowed(b.key,delta);button.addEventListener("click",()=>editor.move(b.key,delta));li.append(button);}editor.attach(li,b.key);list.append(li);});el("canvas-undo").disabled=!canvasUndo.length;el("canvas-redo").disabled=!canvasRedo.length;renderCanvasBoard(labels);renderLayers(el("canvas-layers"),canvasState,labels,rememberCanvas,next=>{canvasState=next;queuePreview();},key=>{inspectBlock("home",key);const item=Array.from(list.children).find(li=>li.dataset.key===key);if(item){item.querySelector("details").open=true;item.querySelector("select:not(:disabled)")?.focus();item.scrollIntoView({block:"nearest"});}});if(active)Array.from(list.querySelectorAll("[aria-label]")).find(e=>e.getAttribute("aria-label")===active&&!e.disabled)?.focus({preventScroll:true});}
el("canvas-enabled").addEventListener("change",()=>{const previous=builderState("home");previous.enabled=!previous.enabled;canvasUndo.push(previous);if(canvasUndo.length>30)canvasUndo.shift();canvasRedo=[];syncCanvas();});

let analyzedPlan=null;
bind("intelligence-brief",async data=>{analyzedPlan=await api("/intelligence/plan",{text:data.text});el("intelligence-result").textContent=JSON.stringify(analyzedPlan,null,2);el("apply-plan").disabled=!analyzedPlan.blueprint;message(analyzedPlan.blueprint?"Plan ready for review":"Choose an explicit industry in the brief");});
el("intelligence-brief").addEventListener("input",()=>{analyzedPlan=null;el("apply-plan").disabled=true;el("intelligence-result").textContent="";});
el("apply-plan").addEventListener("click",()=>{if(!analyzedPlan?.blueprint)return;const plan=analyzedPlan,form=el("generator"),b=plan.blueprint;for(const [key,value] of Object.entries(plan.fields)){const field=form.elements.namedItem(key);if(field&&!field.value.trim()&&(Array.isArray(value)?value.length:value))field.value=Array.isArray(value)?value.join("\n"):value;}form.elements.namedItem("industry").value=b.industry;form.elements.namedItem("accent").value=b.accent;resetLibrarySearch("template");form.elements.namedItem("layout").value=b.layout;applyDesign(plan.design);setSections(b);setFragments({fragment_ids:b.components.map(c=>c.id)});queuePreview();message("Reviewed plan applied; existing nonempty business text preserved");});
el("logout").addEventListener("click",()=>{analyzedPlan=null;el("intelligence-brief").reset();el("intelligence-result").textContent="";el("apply-plan").disabled=true;});

el("pipfile-read").addEventListener("click",async()=>{try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);data.kind="pipfile";el("inventory-results").textContent=JSON.stringify(await api("/inventory/lockfile",data),null,2);}catch(err){message(err.message);}});

let siteMotion=null;
const siteModes=["exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion","shader-ripple","shader-mosaic","textured-cube","product-carousel-3d","obj-mesh-viewer","gltf-mesh-viewer"];
el("site-motion-mode").replaceChildren(...siteModes.map(x=>new Option(x,x)));
let localModel=null,modelEpoch=0;
function isModel(mode){return ["obj-mesh-viewer","gltf-mesh-viewer"].includes(mode);}
function modelFields(){const mode=el("site-motion-mode").value,model=isModel(mode);el("obj-model-fields").hidden=!model;el("obj-text-field").hidden=mode!=="obj-mesh-viewer";el("site-motion-assets").disabled=model;el("site-motion-assets").required=!model;el("obj-model-file").accept=mode==="obj-mesh-viewer"?".obj,text/plain":".gltf,.glb";el("model-file-status").textContent=localModel?"Local "+localModel.format+" geometry loaded":"";}
el("site-motion-mode").addEventListener("change",()=>{modelEpoch++;localModel=null;el("obj-model-rights").checked=false;modelFields();});
el("obj-model-file").addEventListener("change",async()=>{
 const input=el("obj-model-file"),file=input.files[0],session=token,epoch=++modelEpoch,mode=el("site-motion-mode").value;if(!file)return;
 localModel=null;el("obj-model-rights").checked=false;if(mode==="obj-mesh-viewer")el("obj-model-text").value="";modelFields();
 try{const format=file.name.toLowerCase().split(".").pop();if(file.size>5000||!(mode==="obj-mesh-viewer"?format==="obj":["gltf","glb"].includes(format)))throw Error("Choose a supported local model file up to 5000 bytes");
 const bytes=new Uint8Array(await file.arrayBuffer());if(!token||session!==token||epoch!==modelEpoch||input.files[0]!==file)return;
 if(format==="obj")el("obj-model-text").value=new TextDecoder("utf-8",{fatal:true}).decode(bytes);
 else localModel={format,model:btoa(String.fromCharCode(...bytes))};
 el("obj-model-rights").checked=false;modelFields();message("Model loaded; confirm rights and apply to validate");
 }catch(err){if(session===token&&epoch===modelEpoch)message(err.message);}finally{if(input.files[0]===file)input.value="";}
});
function applySiteMotion(config){modelEpoch++;localModel=null;siteMotion=config||null;const f=el("site-motion");f.reset();if(config){for(const key of ["title","mode","intensity","progress","duration"])f.elements.namedItem(key).value=config[key];for(const option of el("site-motion-assets").options)option.selected=config.asset_ids.includes(Number(option.value));if(isModel(config.mode)){if(config.mode==="obj-mesh-viewer")el("obj-model-text").value=config.obj;else localModel={format:config.format,model:config.model};el("obj-model-description").value=config.description;el("model-color").value=config.appearance?.color||"teal";el("model-light").value=config.appearance?.light||"front";el("model-ambient").value=config.appearance?.ambient??40;el("obj-model-rights").checked=config.authorized===true;}}modelFields();el("site-motion-status").textContent=config?"Project Canvas effect: "+config.mode:"No Canvas effect selected.";}
bind("site-motion",async data=>{
 if(isModel(data.mode)){const session=token,epoch=modelEpoch;if(data.mode==="gltf-mesh-viewer"&&!localModel)throw Error("Choose a local glTF or GLB file");if(!el("obj-model-rights").checked||!el("obj-model-description").value.trim())throw Error("Model rights and description required");const config={title:data.title,mode:data.mode,asset_ids:[],intensity:Number(data.intensity),progress:Number(data.progress),duration:Number(data.duration),...(data.mode==="obj-mesh-viewer"?{obj:el("obj-model-text").value}:localModel),description:el("obj-model-description").value,authorized:el("obj-model-rights").checked,appearance:{color:el("model-color").value,light:el("model-light").value,ambient:Number(el("model-ambient").value)}};await api("/motion/validate-model",config);if(session!==token||!token||epoch!==modelEpoch)return;applySiteMotion(config);queuePreview();message("Canvas effect applied");return;}
 const ids=Array.from(el("site-motion-assets").selectedOptions,o=>Number(o.value));if(!ids.length||ids.length>4||(["before-after-hero","3d-parallax","product-carousel-3d"].includes(data.mode)&&ids.length<2))throw Error("Choose 1–4 images; comparison, parallax and carousel require two");applySiteMotion({title:data.title,mode:data.mode,asset_ids:ids,intensity:Number(data.intensity),progress:Number(data.progress),duration:Number(data.duration)});queuePreview();message("Canvas effect applied");});
el("site-motion-remove").addEventListener("click",()=>{applySiteMotion(null);queuePreview();});
el("logout").addEventListener("click",()=>el("site-motion-assets").replaceChildren());

el("framework-export").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const target=el("framework-target").value,result=await api("/framework/export",{target,brief:brief()});const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:"application/zip"}));const a=document.createElement("a");a.href=url;a.download="forge-"+target+"-project.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);message("Framework source exported; install/build separately if desired");}catch(err){message(err.message);}});

function applicationMinor(s){return /^[0-9]{1,9}$/.test(s.trim())?Number(s):null;}
function applicationRates(){return el("application-rates").value.split("\n").filter(s=>s.trim()).map(line=>{const i=line.lastIndexOf("|");return {item:i<0?line.trim():line.slice(0,i).trim(),price_minor:i<0?null:applicationMinor(line.slice(i+1))};});}
function applicationCatalog(){return [...new Set(el("generator").elements.namedItem("items").value.split("\n").map(s=>s.trim()).filter(Boolean))];}
function applicationRatesEditable(rows){return rows.length<=20&&new Set(rows.map(r=>r.item)).size===rows.length&&rows.every(r=>r.item&&r.price_minor!==null&&r.price_minor<=100000000);}
function renderApplicationRates(reset=false){
 const rows=applicationRates(),catalog=applicationCatalog(),select=el("application-rate-item"),price=el("application-rate-price"),selected=reset?"":select.value;
 const names=[...new Set([...catalog,...rows.map(r=>r.item).filter(Boolean)])];
 const options=[["","Choose catalog item"],...names.map(item=>[item,item+(catalog.includes(item)?"":" (not in catalog)")])];
 if(JSON.stringify(Array.from(select.options,o=>[o.value,o.textContent]))!==JSON.stringify(options))select.replaceChildren(...options.map(([value,label])=>new Option(label,value)));
 select.value=names.includes(selected)?selected:"";
 const row=rows.find(r=>r.item===select.value);
 price.value=row?.price_minor??"";
 const valid=applicationRatesEditable(rows),active=el("application-enabled").checked;
 select.disabled=!active;price.disabled=!active||!catalog.includes(select.value);
 el("application-rate-apply").disabled=!active||!valid||!catalog.includes(select.value)||(!row&&rows.length>=20);
 el("application-rate-remove").disabled=!active||!valid||!row;
 el("application-rate-status").textContent=valid?rows.length+" of 20 rates configured.":"Correct malformed or duplicate rates in the text editor before using visual editing.";
 const list=el("application-rate-list");list.replaceChildren();
 for(const rate of rows){const li=document.createElement("li");li.textContent=rate.item+" · "+(rate.price_minor===null?"Invalid price":rate.price_minor+" minor units")+(catalog.includes(rate.item)?"":" · not in catalog");list.append(li);}
}
function editApplicationRate(remove){
 const rows=applicationRates(),item=el("application-rate-item").value,price=applicationMinor(el("application-rate-price").value),catalog=applicationCatalog(),index=rows.findIndex(r=>r.item===item);
 if(!el("application-enabled").checked||!applicationRatesEditable(rows)||!item){message("Select a valid catalog rate");return;}
 if(remove){if(index<0)return;rows.splice(index,1);}
 else{if(!catalog.includes(item)||price===null||price>100000000||(index<0&&rows.length>=20)){message("Choose a catalog item and a price from 0 to 100000000 minor units");return;}const row={item,price_minor:price};if(index<0)rows.push(row);else rows[index]=row;}
 el("application-rates").value=rows.map(r=>r.item+" | "+r.price_minor).join("\n");
 el("application-rates").dispatchEvent(new Event("input",{bubbles:true}));message(remove?"Catalog rate removed from draft":"Catalog rate applied to draft");
}
for(const event of ["input","change"]){for(const node of [el("application-rate-item"),el("application-rate-price")])node.addEventListener(event,e=>e.stopPropagation());}
el("application-rate-item").addEventListener("change",()=>renderApplicationRates());
el("application-rate-item").addEventListener("focus",()=>{const catalog=applicationCatalog(),rows=applicationRates(),names=[...new Set([...catalog,...rows.map(r=>r.item).filter(Boolean)])];if(JSON.stringify(Array.from(el("application-rate-item").options,o=>o.value).slice(1))!==JSON.stringify(names))renderApplicationRates();});
el("application-rate-apply").addEventListener("click",()=>editApplicationRate(false));
el("application-rate-remove").addEventListener("click",()=>editApplicationRate(true));
el("application-rates").addEventListener("input",()=>renderApplicationRates());
el("application-enabled").addEventListener("change",()=>renderApplicationRates());
el("generator").elements.namedItem("items").addEventListener("input",()=>renderApplicationRates());
renderApplicationRates(true);
function applicationEligibleItems(){return el("application-addon-items").value.split("\n").map(s=>s.trim()).filter(Boolean);}
function renderApplicationEligibility(){
 const rows=applicationRates(),catalog=applicationCatalog(),explicit=applicationEligibleItems(),names=[...new Set(rows.filter(r=>catalog.includes(r.item)&&r.price_minor!==null&&r.price_minor<=100000000).map(r=>r.item))];
 const valid=applicationRatesEditable(rows)&&names.length===rows.length&&new Set(explicit).size===explicit.length&&explicit.every(item=>names.includes(item));
 const enabled=el("application-enabled").checked&&!!(el("application-addon-label").value.trim()||el("application-addon-price").value);
 const list=el("application-eligible-list"),status=el("application-eligible-status"),all=el("application-eligible-all");
 all.disabled=!enabled||!names.length||!explicit.length;
 status.textContent=!valid?"Correct invalid rates or eligibility in the text editor.":!explicit.length?"All currently priced items are eligible; saving records the current set.":explicit.length+" explicitly eligible items.";
 list.replaceChildren();
 for(const item of names){
  const label=document.createElement("label"),check=document.createElement("input");
  check.type="checkbox";check.checked=!explicit.length||explicit.includes(item);
  check.disabled=!enabled||!valid||(check.checked&&(explicit.length||names.length)===1);
  label.append(check,document.createTextNode(" Eligible add-on item: "+item));list.append(label);
  check.addEventListener("change",()=>{
   const chosen=new Set(explicit.length?explicit:names);
   if(check.checked)chosen.add(item);else chosen.delete(item);
   if(!chosen.size){check.checked=true;return;}
   el("application-addon-items").value=names.filter(name=>chosen.has(name)).join("\n");
   el("application-addon-items").dispatchEvent(new Event("input",{bubbles:true}));
   const next=Array.from(list.querySelectorAll("input"))[names.indexOf(item)];if(next&&!next.disabled)next.focus();
  });
 }
}
for(const event of ["input","change"])el("application-eligible-list").addEventListener(event,e=>e.stopPropagation());
el("application-eligible-all").addEventListener("click",()=>{el("application-addon-items").value="";el("application-addon-items").dispatchEvent(new Event("input",{bubbles:true}));});
for(const id of ["application-rates","application-addon-items","application-addon-label","application-addon-price","application-enabled"]){el(id).addEventListener("input",renderApplicationEligibility);el(id).addEventListener("change",renderApplicationEligibility);}
el("generator").elements.namedItem("items").addEventListener("input",renderApplicationEligibility);
renderApplicationEligibility();
function applicationTiers(){return el("application-tiers").value.split("\n").filter(line=>line.trim()).map(line=>{const last=line.lastIndexOf("|"),prior=last<0?-1:line.lastIndexOf("|",last-1);return {item:prior<0?line.trim():line.slice(0,prior).trim(),minimum_quantity:prior<0?null:applicationMinor(line.slice(prior+1,last)),price_minor:prior<0?null:applicationMinor(line.slice(last+1))};});}
function applicationTierRowsEditable(rows){
 const keys=new Set();
 return rows.length<=60&&rows.every(row=>{const key=JSON.stringify([row.item,row.minimum_quantity]);if(!row.item||row.minimum_quantity===null||row.minimum_quantity<2||row.minimum_quantity>100||row.price_minor===null||row.price_minor>100000000||keys.has(key))return false;keys.add(key);return true;});
}
function applicationTierNames(){
 const rates=applicationRates(),catalog=applicationCatalog();
 return applicationRatesEditable(rates)?rates.filter(row=>catalog.includes(row.item)).map(row=>row.item):[];
}
function renderApplicationTiers(reset=false,loadPrice=false){
 const rows=applicationTiers(),names=applicationTierNames(),select=el("application-tier-item"),minimum=el("application-tier-min"),price=el("application-tier-price"),active=el("application-enabled").checked,valid=applicationTierRowsEditable(rows),max=applicationMinor(el("application-max").value);
 const selected=reset?"":select.value,options=[["","Choose priced item"],...names.map(item=>[item,item])];
 if(JSON.stringify(Array.from(select.options,o=>[o.value,o.textContent]))!==JSON.stringify(options))select.replaceChildren(...options.map(([value,label])=>new Option(label,value)));
 select.value=names.includes(selected)?selected:"";
 if(reset){minimum.value="2";price.value="";}
 if(loadPrice){const row=rows.find(t=>t.item===select.value&&t.minimum_quantity===applicationMinor(minimum.value));price.value=row?.price_minor??"";}
 const editable=active&&valid&&names.includes(select.value)&&max!==null&&max>=2&&max<=100;
 select.disabled=!active||!names.length;minimum.disabled=!editable;price.disabled=!editable;el("application-tier-apply").disabled=!editable;
 const list=el("application-tier-list");list.replaceChildren();
 el("application-tier-status").textContent=!valid?"Correct malformed or duplicate tiers in the text editor.":rows.length+" of 60 tiers configured; maximum five per item.";
 rows.forEach((row,i)=>{
  const li=document.createElement("li"),description=document.createElement("span"),edit=document.createElement("button"),remove=document.createElement("button");
  const current=names.includes(row.item)&&max!==null&&row.minimum_quantity<=max;
  description.textContent=row.item+" · "+row.minimum_quantity+"+ units · "+row.price_minor+" minor units"+(current?"":" · outside current pricing settings");
  edit.type=remove.type="button";edit.textContent="Edit tier";remove.textContent="Remove tier";
  edit.setAttribute("aria-label","Edit tier "+row.item+" "+row.minimum_quantity);remove.setAttribute("aria-label","Remove tier "+row.item+" "+row.minimum_quantity);
  edit.disabled=!active||!valid||!current;remove.disabled=!active||!valid;
  edit.addEventListener("click",()=>{select.value=row.item;minimum.value=String(row.minimum_quantity);renderApplicationTiers(false,true);price.focus();});
  remove.addEventListener("click",()=>{const latest=applicationTiers();if(!applicationTierRowsEditable(latest)||JSON.stringify(latest[i])!==JSON.stringify(row))return;latest.splice(i,1);writeApplicationTiers(latest);message("Quantity tier removed from draft");});
  li.append(description,document.createTextNode(" "),edit,document.createTextNode(" "),remove);list.append(li);
 });
}
function writeApplicationTiers(rows){
 el("application-tiers").value=rows.map(row=>row.item+" | "+row.minimum_quantity+" | "+row.price_minor).join("\n");
 el("application-tiers").dispatchEvent(new Event("input",{bubbles:true}));
}
el("application-tier-apply").addEventListener("click",()=>{
 const rows=applicationTiers(),item=el("application-tier-item").value,minimum=applicationMinor(el("application-tier-min").value),price=applicationMinor(el("application-tier-price").value),max=applicationMinor(el("application-max").value);
 if(!el("application-enabled").checked||!applicationTierRowsEditable(rows)||!applicationTierNames().includes(item)||minimum===null||minimum<2||max===null||max>100||minimum>max||price===null||price>100000000){message("Choose a priced item, valid quantity threshold and unit price");return;}
 const index=rows.findIndex(row=>row.item===item&&row.minimum_quantity===minimum);
 if(index<0&&(rows.length>=60||rows.filter(row=>row.item===item).length>=5)){message("Quantity tier limit reached");return;}
 const row={item,minimum_quantity:minimum,price_minor:price};if(index<0)rows.push(row);else rows[index]=row;
 writeApplicationTiers(rows);message("Quantity tier applied to draft");
});
for(const event of ["input","change"])el("application-tier-editor").addEventListener(event,e=>e.stopPropagation());
el("application-tier-item").addEventListener("change",()=>renderApplicationTiers(false,true));
el("application-tier-min").addEventListener("change",()=>{const row=applicationTiers().find(t=>t.item===el("application-tier-item").value&&t.minimum_quantity===applicationMinor(el("application-tier-min").value));if(row)el("application-tier-price").value=row.price_minor;});
for(const id of ["application-tiers","application-rates","application-max","application-enabled"]){el(id).addEventListener("input",()=>renderApplicationTiers());el(id).addEventListener("change",()=>renderApplicationTiers());}
el("generator").elements.namedItem("items").addEventListener("input",()=>renderApplicationTiers());
renderApplicationTiers(true);
function applicationExtraAddons(){const raw=el("application-extra-addons").value.trim();if(!raw)return [];try{return JSON.parse(raw);}catch{return null;}}
function extraAddonId(value){return typeof value==="string"&&/^[a-z][a-z0-9-]{0,31}$/.test(value);}
function extraAddonEditable(rows){
 return Array.isArray(rows)&&rows.length<=3&&rows.every(row=>row&&typeof row==="object"&&!Array.isArray(row)&&extraAddonId(row.id)&&Object.keys(row).every(key=>["id","label","price_minor","billing","minimum_quantity","eligible_items"].includes(key)))&&new Set(rows.map(row=>row.id)).size===rows.length;
}
function resetExtraAddonEditor(){
 el("application-extra-id").value="";el("application-extra-label").value="";el("application-extra-price").value="";el("application-extra-billing").value="fixed";el("application-extra-min").value="1";el("application-extra-items").value="";
}
function extraAddonDraft(){
 const items=el("application-extra-items").value.split("\n").map(s=>s.trim()).filter(Boolean);
 const row={id:el("application-extra-id").value.trim(),label:el("application-extra-label").value.trim(),price_minor:applicationMinor(el("application-extra-price").value),billing:el("application-extra-billing").value,minimum_quantity:applicationMinor(el("application-extra-min").value)};
 if(items.length)row.eligible_items=items;
 return row;
}
function writeExtraAddons(rows){
 el("application-extra-addons").value=rows.length?JSON.stringify(rows,null,2):"";
 el("application-extra-addons").dispatchEvent(new Event("input",{bubbles:true}));
}
function renderExtraAddons(reset=false){
 if(reset)resetExtraAddonEditor();
 const rows=applicationExtraAddons(),valid=extraAddonEditable(rows),active=el("application-enabled").checked,list=el("application-extra-list");
 el("application-extra-apply").disabled=!active||!valid;
 el("application-extra-status").textContent=valid?rows.length+" of 3 additional options configured.":"Correct malformed JSON, unsupported fields or duplicate option IDs before visual editing.";
 list.replaceChildren();
 if(!valid)return;
 for(const row of rows){
  const li=document.createElement("li"),summary=document.createElement("span"),edit=document.createElement("button"),remove=document.createElement("button");
  summary.textContent=row.id+" · "+(typeof row.label==="string"?row.label:"Invalid label")+" · "+(Number.isInteger(row.price_minor)?row.price_minor+" minor units":"Invalid price")+" · "+(row.billing||"fixed");
  edit.type=remove.type="button";edit.textContent="Edit option";remove.textContent="Remove option";edit.setAttribute("aria-label","Edit additional option "+row.id);remove.setAttribute("aria-label","Remove additional option "+row.id);edit.disabled=remove.disabled=!active;
  edit.addEventListener("click",()=>{el("application-extra-id").value=row.id;el("application-extra-label").value=typeof row.label==="string"?row.label:"";el("application-extra-price").value=Number.isInteger(row.price_minor)?row.price_minor:"";el("application-extra-billing").value=row.billing==="per-unit"?"per-unit":"fixed";el("application-extra-min").value=Number.isInteger(row.minimum_quantity)?row.minimum_quantity:1;el("application-extra-items").value=Array.isArray(row.eligible_items)?row.eligible_items.filter(item=>typeof item==="string").join("\n"):"";el("application-extra-label").focus();});
  remove.addEventListener("click",()=>{const latest=applicationExtraAddons();if(!el("application-enabled").checked||!extraAddonEditable(latest))return;writeExtraAddons(latest.filter(option=>option.id!==row.id));if(el("application-extra-id").value===row.id)resetExtraAddonEditor();message("Additional option removed from draft");});
  li.append(summary,document.createTextNode(" "),edit,document.createTextNode(" "),remove);list.append(li);
 }
}
el("application-extra-apply").addEventListener("click",()=>{
 const rows=applicationExtraAddons(),row=extraAddonDraft(),names=applicationTierNames(),max=applicationMinor(el("application-max").value),eligible=row.eligible_items||names;
 if(!el("application-enabled").checked||!extraAddonEditable(rows)||!extraAddonId(row.id)||!row.label||row.label.length>100||row.price_minor===null||row.price_minor>100000000||!["fixed","per-unit"].includes(row.billing)||row.minimum_quantity===null||row.minimum_quantity<1||max===null||max>100||row.minimum_quantity>max||!eligible.length||eligible.length>20||new Set(eligible).size!==eligible.length||eligible.some(item=>!names.includes(item))){message("Check option ID, label, price, minimum quantity and priced eligible items");return;}
 const index=rows.findIndex(option=>option.id===row.id);
 if(index<0&&rows.length>=3){message("Additional option limit reached");return;}
 if(index<0)rows.push(row);else rows[index]=row;
 writeExtraAddons(rows);message("Additional option applied to draft");
});
el("application-extra-new").addEventListener("click",()=>{resetExtraAddonEditor();el("application-extra-id").focus();});
for(const event of ["input","change"])el("application-extra-editor").addEventListener(event,e=>e.stopPropagation());
for(const id of ["application-extra-addons","application-enabled"]){el(id).addEventListener("input",()=>renderExtraAddons());el(id).addEventListener("change",()=>renderExtraAddons());}
renderExtraAddons(true);
function applicationBrief(){if(!el("application-enabled").checked)return null;const minor=applicationMinor;const rates=applicationRates();const label=el("application-addon-label").value.trim(),price=el("application-addon-price").value;return {version:1,kind:"quantity-estimate",title:el("application-title").value,currency:el("application-currency").value,max_quantity:Number(el("application-max").value),rates,tiers:applicationTiers(),extra_addons:applicationExtraAddons(),addon:label||price?{label,price_minor:minor(price),billing:el("application-addon-billing").value,minimum_quantity:Number(el("application-addon-min").value),eligible_items:el("application-addon-items").value.split("\n").map(s=>s.trim()).filter(Boolean).length?el("application-addon-items").value.split("\n").map(s=>s.trim()).filter(Boolean):rates.map(r=>r.item)}:null};}
let applicationTestGeneration=0;
function clearApplicationTest(reset=false){
 applicationTestGeneration++;
 el("application-test-result").textContent="";
 el("application-boundary-result").replaceChildren();el("application-scenario-result").replaceChildren();
 if(reset){loadedScenarioSuite=null;el("application-suite-name").value="";suiteControls();el("application-scenarios").value="";resetCaseEditor();renderScenarioCases();el("application-test-item").value="";el("application-test-quantity").value="1";el("application-test-addon").checked=false;el("application-test-extra").value="";}
}
for(const event of ["input","change"]){
 el("generator").addEventListener(event,()=>clearApplicationTest());
 el("application-test").addEventListener(event,e=>{e.stopPropagation();clearApplicationTest();});
}
function applicationTestPayload(){
 const values={item:el("application-test-item").value.trim(),quantity:el("application-test-quantity").value.trim()};
 if(el("application-test-addon").checked)values.addon="yes";
 for(const id of el("application-test-extra").value.split("\n").map(s=>s.trim()).filter(Boolean))values["addon-"+id]="yes";
 return {application:applicationBrief(),items:el("generator").elements.namedItem("items").value.split("\n").map(s=>s.trim()).filter(Boolean),values};
}
el("application-test-run").addEventListener("click",async()=>{
 const generation=++applicationTestGeneration,session=token,project=currentProject,payload=applicationTestPayload(),snapshot=JSON.stringify(payload),output=el("application-test-result");
 const current=()=>generation===applicationTestGeneration&&session===token&&project===currentProject&&snapshot===JSON.stringify(applicationTestPayload());
 if(!payload.application){output.textContent="Enable estimate application first.";return;}
 output.textContent="Calculating test estimate…";
 try{
  const result=await api("/application/test",payload);
  if(current()){
   const money=amount=>result.currency+" "+Math.floor(amount/100)+"."+String(amount%100).padStart(2,"0");
   output.textContent="Estimated total: "+money(result.total_minor)+" · Items subtotal: "+money(result.subtotal_minor)+" · Add-on: "+money(result.addon_minor);
  }
 }catch(err){if(current())output.textContent="Test rejected. Check rates, quantity and add-on eligibility ("+err.message+").";}
});
el("application-boundary-run").addEventListener("click",async()=>{
 const generation=++applicationTestGeneration,session=token,project=currentProject,output=el("application-boundary-result");
 output.replaceChildren();
 try{
  const {application,items}=applicationTestPayload(),payload={application,items};
  if(!application){output.textContent="Enable estimate application first.";return;}
  const snapshot=JSON.stringify(payload);
  const result=await api("/application/boundaries",payload);
  const latest=applicationTestPayload();
  if(generation!==applicationTestGeneration||session!==token||project!==currentProject||snapshot!==JSON.stringify({application:latest.application,items:latest.items}))return;
  const caption=document.createElement("p");caption.textContent=result.cases.length+" boundary examples · "+result.scope;output.append(caption);
  const table=document.createElement("table"),head=document.createElement("thead"),tr=document.createElement("tr"),body=document.createElement("tbody");
  for(const title of ["Item","Quantity","Unit price","Base total","Eligible add-ons","With all eligible add-ons"]){const th=document.createElement("th");th.scope="col";th.textContent=title;tr.append(th);}head.append(tr);table.append(head,body);
  const money=amount=>result.currency+" "+Math.floor(amount/100)+"."+String(amount%100).padStart(2,"0");
  for(const row of result.cases){const line=document.createElement("tr");for(const value of [row.item,row.quantity,money(row.unit_minor),money(row.base_minor),row.eligible_addons.join(", ")||"None",money(row.all_eligible_minor)]){const td=document.createElement("td");td.textContent=value;line.append(td);}body.append(line);}output.append(table);
 }catch(err){if(generation===applicationTestGeneration&&session===token&&project===currentProject)output.textContent="Boundary report rejected. Check application settings ("+err.message+").";}
});
el("application-scenario-run").addEventListener("click",async()=>{
 const generation=++applicationTestGeneration,session=token,project=currentProject,output=el("application-scenario-result");
 output.replaceChildren();
 try{
  const {application,items}=applicationTestPayload(),raw=el("application-scenarios").value,payload={application,items,cases:JSON.parse(raw)};
  if(loadedScenarioSuite&&loadedScenarioSuite.currency!==application?.currency)throw Error("Match the loaded suite currency before running tests");
  const snapshot=JSON.stringify(payload);
  const result=await api("/application/scenarios",payload);
  const latest=applicationTestPayload();
  if(generation!==applicationTestGeneration||session!==token||project!==currentProject||raw!==el("application-scenarios").value||snapshot!==JSON.stringify({application:latest.application,items:latest.items,cases:payload.cases}))return;
  const summary=document.createElement("p");summary.textContent=result.passed+" of "+result.total+" authored tests passed. "+result.scope;output.append(summary);
  const table=document.createElement("table"),head=document.createElement("thead"),tr=document.createElement("tr"),body=document.createElement("tbody");
  for(const label of ["Case","Expected","Actual","Result"]){const th=document.createElement("th");th.scope="col";th.textContent=label;tr.append(th);}head.append(tr);table.append(head,body);
  const money=value=>value===null?"Rejected":result.currency+" "+Math.floor(value/100)+"."+String(value%100).padStart(2,"0");
  for(const row of result.cases){const line=document.createElement("tr");for(const value of [row.name,money(row.expected_total_minor),money(row.actual_total_minor),row.passed?"Pass":"Fail"]){const td=document.createElement("td");td.textContent=value;line.append(td);}body.append(line);}output.append(table);
 }catch(err){if(generation===applicationTestGeneration&&session===token&&project===currentProject)output.textContent="Tests not run. Check JSON and application settings ("+err.message+").";}
});
let scenarioSuites=[],loadedScenarioSuite=null,suiteEpoch=0,suiteBusy=false;
function selectedScenarioSuite(){return scenarioSuites.find(row=>String(row.id)===el("application-suite-select").value);}
function suiteControls(){
 const row=selectedScenarioSuite(),loaded=loadedScenarioSuite;
 el("application-suite-load").disabled=suiteBusy||!row;
 el("application-suite-update").disabled=suiteBusy||!row||!loaded||row.id!==loaded.id||row.revision!==loaded.revision;
 el("application-suite-remove").disabled=suiteBusy||!row||!el("application-suite-confirm").checked;
 el("application-suite-save").disabled=suiteBusy;
 el("application-suite-refresh").disabled=suiteBusy;
 el("application-suite-history-run").disabled=suiteBusy||!row;
}
async function refreshScenarioSuites(preferred=null){
 const session=token,epoch=++suiteEpoch,select=el("application-suite-select"),selected=preferred===null?select.value:String(preferred);
 const rows=await api("/application/suites");
 if(!session||session!==token||epoch!==suiteEpoch)return;
 scenarioSuites=rows;el("application-suite-history-result").textContent="";select.replaceChildren(new Option("Choose a suite",""),...rows.map(row=>new Option(row.name+" · "+row.currency+" · r"+row.revision,String(row.id))));
 select.value=rows.some(row=>String(row.id)===selected)?selected:"";
 suiteControls();
}
async function suiteAction(action){
 if(suiteBusy||!token)return;
 const session=token,row=selectedScenarioSuite(),project=currentProject,raw=el("application-scenarios").value,currency=el("application-currency").value;
 const status=el("application-suite-status");
 suiteBusy=true;suiteControls();
 try{
  if(action==="load"){
   if(!row)throw Error("Choose a saved suite");
   if(row.currency!==currency)throw Error("Match the saved suite currency before loading");
   const saved=await api("/application/suites/read",{suite_id:row.id});
   if(session!==token||project!==currentProject||raw!==el("application-scenarios").value||currency!==el("application-currency").value||row!==selectedScenarioSuite())return;
   if(saved.currency!==currency)throw Error("Match the saved suite currency before loading");
   el("application-scenarios").value=JSON.stringify(saved.cases,null,2);resetCaseEditor();renderScenarioCases();el("application-suite-name").value=saved.name;
   loadedScenarioSuite=saved;clearApplicationTest();status.textContent="Private test suite loaded.";
  }else if(action==="remove"){
   if(!row||!el("application-suite-confirm").checked)throw Error("Confirm suite removal");
   await api("/application/suites/remove",{suite_id:row.id,revision:row.revision});
   if(session!==token)return;
   if(loadedScenarioSuite?.id===row.id)loadedScenarioSuite=null;
   el("application-suite-confirm").checked=false;await refreshScenarioSuites();status.textContent="Suite removed; current tests retained.";
  }else{
   const name=el("application-suite-name").value.trim(),payload={name,currency,cases:JSON.parse(raw)};
   if(action==="update"){
    if(!row||!loadedScenarioSuite||row.id!==loadedScenarioSuite.id||row.revision!==loadedScenarioSuite.revision)throw Error("Load current suite revision first");
    if(loadedScenarioSuite.currency!==currency)throw Error("Save as a new suite when changing currency");
    Object.assign(payload,{suite_id:row.id,revision:row.revision});
   }
   const saved=await api("/application/suites/save",payload);
   if(session!==token)return;
   if(project===currentProject&&raw===el("application-scenarios").value&&currency===el("application-currency").value)loadedScenarioSuite={...saved,currency};
   await refreshScenarioSuites(saved.id);if(session===token)status.textContent="Private test suite saved.";
  }
 }catch(err){if(session===token)status.textContent=err.message;}
 finally{suiteBusy=false;suiteControls();}
}
for(const action of ["load","save","update","remove"])el("application-suite-"+action).addEventListener("click",()=>suiteAction(action));
el("application-suite-refresh").addEventListener("click",()=>refreshScenarioSuites().catch(err=>message(err.message)));
el("application-suite-select").addEventListener("change",()=>{el("application-suite-confirm").checked=false;el("application-suite-history-result").textContent="";suiteControls();});
el("application-suite-history-run").addEventListener("click",async()=>{
 const row=selectedScenarioSuite(),project=currentProject,revision=Number(el("revision-history").value),session=token,epoch=historyEpoch,output=el("application-suite-history-result");
 if(suiteBusy||!row)return;
 if(!project||!revision){output.textContent="Save a project and select a saved revision first.";return;}
 const unchanged=()=>session===token&&project===currentProject&&epoch===historyEpoch&&revision===Number(el("revision-history").value)&&row===selectedScenarioSuite();
 suiteBusy=true;suiteControls();output.textContent="Testing saved revision…";
 try{
  const report=await api("/projects/history/application-tests",{project_id:project.id,project_revision:revision,suite_id:row.id,suite_revision:row.revision});
  if(!unchanged())return;
  const money=value=>value===null?"Rejected":report.currency+" "+Math.floor(value/100)+"."+String(value%100).padStart(2,"0");
  output.textContent="Saved project revision "+report.project_revision+" · "+report.suite_name+" r"+report.suite_revision+"\n"+report.passed+" of "+report.total+" authored tests passed.\n"+report.cases.map(c=>c.name+": "+(c.passed?"Pass":"Fail")+" · expected "+money(c.expected_total_minor)+" · actual "+money(c.actual_total_minor)).join("\n");
 }catch(err){if(unchanged())output.textContent="Saved tests not run. Check revision and suite currency. ("+err.message+")";}
 finally{suiteBusy=false;suiteControls();}
});
el("application-suite-confirm").addEventListener("change",suiteControls);
for(const event of ["input","change"])el("application-suite-controls").addEventListener(event,e=>e.stopPropagation());
el("logout").addEventListener("click",()=>{suiteEpoch++;scenarioSuites=[];loadedScenarioSuite=null;el("application-suite-select").replaceChildren(new Option("Choose a suite",""));el("application-suite-name").value="";el("application-suite-status").textContent="";el("application-suite-history-result").textContent="";el("application-suite-confirm").checked=false;suiteControls();});
suiteControls();
let scenarioCaseIndex=-1,scenarioCaseSource="";
function readScenarioCases(){
 const raw=el("application-scenarios").value.trim(),cases=raw?JSON.parse(raw):[];
 if(!Array.isArray(cases)||cases.length>30||cases.some(c=>!c||typeof c.name!=="string"||!c.values||typeof c.values!=="object"||Array.isArray(c.values)||!(c.expected_total_minor===null||Number.isSafeInteger(c.expected_total_minor))))throw Error("Correct the advanced case JSON first");
 return cases;
}
function resetCaseEditor(){
 scenarioCaseIndex=-1;scenarioCaseSource="";
 for(const id of ["name","item","extra","total"])el("scenario-case-"+id).value="";
 el("scenario-case-quantity").value="1";el("scenario-case-addon").checked=false;el("scenario-case-reject").checked=false;el("scenario-case-total").disabled=false;
 el("scenario-case-apply").textContent="Add test case";el("scenario-case-status").textContent="";
}
function renderScenarioCases(){
 const list=el("scenario-case-list"),apply=el("scenario-case-apply");list.replaceChildren();
 try{
  const cases=readScenarioCases();apply.disabled=scenarioCaseIndex<0&&cases.length>=30;
  cases.forEach((c,i)=>{
   const li=document.createElement("li");li.textContent=c.name+" · "+(c.expected_total_minor===null?"expect rejection":c.expected_total_minor+" minor units")+" ";
   const edit=document.createElement("button"),remove=document.createElement("button");edit.type=remove.type="button";edit.textContent="Edit";remove.textContent="Remove";
   edit.setAttribute("aria-label","Edit test case "+(i+1));remove.setAttribute("aria-label","Remove test case "+(i+1));
   edit.addEventListener("click",()=>{
    const v=c.values,keys=Object.keys(v),supported=keys.every(k=>k==="item"||k==="quantity"||k==="addon"||/^addon-[a-z][a-z0-9-]{0,31}$/.test(k))&&keys.every(k=>typeof v[k]==="string"&&(!k.startsWith("addon")||v[k]==="yes"));
    if(!supported||!Object.hasOwn(v,"item")||!Object.hasOwn(v,"quantity")){el("scenario-case-status").textContent="Use advanced JSON to preserve this rejection test.";return;}
    scenarioCaseIndex=i;scenarioCaseSource=el("application-scenarios").value;el("scenario-case-name").value=c.name;el("scenario-case-item").value=v.item;el("scenario-case-quantity").value=v.quantity;el("scenario-case-addon").checked=v.addon==="yes";el("scenario-case-extra").value=keys.filter(k=>k.startsWith("addon-")).map(k=>k.slice(6)).join("\n");el("scenario-case-reject").checked=c.expected_total_minor===null;el("scenario-case-total").value=c.expected_total_minor??"";el("scenario-case-total").disabled=c.expected_total_minor===null;apply.textContent="Update test case";apply.disabled=false;
   });
   remove.addEventListener("click",()=>{cases.splice(i,1);writeScenarioCases(cases);});
   li.append(edit,remove);list.append(li);
  });
 }catch(err){apply.disabled=true;el("scenario-case-status").textContent=err.message;}
}
function writeScenarioCases(cases){el("application-scenarios").value=JSON.stringify(cases,null,2);resetCaseEditor();clearApplicationTest();renderScenarioCases();}
el("scenario-case-apply").addEventListener("click",()=>{
 try{
  const cases=readScenarioCases(),name=el("scenario-case-name").value.trim(),values={item:el("scenario-case-item").value,quantity:el("scenario-case-quantity").value};
  if(!name)throw Error("Enter a case name");
  if(scenarioCaseIndex>=0&&scenarioCaseSource!==el("application-scenarios").value)throw Error("Cases changed; select the case again");
  if(cases.some((c,i)=>i!==scenarioCaseIndex&&c.name.trim()===name))throw Error("Choose a unique case name");
  if(el("scenario-case-addon").checked)values.addon="yes";
  const extras=el("scenario-case-extra").value.split("\n").map(x=>x.trim()).filter(Boolean);
  if(extras.length>3||new Set(extras).size!==extras.length||extras.some(id=>!/^[a-z][a-z0-9-]{0,31}$/.test(id)))throw Error("Enter up to three unique valid add-on IDs");
  for(const id of extras)values["addon-"+id]="yes";
  const raw=el("scenario-case-total").value,total=el("scenario-case-reject").checked?null:Number(raw);
  if(total!==null&&(!raw||!Number.isSafeInteger(total)||total<0||total>50000000000))throw Error("Enter an expected total in minor units");
  const item={name,values,expected_total_minor:total};
  if(scenarioCaseIndex>=0)cases[scenarioCaseIndex]=item;else{if(cases.length>=30)throw Error("Maximum 30 cases");cases.push(item);}
  writeScenarioCases(cases);
 }catch(err){el("scenario-case-status").textContent=err.message;}
});
el("scenario-case-reset").addEventListener("click",()=>{resetCaseEditor();renderScenarioCases();});
el("scenario-case-reject").addEventListener("change",()=>{el("scenario-case-total").disabled=el("scenario-case-reject").checked;});
el("application-scenarios").addEventListener("input",()=>{resetCaseEditor();renderScenarioCases();});
for(const event of ["input","change"])el("application-case-editor").addEventListener(event,e=>e.stopPropagation());
renderScenarioCases();
const applicationHistoryFields=["application-enabled","application-title","application-currency","application-max","application-rates","application-tiers","application-addon-label","application-addon-price","application-addon-billing","application-addon-min","application-addon-items","application-extra-addons"];
let applicationUndo=[],applicationRedo=[],applicationLast=null,applicationHistoryEpoch=0;
function applicationDraftSnapshot(){
 return Object.fromEntries(applicationHistoryFields.map(id=>[id,id==="application-enabled"?el(id).checked:el(id).value]));
}
function applicationHistoryControls(){
 el("application-undo").disabled=!applicationUndo.length;
 el("application-redo").disabled=!applicationRedo.length;
 el("application-history-status").textContent=applicationUndo.length+" undo · "+applicationRedo.length+" redo (application draft only)";
}
function resetApplicationHistory(){
 applicationUndo=[];applicationRedo=[];applicationLast=applicationDraftSnapshot();applicationHistoryEpoch++;applicationHistoryControls();
}
function recordApplicationHistory(){
 const next=applicationDraftSnapshot();
 if(applicationLast&&JSON.stringify(next)!==JSON.stringify(applicationLast)){
  applicationUndo.push(applicationLast);if(applicationUndo.length>30)applicationUndo.shift();applicationRedo=[];applicationHistoryEpoch++;
 }
 applicationLast=next;applicationHistoryControls();
}
function moveApplicationHistory(redo){
 const source=redo?applicationRedo:applicationUndo,target=redo?applicationUndo:applicationRedo;
 if(!source.length)return;
 target.push(applicationDraftSnapshot());if(target.length>30)target.shift();
 const snapshot=source.pop();
 for(const id of applicationHistoryFields){if(id==="application-enabled")el(id).checked=snapshot[id];else el(id).value=snapshot[id];}
 applicationLast=applicationDraftSnapshot();applicationHistoryEpoch++;
 renderApplicationRates(true);renderApplicationEligibility();renderApplicationTiers(true);renderExtraAddons(true);
 clearApplicationTest();applicationHistoryControls();queuePreview();message(redo?"Application edit redone":"Application edit undone");
}
for(const id of applicationHistoryFields)for(const event of ["input","change"])el(id).addEventListener(event,recordApplicationHistory);
el("application-undo").addEventListener("click",()=>moveApplicationHistory(false));
el("application-redo").addEventListener("click",()=>moveApplicationHistory(true));
resetApplicationHistory();
function applyApplication(config,retainHistory=false){if(retainHistory)clearApplicationTest();else{loadedApplicationPreset=null;el("application-preset-name").value="";applicationPresetControls();clearApplicationTest(true);}el("application-enabled").checked=!!config;el("application-title").value=config?.title||"Estimate your cost";el("application-currency").value=config?.currency||"PHP";el("application-max").value=config?.max_quantity??10;el("application-rates").value=(config?.rates||[]).map(r=>r.item+" | "+r.price_minor).join("\n");el("application-tiers").value=(config?.tiers||[]).map(t=>t.item+" | "+t.minimum_quantity+" | "+t.price_minor).join("\n");el("application-extra-addons").value=config?.extra_addons?.length?JSON.stringify(config.extra_addons,null,2):"";el("application-addon-label").value=config?.addon?.label||"";el("application-addon-price").value=config?.addon?.price_minor??"";el("application-addon-billing").value=config?.addon?.billing||"fixed";el("application-addon-min").value=config?.addon?.minimum_quantity??1;el("application-addon-items").value=(config?.addon?.eligible_items||[]).join("\n");renderApplicationRates(true);renderApplicationEligibility();renderApplicationTiers(true);renderExtraAddons(true);if(retainHistory)recordApplicationHistory();else resetApplicationHistory();}
el("application-check").addEventListener("click",async()=>{const session=token,project=currentProject,epoch=applicationHistoryEpoch,config=applicationBrief(),items=el("generator").elements.namedItem("items").value.split("\n").map(s=>s.trim()).filter(Boolean),snapshot=JSON.stringify({application:config,items});const unchanged=()=>token===session&&currentProject===project&&epoch===applicationHistoryEpoch&&snapshot===JSON.stringify({application:applicationBrief(),items:el("generator").elements.namedItem("items").value.split("\n").map(s=>s.trim()).filter(Boolean)});try{if(!config)throw Error("Enable estimate application first");await api("/application/validate",{application:config,items});if(unchanged())message("Estimate application settings validated");}catch(err){if(unchanged())message(err.message);}});
let applicationPresets=[],loadedApplicationPreset=null,applicationPresetEpoch=0,applicationPresetBusy=false;
function chosenApplicationPreset(){return applicationPresets.find(row=>String(row.id)===el("application-preset-select").value);}
function applicationPresetControls(){
 const row=chosenApplicationPreset(),loaded=loadedApplicationPreset;
 for(const id of ["save","refresh"])el("application-preset-"+id).disabled=applicationPresetBusy;
 el("application-preset-load").disabled=applicationPresetBusy||!row;
 el("application-preset-update").disabled=applicationPresetBusy||!row||!loaded||row.id!==loaded.id||row.revision!==loaded.revision;
 el("application-preset-remove").disabled=applicationPresetBusy||!row||!el("application-preset-confirm").checked;
}
async function refreshApplicationPresets(preferred=null){
 const session=token,epoch=++applicationPresetEpoch,select=el("application-preset-select"),selected=preferred===null?select.value:String(preferred);
 const rows=await api("/application/presets");
 if(!session||session!==token||epoch!==applicationPresetEpoch)return;
 applicationPresets=rows;select.replaceChildren(new Option("Choose saved settings",""),...rows.map(row=>new Option(row.name+" · "+row.currency+" · r"+row.revision,String(row.id))));
 select.value=rows.some(row=>String(row.id)===selected)?selected:"";applicationPresetControls();
}
async function applicationPresetAction(action){
 if(applicationPresetBusy||!token)return;
 const session=token,row=chosenApplicationPreset(),project=currentProject,epoch=applicationHistoryEpoch,draft=JSON.stringify(applicationDraftSnapshot()),items=applicationCatalog(),status=el("application-preset-status");
 const unchanged=()=>session===token&&project===currentProject&&epoch===applicationHistoryEpoch&&draft===JSON.stringify(applicationDraftSnapshot())&&JSON.stringify(items)===JSON.stringify(applicationCatalog());
 applicationPresetBusy=true;applicationPresetControls();
 try{
  if(action==="load"){
   if(!row)throw Error("Choose saved settings");
   const saved=await api("/application/presets/read",{preset_id:row.id,items});
   if(!unchanged()||row!==chosenApplicationPreset())return;
   // Existing app history captures a single reversible configuration change.
   applyApplication(saved.application,true);loadedApplicationPreset=saved;el("application-preset-name").value=saved.name;queuePreview();status.textContent="Estimate settings applied; catalog unchanged.";
  }else if(action==="remove"){
   if(!row||!el("application-preset-confirm").checked)throw Error("Confirm removal");
   await api("/application/presets/remove",{preset_id:row.id,revision:row.revision});
   if(session!==token)return;
   if(loadedApplicationPreset?.id===row.id)loadedApplicationPreset=null;
   el("application-preset-confirm").checked=false;await refreshApplicationPresets();if(session===token)status.textContent="Saved settings removed; current application retained.";
  }else{
   const payload={name:el("application-preset-name").value.trim(),application:applicationBrief(),items};
   if(action==="update"){
    if(!row||!loadedApplicationPreset||row.id!==loadedApplicationPreset.id||row.revision!==loadedApplicationPreset.revision)throw Error("Apply current saved revision first");
    Object.assign(payload,{preset_id:row.id,revision:row.revision});
   }
   const saved=await api("/application/presets/save",payload);
   if(session!==token)return;
   if(unchanged())loadedApplicationPreset=saved;
   await refreshApplicationPresets(saved.id);if(session===token)status.textContent="Private estimate settings saved.";
  }
 }catch(err){if(session===token)status.textContent=action==="load"?"Settings not applied. Check that all priced items exist in this catalog. ("+err.message+")":err.message;}
 finally{applicationPresetBusy=false;applicationPresetControls();}
}
for(const action of ["load","save","update","remove"])el("application-preset-"+action).addEventListener("click",()=>applicationPresetAction(action));
el("application-preset-refresh").addEventListener("click",()=>refreshApplicationPresets().catch(err=>message(err.message)));
el("application-preset-select").addEventListener("change",()=>{el("application-preset-confirm").checked=false;applicationPresetControls();});
el("application-preset-confirm").addEventListener("change",applicationPresetControls);
for(const event of ["input","change"])el("application-preset-controls").addEventListener(event,e=>e.stopPropagation());
el("logout").addEventListener("click",()=>{applicationPresetEpoch++;applicationPresets=[];loadedApplicationPreset=null;el("application-preset-select").replaceChildren(new Option("Choose saved settings",""));el("application-preset-name").value="";el("application-preset-status").textContent="";el("application-preset-confirm").checked=false;applicationPresetControls();});
applicationPresetControls();
function applyCommerce(value,fromCart=false){if(!fromCart){resetCartHistory();if(!value)el("cart-currency").value="PHP";}el("commerce-config").value=value?JSON.stringify(value,null,2):"";syncBusinessObservation();resetCartEditor();renderCartEditor();}
const businessFieldIds=["slot-capacity","slot-minutes","service-minutes","providers-config","hours-config","stock-config","commerce-config"];
let businessPresets=[],loadedBusinessPreset=null,businessPresetUndo=null,businessPresetEpoch=0,businessPresetBusy=false;
function businessFields(){return Object.fromEntries(businessFieldIds.map(id=>[id,el(id).value]));}
function businessContext(){return {industry:el("generator").elements.namedItem("industry").value,items:el("generator").elements.namedItem("items").value.split("\n").map(x=>x.trim()).filter(Boolean)};}
function businessDraftKey(){return JSON.stringify([businessContext(),businessFields()]);}
let observedBusinessDraft=businessDraftKey();
function syncBusinessObservation(){observedBusinessDraft=businessDraftKey();renderHoursEditor();renderDurationEditor();resetProviderEditor();renderProviderEditor();renderStockEditor();}
function chosenBusinessPreset(){return businessPresets.find(r=>String(r.id)===el("business-preset-select").value);}
function businessPresetControls(){
 const row=chosenBusinessPreset(),loaded=loadedBusinessPreset;
 for(const id of ["refresh","save"])el("business-preset-"+id).disabled=businessPresetBusy;
 el("business-preset-load").disabled=businessPresetBusy||!row;
 el("business-preset-update").disabled=businessPresetBusy||!row||!loaded||row.id!==loaded.id||row.revision!==loaded.revision;
 el("business-preset-remove").disabled=businessPresetBusy||!row||!el("business-preset-confirm").checked;
 el("business-preset-undo").disabled=businessPresetBusy||!businessPresetUndo;
}
async function refreshBusinessPresets(preferred=null){
 const session=token,select=el("business-preset-select"),selected=preferred===null?select.value:String(preferred);
 const rows=await api("/business/presets");
 if(!session||session!==token)return;
 businessPresets=rows;select.replaceChildren(new Option("Choose saved settings",""),...rows.map(row=>new Option(row.name+" · "+row.industry+" · r"+row.revision,String(row.id))));
 select.value=rows.some(row=>String(row.id)===selected)?selected:"";businessPresetControls();
}
async function businessPresetAction(action){
 if(businessPresetBusy||!token)return;
 const session=token,project=currentProject,epoch=businessPresetEpoch,row=chosenBusinessPreset(),context=businessContext(),fields=businessFields(),status=el("business-preset-status");
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&JSON.stringify(fields)===JSON.stringify(businessFields())&&JSON.stringify(context)===JSON.stringify(businessContext());
 businessPresetBusy=true;businessPresetControls();
 try{
  if(action==="load"){
   if(!row)throw Error("Choose saved settings");
   const result=await api("/business/presets/read",{preset_id:row.id,...context});
   if(!unchanged()||row!==chosenBusinessPreset())return;
   // Text editors delimit provider names and service lists with pipes.
   const providers=Object.entries(result.business_settings.providers);
   if(providers.some(([name,p])=>[name,...p.services].some(v=>/[|\r\n]/.test(v)))||[...Object.keys(result.business_settings.stock),...Object.keys(result.business_settings.service_minutes)].some(v=>/[\r\n]/.test(v)))throw Error("Saved values cannot be represented by these editors");
   businessPresetUndo={fields,context,project,loaded:loadedBusinessPreset,name:el("business-preset-name").value};
   applyBusiness(result.business_settings,true);applyCommerce(result.commerce);loadedBusinessPreset=result;el("business-preset-name").value=result.name;queuePreview();
   status.textContent="Business settings applied; catalog and live records unchanged.";
  }else if(action==="remove"){
   if(!row||!el("business-preset-confirm").checked)throw Error("Confirm removal");
   await api("/business/presets/remove",{preset_id:row.id,revision:row.revision});
   if(session!==token)return;
   if(loadedBusinessPreset?.id===row.id)loadedBusinessPreset=null;
   el("business-preset-confirm").checked=false;await refreshBusinessPresets();if(session===token)status.textContent="Saved settings removed; current configuration retained.";
  }else{
   const raw=el("commerce-config").value.trim(),payload={name:el("business-preset-name").value.trim(),...context,business_settings:businessBrief(),commerce:raw?JSON.parse(raw):null};
   if(action==="update"){
    if(!row||!loadedBusinessPreset||row.id!==loadedBusinessPreset.id||row.revision!==loadedBusinessPreset.revision)throw Error("Apply current saved revision first");
    Object.assign(payload,{preset_id:row.id,revision:row.revision});
   }
   const saved=await api("/business/presets/save",payload);
   if(session!==token)return;
   if(unchanged())loadedBusinessPreset=saved;
   await refreshBusinessPresets(saved.id);if(session===token)status.textContent="Private business settings saved.";
  }
 }catch(err){if(session===token)status.textContent=action==="load"?"Settings not applied. Verify industry and catalog compatibility. ("+err.message+")":err.message;}
 finally{businessPresetBusy=false;businessPresetControls();}
}
for(const action of ["load","save","update","remove"])el("business-preset-"+action).addEventListener("click",()=>businessPresetAction(action));
el("business-preset-refresh").addEventListener("click",()=>refreshBusinessPresets().catch(err=>message(err.message)));
el("business-preset-select").addEventListener("change",()=>{el("business-preset-confirm").checked=false;businessPresetControls();});
el("business-preset-confirm").addEventListener("change",businessPresetControls);
el("business-preset-undo").addEventListener("click",()=>{
 const undo=businessPresetUndo;
 if(!undo||undo.project!==currentProject||JSON.stringify(undo.context)!==JSON.stringify(businessContext()))return;
 for(const id of businessFieldIds)el(id).value=undo.fields[id];
 loadedBusinessPreset=undo.loaded;el("business-preset-name").value=undo.name;businessPresetUndo=null;businessPresetControls();syncBusinessObservation();resetCartHistory();resetCartEditor();renderCartEditor();queuePreview();el("business-preset-status").textContent="Business settings application undone.";
});
for(const event of ["input","change"])el("business-preset-controls").addEventListener(event,e=>e.stopPropagation());
el("logout").addEventListener("click",()=>{businessPresetEpoch++;businessPresets=[];loadedBusinessPreset=null;businessPresetUndo=null;el("business-preset-select").replaceChildren(new Option("Choose saved settings",""));el("business-preset-name").value="";el("business-preset-status").textContent="";el("business-preset-confirm").checked=false;businessPresetControls();});
businessPresetControls();

let cartEditSKU=null,cartEditorBusy=false,cartUndo=[],cartRedo=[];
function resetCartHistory(){cartUndo=[];cartRedo=[];}
function cartHistoryControls(active){el("cart-undo").disabled=!active||!cartUndo.length;el("cart-redo").disabled=!active||!cartRedo.length;el("cart-history-status").textContent=cartUndo.length+" undo · "+cartRedo.length+" redo (authored cart only)";}
function pushCartHistory(stack,value){stack.push(value);if(stack.length>20)stack.shift();}
const cartCurrencies=["PHP","USD","EUR","GBP","SGD","AUD","CAD"];
function cartDraft(){
 const raw=el("commerce-config").value.trim(),config=raw?JSON.parse(raw):null;
 if(config===null)return null;
 const exact=(v,keys)=>v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
 if(!exact(config,["currency","variants"])||!cartCurrencies.includes(config.currency)||!Array.isArray(config.variants)||config.variants.length<1||config.variants.length>20||new Set(config.variants.map(v=>v?.sku)).size!==config.variants.length||config.variants.some(v=>!exact(v,["sku","item","label","price_minor","stock"])||typeof v.sku!=="string"||!/^[a-z0-9][a-z0-9-]{0,39}$/.test(v.sku)||typeof v.item!=="string"||typeof v.label!=="string"||!v.label.trim()||v.label.length>100||!Number.isSafeInteger(v.price_minor)||v.price_minor<0||v.price_minor>100000000||!Number.isSafeInteger(v.stock)||v.stock<0||v.stock>1000000))throw Error("Correct advanced cart JSON before visual editing");
 return config;
}
function resetCartEditor(){
 cartEditSKU=null;
 for(const k of ["sku","label","price","stock"])el("cart-"+k).value="";
 el("cart-item").value="";el("cart-sku").disabled=false;
 el("cart-variant-apply").textContent="Add cart variant";el("cart-editor-status").textContent="";
}
function renderCartEditor(){
 const list=el("cart-variants"),select=el("cart-item"),selected=select.value,items=applicationCatalog();
 const options=[["","Choose catalog item"],...items.map(i=>[i,i])];
 if(JSON.stringify(Array.from(select.options,o=>[o.value,o.textContent]))!==JSON.stringify(options))select.replaceChildren(...options.map(([value,label])=>new Option(label,value)));
 select.value=items.includes(selected)?selected:"";
 list.replaceChildren();let config;
 try{config=cartDraft();}catch(err){cartHistoryControls(false);el("cart-editor-status").textContent=err.message;for(const id of ["cart-variant-apply","cart-currency-apply","cart-validate","cart-item","cart-sku","cart-label","cart-price","cart-stock","cart-currency","cart-variant-clear"])el(id).disabled=true;return;}
 if(config)el("cart-currency").value=config.currency;
 const active=businessContext().industry==="retail"&&!el("stock-config").value.trim()&&!cartEditorBusy;
 cartHistoryControls(active);
 for(const id of ["cart-item","cart-label","cart-price","cart-stock","cart-currency","cart-variant-clear"])el(id).disabled=!active;
 el("cart-sku").disabled=!active||cartEditSKU!==null;
 el("cart-variant-apply").disabled=!active||(!cartEditSKU&&config?.variants.length>=20);
 el("cart-currency-apply").disabled=!active||!config;
 el("cart-validate").disabled=cartEditorBusy;
 for(const v of config?.variants||[]){
  const li=document.createElement("li");li.textContent=v.sku+" · "+v.item+" · "+v.label+" · "+v.price_minor+" minor units · "+v.stock+" initial stock ";
  const edit=document.createElement("button"),remove=document.createElement("button");edit.type=remove.type="button";edit.textContent="Edit";remove.textContent="Remove";
  edit.setAttribute("aria-label","Edit cart variant "+v.sku);remove.setAttribute("aria-label","Remove cart variant "+v.sku);edit.disabled=remove.disabled=!active;
  edit.addEventListener("click",()=>{cartEditSKU=v.sku;el("cart-sku").value=v.sku;el("cart-sku").disabled=true;select.value=items.includes(v.item)?v.item:"";el("cart-label").value=v.label;el("cart-price").value=v.price_minor;el("cart-stock").value=v.stock;el("cart-variant-apply").textContent="Update cart variant";el("cart-variant-apply").disabled=false;});
  remove.addEventListener("click",()=>{const variants=config.variants.filter(x=>x.sku!==v.sku);commitCartDraft(variants.length?{currency:config.currency,variants}:null);});
  li.append(edit,remove);list.append(li);
 }
}
async function commitCartDraft(config,validateOnly=false,historyAction=null){
 if(cartEditorBusy||!token)return;
 const previous=cartDraft(),session=token,project=currentProject,epoch=businessPresetEpoch,context=businessContext(),fields=businessFields();
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&JSON.stringify(fields)===JSON.stringify(businessFields())&&JSON.stringify(context)===JSON.stringify(businessContext());
 cartEditorBusy=true;renderCartEditor();el("cart-editor-status").textContent="Validating business and cart settings…";
 try{
  const result=await api("/business/validate",{...context,business_settings:businessBrief(),commerce:config});
  if(!unchanged())return;
  if(!validateOnly){
   if(historyAction==="undo"){cartUndo.pop();pushCartHistory(cartRedo,previous);}
   else if(historyAction==="redo"){cartRedo.pop();pushCartHistory(cartUndo,previous);}
   else if(JSON.stringify(previous)!==JSON.stringify(result.commerce)){pushCartHistory(cartUndo,previous);cartRedo=[];}
   businessPresetEpoch++;businessPresetUndo=null;businessPresetControls();applyCommerce(result.commerce,true);queuePreview();
  }
  el("cart-editor-status").textContent=validateOnly?"Business and cart settings validated.":"Cart draft updated; no live inventory changed.";
 }catch(err){if(unchanged())el("cart-editor-status").textContent="Cart not changed. Verify profile, catalog, stock and prices. ("+err.message+")";}
 finally{cartEditorBusy=false;renderCartEditor();}
}
el("cart-variant-apply").addEventListener("click",()=>{
 try{
  const config=cartDraft(),variants=[...(config?.variants||[])],sku=el("cart-sku").value.trim(),item=el("cart-item").value,label=el("cart-label").value.trim();
  const price=el("cart-price").value,stock=el("cart-stock").value,price_minor=Number(price),quantity=Number(stock);
  if(!/^[a-z0-9][a-z0-9-]{0,39}$/.test(sku)||!applicationCatalog().includes(item)||!label||!price||!stock||!Number.isSafeInteger(price_minor)||price_minor<0||price_minor>100000000||!Number.isSafeInteger(quantity)||quantity<0||quantity>1000000)throw Error("Enter valid SKU, item, label, price and stock");
  const index=variants.findIndex(v=>v.sku===sku);
  if(cartEditSKU===null&&index>=0)throw Error("SKU already exists; select Edit");
  if(cartEditSKU!==null&&(sku!==cartEditSKU||index<0))throw Error("Select the existing variant again");
  const next={sku,item,label,price_minor,stock:quantity};
  if(index>=0)variants[index]=next;else variants.push(next);
  if(variants.length>20)throw Error("Maximum 20 variants");
  commitCartDraft({currency:config?.currency||el("cart-currency").value,variants});
 }catch(err){el("cart-editor-status").textContent=err.message;}
});
el("cart-currency-apply").addEventListener("click",()=>{try{const config=cartDraft();if(config)commitCartDraft({...config,currency:el("cart-currency").value});}catch(err){el("cart-editor-status").textContent=err.message;}});
el("cart-validate").addEventListener("click",()=>{try{commitCartDraft(cartDraft(),true);}catch(err){el("cart-editor-status").textContent=err.message;}});
el("cart-variant-clear").addEventListener("click",()=>{resetCartEditor();renderCartEditor();});
for(const [id,action] of [["cart-undo","undo"],["cart-redo","redo"]])el(id).addEventListener("click",()=>{const stack=action==="undo"?cartUndo:cartRedo;if(stack.length&&!el(id).disabled)commitCartDraft(stack[stack.length-1],false,action);});
for(const id of [...businessFieldIds,"industry","items"]){
 const input=businessFieldIds.includes(id)?el(id):el("generator").elements.namedItem(id);
 for(const event of ["input","change"])input.addEventListener(event,()=>{
  const next=businessDraftKey();if(next===observedBusinessDraft)return;observedBusinessDraft=next;
  businessPresetEpoch++;businessPresetUndo=null;businessPresetControls();resetCartHistory();
  if(["commerce-config","stock-config","industry","items"].includes(id))resetCartEditor();
  else el("cart-editor-status").textContent="";
  renderCartEditor();renderHoursEditor();renderDurationEditor();if(["providers-config","industry","items"].includes(id))resetProviderEditor();renderProviderEditor();renderStockEditor();
 });
}
for(const event of ["input","change"])el("cart-variant-editor").addEventListener(event,e=>e.stopPropagation());
el("apply-plan").addEventListener("click",()=>{businessPresetEpoch++;businessPresetUndo=null;businessPresetControls();syncBusinessObservation();resetCartHistory();resetCartEditor();renderCartEditor();});
renderCartEditor();

const hoursDays=["mon","tue","wed","thu","fri","sat","sun"];
let hoursBusy=false;
function hoursDraft(){
 const raw=el("hours-config").value.trim(),value=raw?JSON.parse(raw):null;
 if(value===null)return null;
 const object=v=>v&&typeof v==="object"&&!Array.isArray(v);
 const time=v=>typeof v==="string"&&/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/.test(v);
 if(!object(value)||Object.keys(value).some(k=>!["weekly","exceptions","provider_weekly","step"].includes(k))||!object(value.weekly??{})||!object(value.exceptions??{})||!object(value.provider_weekly??{})||Object.entries(value.weekly??{}).some(([day,rows])=>!hoursDays.includes(day)||!Array.isArray(rows)||rows.length>8||rows.some(row=>!Array.isArray(row)||row.length!==2||!time(row[0])||!(time(row[1])||row[1]==="24:00")))||!Number.isInteger(value.step??15)||(value.step??15)<1||(value.step??15)>120)throw Error("Repair advanced hours JSON before visual editing.");
 return value;
}
function hoursTarget(){const scope=el("hours-scope").value,exception=scope==="exception",provider=scope==="provider",name=el("hours-provider").value,key=exception?el("hours-date").value:el("hours-day").value;return {exception,provider,name,key,valid:exception?(/^\d{4}-\d{2}-\d{2}$/.test(key)&&el("hours-date").checkValidity()):provider?!!name:true};}
function hoursSchedule(config,target,create=false){if(!target.provider)return config?.[target.exception?"exceptions":"weekly"];if(!config)return undefined;if(create&&!Object.hasOwn(config.provider_weekly,target.name))Object.defineProperty(config.provider_weekly,target.name,{value:{},enumerable:true,writable:true,configurable:true});return config.provider_weekly&&Object.hasOwn(config.provider_weekly,target.name)?config.provider_weekly[target.name]:undefined;}
function renderHoursEditor(resetGrid=true){
 const list=el("hours-windows"),select=el("hours-provider"),old=select.value;let names=[];try{names=Object.keys(providerDraft());}catch{}
 const options=[["","Choose provider"],...names.map(n=>[n,n])];if(JSON.stringify(Array.from(select.options,o=>[o.value,o.textContent]))!==JSON.stringify(options))select.replaceChildren(...options.map(([value,label])=>new Option(label,value)));select.value=names.includes(old)?old:"";
 const target=hoursTarget(),{exception,provider,name,key,valid}=target;
 list.replaceChildren();let config;
 const module=businessProfiles.find(p=>p.id===businessContext().industry)?.module;
 let active=["appointment","reservation"].includes(module)&&!hoursBusy;
 try{config=hoursDraft();}catch(err){active=false;el("hours-editor-status").textContent=err.message;}
 for(const id of ["hours-open","hours-close","hours-add","hours-step","hours-step-apply","hours-day"])el(id).disabled=!active;
 if(resetGrid)el("hours-step").value=config?.step??15;
 el("hours-scope").disabled=!active;el("hours-date-label").hidden=!exception;el("hours-weekday-label").hidden=exception;el("hours-date").disabled=!active;el("hours-closed").hidden=el("hours-inherit").hidden=!exception;
 el("hours-provider-label").hidden=el("hours-provider-inherit").hidden=!provider;select.disabled=!active;const schedule=hoursSchedule(config,target),exists=!!schedule&&Object.hasOwn(schedule,key),rows=exists?schedule[key]:[];el("hours-provider-inherit").disabled=!active||!valid||!schedule;
 const editable=Array.isArray(rows)&&rows.every(row=>Array.isArray(row)&&row.length===2&&row.every(v=>typeof v==="string"));
 el("hours-closed").disabled=!active||!valid||!editable;el("hours-inherit").disabled=!active||!valid||!exists||!editable;
 el("hours-add").disabled=!active||!valid||!editable||rows.length>=8;
 if(!editable){el("hours-editor-status").textContent="Repair advanced exception JSON before editing.";return;}
 if(!rows.length){const li=document.createElement("li");li.textContent=exception?(valid?(exists?"Closed on this date":"Uses weekly schedule"):"Choose an exception date"):provider?(valid?(schedule?"Provider closed on this weekday":"Uses business hours"):"Choose a provider"):"No authored windows";list.append(li);}
 for(const [index,row] of rows.entries()){
  const li=document.createElement("li"),button=document.createElement("button");li.textContent=row.join(" – ")+" ";button.type="button";button.textContent="Remove";button.setAttribute("aria-label","Remove operating window "+row.join(" to "));button.disabled=!active;
  button.addEventListener("click",()=>{const next=structuredClone(config);hoursSchedule(next,target)[key]=rows.filter((_,i)=>i!==index);commitHours(next);});li.append(button);list.append(li);
 }
}
async function commitHours(config){
 if(hoursBusy||!token)return;
 const session=token,project=currentProject,epoch=businessPresetEpoch,key=businessDraftKey();
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&key===businessDraftKey();
 hoursBusy=true;renderHoursEditor();el("hours-editor-status").textContent="Validating operating hours…";
 try{
  const settings=businessBrief(),raw=el("commerce-config").value.trim();
  settings.hours=config;
  const result=await api("/business/validate",{...businessContext(),business_settings:settings,commerce:raw?JSON.parse(raw):null});
  if(!unchanged())return;
  el("hours-config").value=JSON.stringify(result.business_settings.hours,null,2);
  el("hours-config").dispatchEvent(new Event("input",{bubbles:true}));
  el("hours-open").value="";el("hours-close").value="";
  el("hours-editor-status").textContent="Operating hours updated; no live bookings changed.";
 }catch(err){if(unchanged())el("hours-editor-status").textContent="Operating hours not changed. Check times, overlaps and business settings. ("+err.message+")";}
 finally{hoursBusy=false;renderHoursEditor();}
}
function hoursCandidate(){const next=structuredClone(hoursDraft()??{weekly:{},step:15});next.weekly=next.weekly??{};next.exceptions=next.exceptions??{};next.provider_weekly=next.provider_weekly??{};return next;}
for(const id of ["hours-day","hours-scope","hours-date","hours-provider"])el(id).addEventListener("change",()=>{renderHoursEditor(false);});
for(const [id,closed] of [["hours-closed",true],["hours-inherit",false]])el(id).addEventListener("click",()=>{try{const target=hoursTarget();if(!target.exception||!target.valid)return;const next=hoursCandidate();if(closed)next.exceptions[target.key]=[];else delete next.exceptions[target.key];commitHours(next);}catch(err){el("hours-editor-status").textContent=err.message;}});
el("hours-provider-inherit").addEventListener("click",()=>{try{const target=hoursTarget();if(!target.provider||!target.valid)return;const next=hoursCandidate();delete next.provider_weekly[target.name];commitHours(next);}catch(err){el("hours-editor-status").textContent=err.message;}});
el("hours-add").addEventListener("click",()=>{
 try{
  const next=hoursCandidate(),target=hoursTarget(),schedule=hoursSchedule(next,target,true),rows=schedule[target.key]??[],open=el("hours-open").value.trim(),close=el("hours-close").value.trim();
  const time=v=>/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/.test(v);
  if(!target.valid||!Array.isArray(rows)||!time(open)||!(time(close)||close==="24:00")||open>=close||rows.length>=8)throw Error("Enter a same-day opening and closing time.");
  schedule[target.key]=[...rows,[open,close]];commitHours(next);
 }catch(err){el("hours-editor-status").textContent=err.message;}
});
el("hours-step-apply").addEventListener("click",()=>{
 try{const next=hoursCandidate(),step=Number(el("hours-step").value);if(!Number.isInteger(step)||step<1||step>120)throw Error("Booking grid must be 1–120 minutes.");next.step=step;commitHours(next);}
 catch(err){el("hours-editor-status").textContent=err.message;}
});
for(const event of ["input","change"])el("hours-editor").addEventListener(event,e=>e.stopPropagation());
el("hours-config").addEventListener("input",()=>{el("hours-editor-status").textContent="";renderHoursEditor();});
el("logout").addEventListener("click",()=>{el("hours-scope").value="weekly";el("hours-date").value="";el("hours-open").value="";el("hours-close").value="";el("hours-editor-status").textContent="";renderHoursEditor();});
renderHoursEditor();

let durationBusy=false;
function durationDraft(){
 const rows=Object.create(null);
 for(const line of el("service-minutes").value.split("\n").filter(s=>s.trim())){
  const i=line.lastIndexOf("|"),name=line.slice(0,i).trim(),raw=line.slice(i+1).trim();
  if(i<0||!name||Object.hasOwn(rows,name)||!/^\d{1,4}$/.test(raw)||Number(raw)<1||Number(raw)>1440)throw Error("Repair advanced duration rows before visual editing.");
  rows[name]=Number(raw);
 }
 return rows;
}
function renderDurationEditor(){
 const select=el("duration-item"),old=select.value,list=el("duration-list"),items=applicationCatalog();
 const options=[["","Choose catalog item"],...items.map(i=>[i,i])];
 if(JSON.stringify(Array.from(select.options,o=>[o.value,o.textContent]))!==JSON.stringify(options))select.replaceChildren(...options.map(([value,label])=>new Option(label,value)));
 select.value=items.includes(old)?old:"";
 list.replaceChildren();let rows;
 const module=businessProfiles.find(p=>p.id===businessContext().industry)?.module,capacity=Number(el("slot-capacity").value);
 let active=["appointment","reservation"].includes(module)&&Number.isInteger(capacity)&&capacity>=1&&capacity<=500&&!durationBusy;
 try{rows=durationDraft();}catch(err){active=false;el("duration-status").textContent=err.message;}
 select.disabled=!active;el("duration-minutes").disabled=!active||!select.value;el("duration-apply").disabled=!active||!select.value;
 if(!rows)return;
 for(const [name,minutes] of Object.entries(rows)){
  const li=document.createElement("li"),remove=document.createElement("button");
  li.textContent=name+" · "+minutes+" minutes ";remove.type="button";remove.textContent="Remove";remove.setAttribute("aria-label","Remove duration for "+name);remove.disabled=!active;
  remove.addEventListener("click",()=>{const next=durationDraft();delete next[name];commitDurations(next);});li.append(remove);list.append(li);
 }
}
async function commitDurations(rows){
 if(durationBusy||!token)return;
 const session=token,project=currentProject,epoch=businessPresetEpoch,key=businessDraftKey();
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&key===businessDraftKey();
 durationBusy=true;renderDurationEditor();el("duration-status").textContent="Validating service durations…";
 try{
  const settings=businessBrief(),raw=el("commerce-config").value.trim();settings.service_minutes=rows;
  const result=await api("/business/validate",{...businessContext(),business_settings:settings,commerce:raw?JSON.parse(raw):null});
  if(!unchanged())return;
  el("service-minutes").value=Object.entries(result.business_settings.service_minutes).map(([k,v])=>k+" | "+v).join("\n");
  el("service-minutes").dispatchEvent(new Event("input",{bubbles:true}));
  el("duration-minutes").value="";el("duration-status").textContent="Service durations updated; no live bookings changed.";
 }catch(err){if(unchanged())el("duration-status").textContent="Durations not changed. Check catalog, capacity and business settings. ("+err.message+")";}
 finally{durationBusy=false;renderDurationEditor();}
}
el("duration-item").addEventListener("change",()=>{
 try{el("duration-minutes").value=durationDraft()[el("duration-item").value]??"";}catch{el("duration-minutes").value="";}
 renderDurationEditor();
});
el("duration-apply").addEventListener("click",()=>{
 try{
  const item=el("duration-item").value,raw=el("duration-minutes").value,rows=durationDraft();
  if(!applicationCatalog().includes(item)||!/^\d{1,4}$/.test(raw)||Number(raw)<1||Number(raw)>1440)throw Error("Choose a catalog item and enter 1–1440 minutes.");
  rows[item]=Number(raw);commitDurations(rows);
 }catch(err){el("duration-status").textContent=err.message;}
});
for(const event of ["input","change"])el("duration-editor").addEventListener(event,e=>e.stopPropagation());
el("service-minutes").addEventListener("input",()=>{el("duration-status").textContent="";renderDurationEditor();});
el("logout").addEventListener("click",()=>{el("duration-minutes").value="";el("duration-status").textContent="";});
renderDurationEditor();

let providerBusy=false,providerEditing=null;
function providerDraft(){
 const rows=Object.create(null);
 for(const line of el("providers-config").value.split("\n").filter(s=>s.trim())){
  const [name,raw,...services]=line.split("|").map(s=>s.trim());
  if(!name||name.length>100||Object.hasOwn(rows,name)||!/^\d{1,3}$/.test(raw??"")||Number(raw)<1||Number(raw)>500||!services.length||services.some(s=>!s)||new Set(services).size!==services.length)throw Error("Repair advanced provider rows before visual editing.");
  rows[name]={capacity:Number(raw),services};
 }
 return rows;
}
function resetProviderEditor(){
 providerEditing=null;el("provider-name").value="";el("provider-capacity").value="";for(const option of el("provider-services").options)option.selected=false;el("provider-apply").textContent="Add appointment provider";el("provider-status").textContent="";
}
function renderProviderEditor(){
 const select=el("provider-services"),selected=new Set(Array.from(select.selectedOptions,o=>o.value)),items=applicationCatalog(),list=el("provider-list");
 if(JSON.stringify(Array.from(select.options,o=>o.value))!==JSON.stringify(items))select.replaceChildren(...items.map(item=>new Option(item,item,false,selected.has(item))));
 list.replaceChildren();let rows;
 const module=businessProfiles.find(p=>p.id===businessContext().industry)?.module,capacity=Number(el("slot-capacity").value);
 let active=module==="appointment"&&Number.isInteger(capacity)&&capacity>=1&&capacity<=500&&!providerBusy;
 try{rows=providerDraft();}catch(err){active=false;el("provider-status").textContent=err.message;}
 el("provider-name").disabled=!active||providerEditing!==null;el("provider-capacity").disabled=!active;el("provider-services").disabled=!active;
 el("provider-clear").disabled=!active;el("provider-apply").disabled=!active||(!providerEditing&&Object.keys(rows??{}).length>=20);
 for(const [name,row] of Object.entries(rows??{})){
  const li=document.createElement("li"),edit=document.createElement("button"),remove=document.createElement("button");
  li.textContent=name+" · "+row.capacity+" capacity · "+row.services.join(", ")+" ";edit.type=remove.type="button";edit.textContent="Edit";remove.textContent="Remove";edit.setAttribute("aria-label","Edit provider "+name);remove.setAttribute("aria-label","Remove provider "+name);edit.disabled=remove.disabled=!active;
  edit.addEventListener("click",()=>{providerEditing=name;el("provider-name").value=name;el("provider-capacity").value=row.capacity;for(const option of select.options)option.selected=row.services.includes(option.value);el("provider-apply").textContent="Update appointment provider";renderProviderEditor();});
  remove.addEventListener("click",()=>{const next=providerDraft();delete next[name];commitProviders(next);});li.append(edit,remove);list.append(li);
 }
}
async function commitProviders(rows){
 if(providerBusy||!token)return;
 const session=token,project=currentProject,epoch=businessPresetEpoch,key=businessDraftKey();
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&key===businessDraftKey();
 providerBusy=true;renderProviderEditor();el("provider-status").textContent="Validating appointment providers…";
 try{
  const settings=businessBrief(),raw=el("commerce-config").value.trim();settings.providers=rows;
  const result=await api("/business/validate",{...businessContext(),business_settings:settings,commerce:raw?JSON.parse(raw):null});
  if(!unchanged())return;
  el("providers-config").value=Object.entries(result.business_settings.providers).map(([name,row])=>[name,row.capacity,...row.services].join(" | ")).join("\n");
  el("providers-config").dispatchEvent(new Event("input",{bubbles:true}));
  resetProviderEditor();el("provider-status").textContent="Appointment providers updated; no live bookings changed.";
 }catch(err){if(unchanged())el("provider-status").textContent="Providers not changed. Check service coverage, capacity and schedules. ("+err.message+")";}
 finally{providerBusy=false;renderProviderEditor();}
}
el("provider-clear").addEventListener("click",()=>{resetProviderEditor();renderProviderEditor();});
el("provider-apply").addEventListener("click",()=>{
 try{
  const rows=providerDraft(),name=el("provider-name").value.trim(),raw=el("provider-capacity").value,services=Array.from(el("provider-services").selectedOptions,o=>o.value);
  if(!name||name.length>100||/[|\r\n]/.test(name)||!/^\d{1,3}$/.test(raw)||Number(raw)<1||Number(raw)>500||!services.length||services.some(s=>/[|\r\n]/.test(s)))throw Error("Enter a provider name, capacity and representable catalog services.");
  if(providerEditing===null&&Object.hasOwn(rows,name))throw Error("Provider already exists; select Edit.");
  if(providerEditing!==null&&(name!==providerEditing||!Object.hasOwn(rows,name)))throw Error("Select the existing provider again.");
  rows[name]={capacity:Number(raw),services};commitProviders(rows);
 }catch(err){el("provider-status").textContent=err.message;}
});
for(const event of ["input","change"])el("provider-editor").addEventListener(event,e=>e.stopPropagation());
el("logout").addEventListener("click",()=>{resetProviderEditor();renderProviderEditor();});
renderProviderEditor();

let stockBusy=false;
function stockDraft(){
 const rows=Object.create(null);
 for(const line of el("stock-config").value.split("\n").filter(s=>s.trim())){
  const i=line.lastIndexOf("|"),name=line.slice(0,i).trim(),raw=line.slice(i+1).trim();
  if(i<0||!name||Object.hasOwn(rows,name)||!/^\d{1,7}$/.test(raw)||Number(raw)>1000000)throw Error("Repair advanced stock rows before visual editing.");
  rows[name]=Number(raw);
 }
 return rows;
}
function renderStockEditor(){
 const list=el("initial-stock-rows"),items=applicationCatalog(),module=businessProfiles.find(p=>p.id===businessContext().industry)?.module;
 let active=module==="quantity"&&!stockBusy,rows;
 list.replaceChildren();
 try{rows=stockDraft();}catch(err){active=false;el("initial-stock-status").textContent=err.message;}
 const incompatible=!!el("commerce-config").value.trim();
 if(rows&&Object.keys(rows).some(name=>!items.includes(name))){active=false;el("initial-stock-status").textContent="Repair stock rows for missing catalog items.";}
 for(const item of items){
  const label=document.createElement("label"),input=document.createElement("input");label.textContent="Initial quantity for "+item+" ";input.type="number";input.min="0";input.max="1000000";input.step="1";input.value=rows&&Object.hasOwn(rows,item)?rows[item]:"";input.dataset.stockItem=item;input.disabled=!active||incompatible;label.append(input);list.append(label);
 }
 el("initial-stock-apply").disabled=!active||incompatible||!items.length;
 el("initial-stock-clear").disabled=!active||!Object.keys(rows??{}).length;
}
async function commitStock(rows){
 if(stockBusy||!token)return;
 const session=token,project=currentProject,epoch=businessPresetEpoch,key=businessDraftKey();
 const unchanged=()=>session===token&&project===currentProject&&epoch===businessPresetEpoch&&key===businessDraftKey();
 stockBusy=true;renderStockEditor();el("initial-stock-status").textContent="Validating initial inventory…";
 try{
  const settings=businessBrief(),raw=el("commerce-config").value.trim();settings.stock=rows;
  const result=await api("/business/validate",{...businessContext(),business_settings:settings,commerce:raw?JSON.parse(raw):null});
  if(!unchanged())return;
  el("stock-config").value=Object.entries(result.business_settings.stock).map(([name,qty])=>name+" | "+qty).join("\n");
  el("stock-config").dispatchEvent(new Event("input",{bubbles:true}));
  el("initial-stock-status").textContent="Initial catalog stock updated; no live inventory changed.";
 }catch(err){if(unchanged())el("initial-stock-status").textContent="Stock not changed. Check catalog and business settings. ("+err.message+")";}
 finally{stockBusy=false;renderStockEditor();}
}
el("initial-stock-apply").addEventListener("click",()=>{
 try{
  const rows=Object.create(null);
  for(const input of el("initial-stock-rows").querySelectorAll("input")){
   if(!/^\d{1,7}$/.test(input.value)||Number(input.value)>1000000)throw Error("Enter an integer quantity from 0 to 1000000 for every item.");
   rows[input.dataset.stockItem]=Number(input.value);
  }
  commitStock(rows);
 }catch(err){el("initial-stock-status").textContent=err.message;}
});
el("initial-stock-clear").addEventListener("click",()=>commitStock({}));
for(const event of ["input","change"])el("initial-stock-editor").addEventListener(event,e=>e.stopPropagation());
el("stock-config").addEventListener("input",()=>{el("initial-stock-status").textContent="";});
el("logout").addEventListener("click",()=>{el("initial-stock-status").textContent="";renderStockEditor();});
renderStockEditor();

let starterRows=[],auditRows=[];
async function loadStarters(){starterRows=await api("/starters");el("starter-pack").replaceChildren(...starterRows.map(row=>new Option(row.name,row.id)));describeStarter();}
function chosenStarterPage(){return starterRows.find(r=>r.id===el("starter-pack").value)?.suggested_pages.find(p=>p.slug===el("starter-page-choice").value);}
function describeStarterPage(){el("starter-page-prompt").textContent=chosenStarterPage()?.content_prompt||"";}
function describeStarter(){const row=starterRows.find(r=>r.id===el("starter-pack").value);el("starter-description").textContent=row?row.required_business_information.join(" · ")+" | Suggested components: "+row.suggested_components.map(c=>c.name).join(", "):"";el("starter-page-choice").replaceChildren(...(row?.suggested_pages||[]).map(p=>new Option(p.title,p.slug)));describeStarterPage();}
el("starter-page-choice").addEventListener("change",describeStarterPage);
el("starter-page-add").addEventListener("click",async()=>{
 const button=el("starter-page-add"),session=token,project=projectPages,guide=chosenStarterPage(),body=el("starter-page-body").value.trim();
 if(button.disabled)return;
 const available=()=>project.length<6&&!project.some(p=>p.slug===guide.slug);
 try{
  if(!guide||!body)throw Error("Enter actual page content");
  if(!available())throw Error("Page already exists or six-page limit reached");
  button.disabled=true;
  const page=await api("/pages/validate",{page:{slug:guide.slug,title:guide.title,body,show_in_nav:true}});
  if(!token||session!==token||project!==projectPages)return;
  if(!available())throw Error("Page already exists or six-page limit reached");
  project.push(page);renderPages();queuePreview();
  if(el("starter-page-body").value.trim()===body)el("starter-page-body").value="";
  message("Authored starter page added to draft");
 }catch(err){if(session===token)message(err.message);}finally{button.disabled=false;}
});
el("logout").addEventListener("click",()=>{el("starter-page-choice").replaceChildren();el("starter-page-prompt").textContent="";el("starter-page-body").value="";});
el("starter-pack").addEventListener("change",describeStarter);
el("apply-starter").addEventListener("click",()=>{const row=starterRows.find(r=>r.id===el("starter-pack").value);if(!row)return;const f=el("generator");f.elements.namedItem("industry").value=row.industry;resetLibrarySearch("template");f.elements.namedItem("layout").value=row.layout;f.elements.namedItem("accent").value=row.accent;applyDesign(row.design);setSections(row);businessPresetEpoch++;businessPresetUndo=null;businessPresetControls();syncBusinessObservation();resetCartHistory();resetCartEditor();renderCartEditor();queuePreview();message("Starter applied; review existing business configuration");});
async function loadAuditCatalog(){auditRows=await api("/audit-catalog");renderAuditCatalog();}
function renderAuditCatalog(){const q=el("audit-search").value.toLowerCase(),list=el("audit-results");list.replaceChildren();for(const row of auditRows.filter(r=>[r.title,r.category,r.path,r.decision].join(" ").toLowerCase().includes(q))){const li=document.createElement("li"),h=document.createElement("strong"),p=document.createElement("p"),a=document.createElement("a");h.textContent=row.title+" · "+row.decision;p.textContent=row.review+" | "+row.license+" | "+row.sha.slice(0,8);a.textContent="Pinned source";a.href=row.source_url;a.target="_blank";a.rel="noopener noreferrer";li.append(h,p,a);if(row.decision==="candidate"&&!el("admin").hidden){const button=document.createElement("button");button.type="button";button.textContent="Register candidate";button.addEventListener("click",async()=>{try{const result=await api("/audit-catalog/register",{id:row.id});await search();message("Candidate #"+result.resource_id+" registered; "+result.status);}catch(err){message(err.message);}});li.append(button);}list.append(li);}}
el("audit-search").addEventListener("input",renderAuditCatalog);
el("logout").addEventListener("click",()=>{starterRows=[];auditRows=[];el("starter-pack").replaceChildren();el("starter-description").textContent="";el("audit-results").replaceChildren();el("audit-search").value="";});

function applyMapOffset(card,b,viewport){
 const key=viewport==="mobile"?"mobile_offset":viewport==="tablet"?"tablet_offset":"offset";
 card.style.marginBlockStart=({none:"0",small:".5rem",medium:"1rem",large:"2rem",extra:"4rem"})[b[key]]||"0";
 const prefix=viewport==="mobile"?"mobile_":viewport==="tablet"?"tablet_":"";
 const padding=prefix&&b[prefix+"padding"]&&b[prefix+"padding"]!=="auto"?b[prefix+"padding"]:b.padding;
 const height=prefix&&b[prefix+"height"]&&b[prefix+"height"]!=="inherit"?b[prefix+"height"]:b.min_height;
 // The map is schematic; retain resize handles and scale the minimum height.
 const pad=({none:0,small:8,medium:16,large:32})[padding]||0;
 if(padding&&padding!=="none"){card.style.paddingBlock=Math.max(6,pad/2)+"px";card.style.paddingInline=Math.max(24,pad/2+16)+"px";}
 if(height&&height!=="auto")card.style.minHeight=({small:64,medium:112,large:160})[height]+"px";
 if(b.self_align)card.style.alignSelf=b.self_align;
 if(b.align)card.style.textAlign=b.align;
 if(b.surface==="accent-line")card.style.borderInlineStart="4px solid #a2e8bb";
 if(b.surface==="outlined")card.style.outline="1px solid currentColor";
}
function attachGridPosition(card,b,viewport,snapshot,refresh){
    applyMapOffset(card,b,viewport);
    if(b.key==="section:request")return;
    const column=viewport==="mobile"?"mobile_column":viewport==="tablet"?"tablet_column":"column";
    const max=()=>13-layoutWidth(b,column);
    const handle=document.createElement("span");handle.className="canvas-position-handle";handle.setAttribute("aria-hidden","true");card.append(handle);
    card.setAttribute("aria-keyshortcuts","Alt+ArrowLeft Alt+ArrowRight Shift+ArrowLeft Shift+ArrowRight");
    card.title="Drag left edge to position, right edge to resize; Shift+Left/Right moves one column, Alt+Left/Right resizes.";
    const commit=n=>{const value=String(n);if(b[column]===value)return;snapshot();b[column]=value;refresh();};
    const geometry=()=>{const parent=card.parentElement,style=getComputedStyle(parent),gap=parseFloat(style.columnGap)||0,padding=parseFloat(style.paddingLeft)||0,unit=(parent.clientWidth-padding-(parseFloat(style.paddingRight)||0)+gap)/12;return {parent,unit,start:Math.max(1,Math.min(max(),Math.round((card.getBoundingClientRect().left-parent.getBoundingClientRect().left-parent.clientLeft-padding)/unit)+1))};};
    card.addEventListener("keydown",e=>{if(!e.shiftKey||e.altKey||!["ArrowLeft","ArrowRight"].includes(e.key))return;e.preventDefault();const current=geometry().start,target=Math.max(1,Math.min(max(),current+(e.key==="ArrowRight"?1:-1)));if(target!==current){const board=card.closest("#canvas-board,#page-layout-board");commit(target);Array.from(board.querySelectorAll(".canvas-map-card")).find(c=>c.dataset.blockKey===b.key)?.focus();}});
    let drag=null;
    handle.addEventListener("pointerdown",e=>{if(e.button!==0)return;e.preventDefault();e.stopPropagation();const {parent,unit,start}=geometry();if(unit<=0)return;drag={id:e.pointerId,x:e.clientX,unit,start,target:start,grid:card.style.gridColumn,parent};card.draggable=false;parent.classList.add("forge-position-guides");handle.setPointerCapture(e.pointerId);});
    handle.addEventListener("pointermove",e=>{if(!drag||e.pointerId!==drag.id)return;drag.target=Math.max(1,Math.min(max(),drag.start+Math.round((e.clientX-drag.x)/drag.unit)));card.style.gridColumn=drag.target+" / span "+layoutWidth(b,column);});
    const finish=(e,apply)=>{if(!drag||e.pointerId!==drag.id)return;const {target,start,grid,parent}=drag;drag=null;card.style.gridColumn=grid;card.draggable=true;parent.classList.remove("forge-position-guides");if(handle.hasPointerCapture(e.pointerId))handle.releasePointerCapture(e.pointerId);if(apply&&target!==start)commit(target);};
    handle.addEventListener("pointerup",e=>finish(e,true));handle.addEventListener("pointercancel",e=>finish(e,false));handle.addEventListener("lostpointercapture",e=>finish(e,false));handle.addEventListener("click",e=>{e.preventDefault();e.stopPropagation();});
}
function attachGridResize(card,b,viewport,snapshot,refresh){
    if(b.key==="section:request")return;
    const field=viewport==="mobile"?"mobile":viewport==="tablet"?"tablet":"span";
    const column=viewport==="mobile"?"mobile_column":viewport==="tablet"?"tablet_column":"column";
    const widths=viewport==="mobile"?[6,12]:[3,4,6,12],names={3:"quarter",4:"third",6:"half",12:"full"};
    const handle=document.createElement("span");handle.className="canvas-resize-handle";handle.setAttribute("aria-hidden","true");card.append(handle);
    card.setAttribute("aria-keyshortcuts","Alt+ArrowLeft Alt+ArrowRight");
    card.title="Drag right edge to resize, or use Alt+Left / Alt+Right. Width selector also available.";
    const commit=n=>{if(n===layoutWidth(b,column))return;snapshot();b[field]=names[n];normalizeColumns(b);refresh();};
    card.addEventListener("keydown",e=>{if(!e.altKey||!["ArrowLeft","ArrowRight"].includes(e.key))return;e.preventDefault();const current=layoutWidth(b,column),i=widths.indexOf(current),target=widths[Math.max(0,Math.min(widths.length-1,i+(e.key==="ArrowRight"?1:-1)))];if(target!==current){const board=card.closest("#canvas-board,#page-layout-board");commit(target);if(board)Array.from(board.querySelectorAll(".canvas-map-card")).find(c=>c.dataset.blockKey===b.key)?.focus();}});
    let drag=null;
    handle.addEventListener("pointerdown",e=>{if(e.button!==0)return;e.preventDefault();e.stopPropagation();const parent=card.parentElement,style=getComputedStyle(parent),gap=parseFloat(style.columnGap)||0,unit=(parent.clientWidth-parseFloat(style.paddingLeft||0)-parseFloat(style.paddingRight||0)+gap)/12;if(unit<=0)return;drag={id:e.pointerId,x:e.clientX,current:layoutWidth(b,column),target:layoutWidth(b,column),unit,grid:card.style.gridColumn};card.draggable=false;handle.setPointerCapture(e.pointerId);});
    handle.addEventListener("pointermove",e=>{if(!drag||e.pointerId!==drag.id)return;const estimate=drag.current+(e.clientX-drag.x)/drag.unit;drag.target=widths.reduce((best,n)=>Math.abs(n-estimate)<Math.abs(best-estimate)?n:best,widths[0]);card.style.gridColumn="span "+drag.target;});
    const finish=(e,apply)=>{if(!drag||e.pointerId!==drag.id)return;const {target,grid}=drag;drag=null;card.style.gridColumn=grid;card.draggable=true;if(handle.hasPointerCapture(e.pointerId))handle.releasePointerCapture(e.pointerId);if(apply)commit(target);};
    handle.addEventListener("pointerup",e=>finish(e,true));handle.addEventListener("pointercancel",e=>finish(e,false));handle.addEventListener("lostpointercapture",e=>finish(e,false));handle.addEventListener("click",e=>{e.preventDefault();e.stopPropagation();});
}
function renderCanvasBoard(labels){const board=el("canvas-board"),viewport=el("canvas-breakpoint").value,spans={full:12,half:6,third:4,quarter:3};board.replaceChildren();const editor=siblingEditor(canvasState,rememberCanvas,next=>{canvasState=next;queuePreview();});let group=null,subgroup=null;const deep={parent:null,groups:[]};const groupWidth=span=>viewport==="mobile"?12:viewport==="tablet"&&["third","quarter"].includes(span)?6:spans[span||"full"];canvasState.forEach((b,i)=>{if(b.group!=="continue")subgroup=null;if(b.group==="start"){group=document.createElement("div");group.className="canvas-map-group";group.setAttribute("role","group");group.setAttribute("aria-label","Nested layout group");group.style.gridColumn="span "+groupWidth(b.group_span);board.append(group);}else if(b.group!=="continue")group=null;if(b.subgroup==="start"&&group){subgroup=document.createElement("div");subgroup.className="canvas-map-group";subgroup.setAttribute("role","group");subgroup.setAttribute("aria-label","Inner layout group");subgroup.style.gridColumn="span "+groupWidth(b.subgroup_span);group.append(subgroup);}else if(b.subgroup!=="continue")subgroup=null;const effective=viewport==="mobile"?(b.mobile&&b.mobile!=="auto"?b.mobile:"full"):viewport==="tablet"?(b.tablet&&b.tablet!=="auto"?b.tablet:["third","quarter"].includes(b.span)?"half":b.span):b.span;const card=document.createElement("button");card.type="button";card.className="canvas-map-card";card.style.gridColumn=layoutGridColumn(b,viewport,spans[effective]);card.textContent=labels.get(b.key)+" · "+effective;card.dataset.blockKey=b.key;card.draggable=true;attachGridResize(card,b,viewport,rememberCanvas,queuePreview);attachGridPosition(card,b,viewport,rememberCanvas,queuePreview);card.addEventListener("click",()=>{inspectBlock("home",b.key);const item=Array.from(el("canvas-list").children).find(li=>li.dataset.key===b.key);if(item){item.querySelector("details").open=true;item.querySelector("select:not(:disabled)")?.focus();item.scrollIntoView({block:"nearest"});}});editor.attach(card,b.key);deepGroupParent(deep,subgroup||group||board,b,groupWidth).append(card);});renderBlockInspector("home");}
el("canvas-breakpoint").addEventListener("change",()=>renderCanvasBoard(canvasKeys()));
el("canvas-undo").addEventListener("click",()=>builderHistory("home"));
el("canvas-redo").addEventListener("click",()=>builderHistory("home",true));

el("duplicate-project").addEventListener("click",async()=>{try{if(!currentProject)return;const name=el("copy-project-name").value.trim();if(!name)throw Error("Enter a copy name");currentProject=await api("/projects/duplicate",{project_id:currentProject.id,revision:currentProject.revision,name});await loadProjects();el("saved-projects").dispatchEvent(new Event("change"));el("copy-project-name").value="";message("Saved project duplicated");}catch(err){message(err.message);}});
el("logout").addEventListener("click",()=>{el("copy-project-name").value="";el("duplicate-project").disabled=true;});

el("blank-sections").addEventListener("click",()=>{setSections({sections:[]});queuePreview();message("Default sections removed from draft");});
el("restore-default-sections").addEventListener("click",()=>{setSections({sections:defaultSections});queuePreview();message("Default sections restored");});
let sourceGeneration=0;
function clearSource(){sourceGeneration++;el("source-content").textContent="";el("source-file").replaceChildren();el("source-read").disabled=true;}
el("source-refresh").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;clearSource();const generation=sourceGeneration,rows=await api("/source/list",brief());if(!token||generation!==sourceGeneration)return;el("source-file").replaceChildren(...rows.map(r=>new Option(r.path+" ("+r.bytes+" bytes)",r.path)));el("source-read").disabled=!rows.length;if(rows.some(r=>r.path==="index.html"))el("source-file").value="index.html";message("Generated files listed");}catch(err){message(err.message);}});
el("source-read").addEventListener("click",async()=>{try{if(!el("generator").reportValidity())return;const generation=++sourceGeneration,result=await api("/source/read",{brief:brief(),path:el("source-file").value});if(!token||generation!==sourceGeneration)return;el("source-content").textContent=result.content;message("Generated source inspected");}catch(err){message(err.message);}});
el("source-file").addEventListener("change",()=>{sourceGeneration++;el("source-content").textContent="";});
el("saved-projects").addEventListener("change",()=>{clearSource();previewGeneration++;clearTimeout(previewTimer);});
el("logout").addEventListener("click",clearSource);

let pageVisualBlocks=[],pageVisualLayout=[],pageVisualEdit=-1,pageVisualUndo=[],pageVisualRedo=[],pageVisualEpoch=0;
function clearPageComponent(){pageVisualEdit=-1;el("page-component-title").value="";el("page-component-rows").value="";el("page-component-add").textContent="Add page component";}
function loadPageVisual(page){collapsedLayers["page-layers"].clear();el("page-layers-search").value="";inspectorSelection.page=null;pageVisualEpoch++;pageVisualBlocks=structuredClone(page?.component_blocks||[]);pageVisualLayout=structuredClone(page?.canvas||[]);el("page-layout-enabled").checked=Array.isArray(page?.canvas);pageVisualUndo=[];pageVisualRedo=[];clearPageComponent();refreshPageVisual();}
function pageLabels(){return new Map([["body","Page content"],...pageVisualBlocks.map((b,i)=>["component:"+i,b.title])]);}
function normalizePageVisual(){const labels=pageLabels();pageVisualLayout=pageVisualLayout.filter(b=>labels.has(b.key));for(const key of labels.keys())if(!pageVisualLayout.some(b=>b.key===key))pageVisualLayout.push({key,span:"full"});let group=false,sub=false;for(const b of pageVisualLayout){normalizeColumns(b);if(b.group==="continue"&&!group)b.group="start";if(b.group!=="continue")sub=false;group=["start","continue"].includes(b.group);if(b.group!=="start")delete b.group_span;if(!group){delete b.subgroup;delete b.subgroup_span;}else{if(b.subgroup==="continue"&&!sub)b.subgroup="start";sub=["start","continue"].includes(b.subgroup);if(b.subgroup!=="start")delete b.subgroup_span;}}normalizeNested(pageVisualLayout);}
function pageVisualSnapshot(){pageVisualUndo.push(builderState("page"));if(pageVisualUndo.length>30)pageVisualUndo.shift();pageVisualRedo=[];}
function syncPageJSON(){el("page-components-config").value=pageVisualBlocks.length?JSON.stringify(pageVisualBlocks,null,2):"";el("page-canvas-config").value=el("page-layout-enabled").checked?JSON.stringify(pageVisualLayout,null,2):"";}
function refreshPageVisual(){normalizePageVisual();syncPageJSON();const list=el("page-component-list");list.replaceChildren();pageVisualBlocks.forEach((b,i)=>{const li=document.createElement("li");li.textContent=b.title+" ("+b.component+") ";for(const action of ["Edit","Remove"]){const button=document.createElement("button");button.type="button";button.textContent=action;button.setAttribute("aria-label",action+" page component "+(i+1));button.addEventListener("click",()=>{if(action==="Edit"){resetLibrarySearch("page-component",b.component);pageVisualEdit=i;el("page-component-type").value=b.component;el("page-component-title").value=b.title;el("page-component-rows").value=b.rows.map(r=>r.label+" | "+r.value).join("\n");el("page-component-add").textContent="Update page component";return;}pageVisualSnapshot();pageVisualEpoch++;inspectorSelection.page=null;pageVisualBlocks.splice(i,1);pageVisualLayout=removeComponentFromLayout(pageVisualLayout,i);clearPageComponent();refreshPageVisual();});li.append(button);}componentCopyButtons("page",b,i,pageVisualBlocks.length,li);list.append(li);});componentClipboardControls();renderPageLayout();}
function renderPageLayout(){const board=el("page-layout-board"),list=el("page-layout-list"),labels=pageLabels(),enabled=el("page-layout-enabled").checked,viewport=el("page-layout-viewport").value,spans={full:12,half:6,third:4,quarter:3};board.replaceChildren();list.replaceChildren();board.hidden=!enabled;list.hidden=!enabled;el("page-layers-panel").hidden=!enabled;builderHistoryControls("page");if(!enabled){renderBlockInspector("page");return;}renderLayers(el("page-layers"),pageVisualLayout,labels,pageVisualSnapshot,next=>{pageVisualLayout=next;refreshPageVisual();},key=>{inspectBlock("page",key);const index=pageVisualLayout.findIndex(b=>b.key===key),item=list.children[index];if(item){item.querySelector("select")?.focus();item.scrollIntoView({block:"nearest"});}});const editor=siblingEditor(pageVisualLayout,pageVisualSnapshot,next=>{pageVisualLayout=next;refreshPageVisual();});let outer=null,inner=null;const deep={parent:null,groups:[]};const width=s=>viewport==="mobile"?12:viewport==="tablet"&&["third","quarter"].includes(s)?6:spans[s||"full"];pageVisualLayout.forEach((b,i)=>{if(b.group!=="continue")inner=null;if(b.group==="start"){outer=document.createElement("div");outer.className="canvas-map-group";outer.style.gridColumn="span "+width(b.group_span);board.append(outer);}else if(b.group!=="continue")outer=null;if(b.subgroup==="start"&&outer){inner=document.createElement("div");inner.className="canvas-map-group";inner.style.gridColumn="span "+width(b.subgroup_span);outer.append(inner);}else if(b.subgroup!=="continue")inner=null;const card=document.createElement("button");card.type="button";card.className="canvas-map-card";const effective=viewport==="mobile"?(b.mobile&&b.mobile!=="auto"?b.mobile:"full"):viewport==="tablet"?(b.tablet&&b.tablet!=="auto"?b.tablet:["third","quarter"].includes(b.span)?"half":b.span):b.span;card.style.gridColumn=layoutGridColumn(b,viewport,spans[effective]);card.textContent=labels.get(b.key)+" · "+effective;card.dataset.blockKey=b.key;card.draggable=true;attachGridResize(card,b,viewport,pageVisualSnapshot,refreshPageVisual);attachGridPosition(card,b,viewport,pageVisualSnapshot,refreshPageVisual);card.addEventListener("click",()=>{inspectBlock("page",b.key);const item=list.children[i];if(item){item.querySelector("select")?.focus();item.scrollIntoView({block:"nearest"});}});editor.attach(card,b.key);deepGroupParent(deep,inner||outer||board,b,width).append(card);const li=document.createElement("li");li.textContent=labels.get(b.key)+" ";for(const [key,opts] of Object.entries({span:["full","half","third","quarter"],tablet:["auto","full","half","third","quarter"],mobile:["auto","full","half"],column:columnOptions(b,"column"),tablet_column:columnOptions(b,"tablet_column"),mobile_column:columnOptions(b,"mobile_column"),offset:["none","small","medium","large","extra"],tablet_offset:["none","small","medium","large","extra"],mobile_offset:["none","small","medium","large","extra"],padding:["none","small","medium","large"],tablet_padding:["auto","none","small","medium","large"],mobile_padding:["auto","none","small","medium","large"],min_height:["auto","small","medium","large"],tablet_height:["inherit","auto","small","medium","large"],mobile_height:["inherit","auto","small","medium","large"],self_align:["start","center","end","stretch"],align:["start","center","end"],surface:["plain","panel","accent-line","outlined"],group:["none","start","continue"],group_span:["full","half","third","quarter"],subgroup:["none","start","continue"],subgroup_span:["full","half","third","quarter"]})){const label=document.createElement("label"),select=document.createElement("select");label.append(document.createTextNode(key+" "),select);select.setAttribute("aria-label","Page "+key+" for "+labels.get(b.key));select.replaceChildren(...opts.map(v=>new Option(v,v)));select.value=b[key]||opts[0];select.disabled=(key==="group_span"&&b.group!=="start")||(key==="subgroup"&&!["start","continue"].includes(b.group))||(key==="subgroup_span"&&b.subgroup!=="start");select.addEventListener("change",()=>{pageVisualSnapshot();b[key]=select.value;refreshPageVisual();});li.append(label);}nestedControls(li,b,"Page "+labels.get(b.key),pageVisualSnapshot,refreshPageVisual);blockStyleActions(li,b,"Page "+labels.get(b.key),pageVisualSnapshot,refreshPageVisual);for(const delta of [-1,1]){const button=document.createElement("button");button.type="button";button.textContent=delta<0?"Move up":"Move down";button.setAttribute("aria-label","Page layout "+button.textContent+" "+labels.get(b.key));button.disabled=!editor.allowed(b.key,delta);button.addEventListener("click",()=>editor.move(b.key,delta));li.append(button);}list.append(li);});renderBlockInspector("page");}
el("page-component-new").addEventListener("click",clearPageComponent);
el("page-component-add").addEventListener("click",async()=>{const button=el("page-component-add");if(button.disabled)return;button.disabled=true;try{const session=token,epoch=pageVisualEpoch,index=pageVisualEdit,blocks=pageVisualBlocks,original=blocks[index],count=blocks.length;if(index<0&&count>=maxAuthoredComponents)throw Error("Maximum twelve page components");const rows=el("page-component-rows").value.split("\n").filter(s=>s.trim()).map(s=>{const i=s.indexOf("|");return {label:i<0?s:s.slice(0,i),value:i<0?"":s.slice(i+1)};});const result=await api("/components/preview",{component:el("page-component-type").value,title:el("page-component-title").value,rows});if(epoch!==pageVisualEpoch||!token||session!==token||blocks!==pageVisualBlocks||index!==pageVisualEdit||blocks[index]!==original||blocks.length!==count)return;pageVisualSnapshot();if(index<0)pageVisualBlocks.push(result.config);else pageVisualBlocks[index]=result.config;clearPageComponent();refreshPageVisual();message("Page component saved");}catch(err){message(err.message);}finally{button.disabled=false;}});
el("page-layout-enabled").addEventListener("change",()=>{const previous=builderState("page");previous.enabled=!previous.enabled;pageVisualUndo.push(previous);if(pageVisualUndo.length>30)pageVisualUndo.shift();pageVisualRedo=[];refreshPageVisual();});
el("page-layout-viewport").addEventListener("change",renderPageLayout);
el("page-layout-undo").addEventListener("click",()=>builderHistory("page"));
el("page-layout-redo").addEventListener("click",()=>builderHistory("page",true));
el("page-json-apply").addEventListener("click",async()=>{try{const epoch=pageVisualEpoch,components=el("page-components-config").value.trim(),canvas=el("page-canvas-config").value.trim();const draft={slug:"visual-check",title:"Visual check",body:"Validation only",component_blocks:components?JSON.parse(components):[],canvas:canvas?JSON.parse(canvas):null};const checked=await api("/pages/validate",{page:draft});if(epoch!==pageVisualEpoch||!token)return;loadPageVisual(checked);message("Advanced page JSON applied");}catch(err){message(err.message);}});

el("cargo-read").addEventListener("click",async()=>{try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);data.kind="cargo";el("inventory-results").textContent=JSON.stringify(await api("/inventory/lockfile",data),null,2);}catch(err){message(err.message);}});
el("nuget-read").addEventListener("click",async()=>{try{const form=el("inventory");if(!form.reportValidity())return;const data=Object.fromEntries(new FormData(form));data.resource_id=Number(data.resource_id);data.kind="nuget";el("inventory-results").textContent=JSON.stringify(await api("/inventory/lockfile",data),null,2);}catch(err){message(err.message);}});

let archivedProjects=[];
async function loadArchivedProjects(){const session=token,rows=await api("/projects/archived");if(!token||session!==token)return;archivedProjects=rows;const select=el("archived-projects"),prior=select.value;select.replaceChildren(...rows.map(p=>new Option(p.brief.name,String(p.id))));if(rows.some(p=>String(p.id)===prior))select.value=prior;el("unarchive-project").disabled=!rows.length;el("archive-project").disabled=!currentProject;}
el("archive-project").addEventListener("click",async()=>{if(!currentProject)return;const button=el("archive-project");button.disabled=true;try{await api("/projects/archive",{project_id:currentProject.id,revision:currentProject.revision,archived:true});currentProject=null;await loadProjects();el("saved-projects").dispatchEvent(new Event("change"));message("Saved project archived; revisions preserved");}catch(err){message(err.message);}finally{button.disabled=!currentProject;}});
el("unarchive-project").addEventListener("click",async()=>{const row=archivedProjects.find(p=>String(p.id)===el("archived-projects").value);if(!row)return;const button=el("unarchive-project");button.disabled=true;try{await api("/projects/archive",{project_id:row.id,revision:row.revision,archived:false});await loadProjects();message("Archived project restored to saved projects");}catch(err){message(err.message);}finally{button.disabled=!archivedProjects.length;}});
el("logout").addEventListener("click",()=>{archivedProjects=[];el("archived-projects").replaceChildren();el("archive-project").disabled=true;el("unarchive-project").disabled=true;});

let reusableBlocks=[];
let componentPresetPreviewEpoch=0;
function clearComponentPresetPreview(){componentPresetPreviewEpoch++;const frame=el("component-preset-frame");frame.hidden=true;frame.removeAttribute("srcdoc");el("component-preset-preview-status").textContent="";}
function renderComponentPresetOptions(selected=el("component-presets").value){const q=el("component-preset-search").value.trim().toLowerCase(),rows=reusableBlocks.filter(b=>[b.name,b.block.title,b.block.component].some(v=>v.toLowerCase().includes(q)));const select=el("component-presets");select.replaceChildren(new Option("Choose saved component",""),...rows.map(b=>new Option(b.name,String(b.id))));select.value=rows.some(b=>String(b.id)===String(selected))?String(selected):"";el("component-preset-search-status").textContent=q?rows.length+" matching saved components":"";}
function selectedReusableBlock(){return reusableBlocks.find(b=>String(b.id)===el("component-presets").value);}
function updateReusableControls(){const row=selectedReusableBlock();for(const id of ["component-preset-load","component-preset-page","component-preset-update","component-preset-preview"])el(id).disabled=!row;el("component-preset-remove").disabled=!row||!el("component-preset-confirm").checked;componentClipboardControls();}
async function loadComponentPresets(selected=null){const session=token,rows=await api("/components/presets");if(!token||session!==token)return;clearComponentPresetPreview();reusableBlocks=rows;if(selected!==null)el("component-preset-search").value="";renderComponentPresetOptions(selected??"");el("component-preset-confirm").checked=false;updateReusableControls();}
el("component-preset-search").addEventListener("input",()=>{const previous=selectedReusableBlock();renderComponentPresetOptions();if(previous!==selectedReusableBlock()){clearComponentPresetPreview();el("component-preset-name").value=selectedReusableBlock()?.name||"";el("component-preset-confirm").checked=false;}updateReusableControls();});
el("component-preset-width").addEventListener("change",()=>{const width=el("component-preset-width").value;el("component-preset-frame").style.width=width==="full"?"100%":width+"px";});
el("component-preset-preview").addEventListener("click",async()=>{const row=selectedReusableBlock(),session=token;if(!row||!session)return;clearComponentPresetPreview();const epoch=componentPresetPreviewEpoch;el("component-preset-preview").disabled=true;el("component-preset-preview-status").textContent="Rendering saved component…";try{const result=await api("/components/preview",structuredClone(row.block));if(session!==token||epoch!==componentPresetPreviewEpoch||row!==selectedReusableBlock())return;const frame=el("component-preset-frame");frame.srcdoc=result.html;frame.hidden=false;el("component-preset-preview-status").textContent="Saved component preview ready; project and editor unchanged.";}catch(err){if(session===token&&epoch===componentPresetPreviewEpoch)el("component-preset-preview-status").textContent=err.message;}finally{if(session===token&&epoch===componentPresetPreviewEpoch)updateReusableControls();}});
el("component-presets").addEventListener("change",()=>{clearComponentPresetPreview();el("component-preset-name").value=selectedReusableBlock()?.name||"";el("component-preset-confirm").checked=false;updateReusableControls();});
el("component-preset-confirm").addEventListener("change",updateReusableControls);
function fillReusableBlock(block,page=false){resetLibrarySearch(page?"page-component":"component",block.component);const rows=block.rows.map(r=>r.label+" | "+r.value).join("\n");if(page){clearPageComponent();el("page-component-type").value=block.component;el("page-component-title").value=block.title;el("page-component-rows").value=rows;el("page-component-title").focus();}else{componentEditIndex=-1;const form=el("component-editor");form.elements.namedItem("component").value=block.component;form.elements.namedItem("title").value=block.title;form.elements.namedItem("rows").value=rows;el("component-frame").srcdoc="";form.elements.namedItem("title").focus();}}
el("component-preset-load").addEventListener("click",()=>{const row=selectedReusableBlock();if(row){fillReusableBlock(row.block);message("Preset copied into component editor");}});
el("component-preset-page").addEventListener("click",()=>{const row=selectedReusableBlock();if(row){fillReusableBlock(row.block,true);message("Preset copied into page component editor");}});
async function saveReusable(update){const row=selectedReusableBlock(),session=token;try{if(update&&!row)return;const data={name:el("component-preset-name").value,block:componentBrief()};if(update){data.preset_id=row.id;data.revision=row.revision;}const result=await api("/components/presets/save",data);if(!token||session!==token)return;await loadComponentPresets(result.id);message("Component preset saved");}catch(err){if(session===token)message(err.message);}}
for(const scope of ["home","page"])el("component-preset-insert-"+scope).addEventListener("click",()=>{const row=selectedReusableBlock();if(row)appendComponentCopy(scope,row.block);});
el("component-preset-save").addEventListener("click",()=>saveReusable(false));
el("component-preset-update").addEventListener("click",()=>saveReusable(true));
el("component-preset-remove").addEventListener("click",async()=>{const row=selectedReusableBlock(),session=token;if(!row||!el("component-preset-confirm").checked)return;try{await api("/components/presets/remove",{preset_id:row.id,revision:row.revision});if(!token||session!==token)return;await loadComponentPresets();el("component-preset-name").value="";message("Preset removed; existing project blocks preserved");}catch(err){if(session===token)message(err.message);}});
el("logout").addEventListener("click",()=>{clearComponentPresetPreview();el("component-preset-search").value="";el("component-preset-search-status").textContent="";el("component-preset-width").value="full";el("component-preset-frame").style.width="100%";reusableBlocks=[];el("component-presets").replaceChildren(new Option("Choose saved component",""));el("component-preset-name").value="";el("component-preset-confirm").checked=false;updateReusableControls();});


let reusableSections=[],sectionSelectionSource=null,sectionSelectionBlocks=[],sectionSelection=new Set();
function refreshSectionSelection(reset=false){
 const page=el("section-preset-source").value==="page",source=page?pageVisualBlocks:projectComponents,subset=el("section-preset-subset").checked,panel=el("section-preset-selection");
 const changed=reset||sectionSelectionSource!==page||source.length!==sectionSelectionBlocks.length||source.some((block,i)=>block!==sectionSelectionBlocks[i]);
 panel.hidden=!subset;
 if(changed){
  if(reset||sectionSelectionSource!==page)sectionSelection.clear();
  else sectionSelection=new Set(source.filter(block=>sectionSelection.has(block)));
  sectionSelectionSource=page;sectionSelectionBlocks=[...source];panel.replaceChildren();
  source.forEach((block,i)=>{
   const label=document.createElement("label"),check=document.createElement("input");
   check.type="checkbox";check.checked=sectionSelection.has(block);
   check.setAttribute("aria-label","Capture component "+(i+1)+": "+block.title);
   check.addEventListener("change",()=>{if(check.checked)sectionSelection.add(block);else sectionSelection.delete(block);refreshSectionSelection();});
   label.append(check,document.createTextNode(" "+block.title+" ("+block.component+")"));panel.append(label);
  });
 }
 const count=subset?source.filter(block=>sectionSelection.has(block)).length:source.length;
 el("section-preset-selection-status").textContent=count+" of "+source.length+" components will be captured; select two to twelve.";
}
el("section-preset-source").addEventListener("change",()=>refreshSectionSelection(true));
el("section-preset-subset").addEventListener("change",()=>refreshSectionSelection(true));
function renderSectionPresetOptions(selected=el("section-presets").value){const q=el("section-preset-search").value.trim().toLowerCase(),rows=reusableSections.filter(row=>[row.name,...row.section.blocks.flatMap(b=>[b.title,b.component])].some(v=>v.toLowerCase().includes(q)));const select=el("section-presets");select.replaceChildren(new Option("Choose saved section",""),...rows.map(row=>new Option(row.name,String(row.id))));select.value=rows.some(row=>String(row.id)===String(selected))?String(selected):"";el("section-preset-search-status").textContent=q?rows.length+" matching saved sections":"";}
function chosenSection(){return reusableSections.find(row=>String(row.id)===el("section-presets").value);}
let sectionPreviewEpoch=0,sectionPreviewThemeKey=null;
function sectionPreviewTheme(){return el("section-preview-project-theme").checked?{accent:el("generator").elements.namedItem("accent").value,design:designBrief()}:null;}
function invalidateSectionTheme(){if(sectionPreviewThemeKey!==null&&sectionPreviewThemeKey!==JSON.stringify(sectionPreviewTheme())){clearSectionPreview();sectionControls();el("section-preview-status").textContent="Design changed; preview again.";}}
el("section-preview-project-theme").addEventListener("change",invalidateSectionTheme);
for(const event of ["input","change"])el("generator").addEventListener(event,invalidateSectionTheme);
el("design-presets").addEventListener("change",invalidateSectionTheme);
for(const id of ["saved-projects","restore-revision","apply-plan","apply-starter"])el(id).addEventListener(id==="saved-projects"?"change":"click",invalidateSectionTheme);
function clearSectionPreview(){sectionPreviewEpoch++;sectionPreviewThemeKey=null;const frame=el("section-preview-frame");frame.hidden=true;frame.removeAttribute("srcdoc");el("section-preview-status").textContent="";}
function sectionControls(){const row=chosenSection();for(const id of ["section-preset-update","section-preset-home","section-preset-page","section-preset-preview"])el(id).disabled=!row;el("section-preset-remove").disabled=!row||!el("section-preset-confirm").checked;}
el("section-preview-width").addEventListener("change",()=>{const width=el("section-preview-width").value;el("section-preview-frame").style.width=width==="full"?"100%":width+"px";});
el("section-preset-preview").addEventListener("click",async()=>{
 const row=chosenSection(),session=token;if(!row||!session)return;
 clearSectionPreview();const epoch=sectionPreviewEpoch,button=el("section-preset-preview"),theme=sectionPreviewTheme();sectionPreviewThemeKey=JSON.stringify(theme);button.disabled=true;
 el("section-preview-status").textContent="Rendering saved snapshot…";
 try{
  const result=await api("/sections/preview",{section:structuredClone(row.section),theme});
  if(token!==session||sectionPreviewEpoch!==epoch||chosenSection()!==row)return;
  if(sectionPreviewThemeKey!==JSON.stringify(sectionPreviewTheme())){invalidateSectionTheme();return;}
  const frame=el("section-preview-frame");frame.srcdoc=result.html;frame.hidden=false;
  el("section-preview-status").textContent="Saved section preview ready; project unchanged.";
 }catch(err){if(token===session&&sectionPreviewEpoch===epoch)el("section-preview-status").textContent=err.message;}
 finally{if(token===session&&sectionPreviewEpoch===epoch)sectionControls();}
});
async function loadSectionPresets(selected=null){const session=token,rows=await api("/sections/presets");if(!token||session!==token)return;clearSectionPreview();reusableSections=rows;if(selected!==null)el("section-preset-search").value="";renderSectionPresetOptions(selected??"");el("section-preset-confirm").checked=false;sectionControls();}
function captureSection(page){
    const source=page?pageVisualBlocks:projectComponents,subset=el("section-preset-subset").checked;
    refreshSectionSelection();
    const indexes=source.map((block,i)=>({block,i})).filter(({block})=>!subset||sectionSelection.has(block));
    const blocks=structuredClone(indexes.map(({block})=>block));
    if(blocks.length<2||blocks.length>maxAuthoredComponents)throw Error("Save two to twelve authored components");
    const remap=new Map(indexes.map(({i},n)=>["component:"+i,"component:"+n]));
    const enabled=el(page?"page-layout-enabled":"canvas-enabled").checked;
    let canvas=blocks.map((_,i)=>({key:"component:"+i,span:"full"}));
    if(enabled){
        if(page)normalizePageVisual();else syncCanvas(false);
        function prune(nodes){return nodes.flatMap(node=>{if(node.block)return remap.has(node.block.key)?[{block:{...node.block,key:remap.get(node.block.key)}}]:[];const children=prune(node.children);return children.length?[{...node,children}]:[];});}
        canvas=flattenLayoutTree(prune(layoutTree(page?pageVisualLayout:canvasState)));
    }
    return {blocks,canvas};
}
function insertSection(page){
    const row=chosenSection();if(!row)return;
    const {blocks,canvas}=structuredClone(row.section),target=page?pageVisualBlocks:projectComponents,start=target.length;
    if(start+blocks.length>maxAuthoredComponents)throw Error("Insertion would exceed twelve components; existing blocks unchanged");
    const remapped=canvas.map(b=>({...b,key:"component:"+(start+Number(b.key.slice(10)))}));
    let placed=null;
    const position=el("section-insertion-position").value;
    if(position==="after"||position==="before"){
        if(!el(page?"page-layout-enabled":"canvas-enabled").checked)throw Error("Enable custom layout and select a block first");
        const tree=layoutTree(page?pageVisualLayout:canvasState),insert=layoutTree(remapped),key=inspectorSelection[page?"page":"home"];
        function place(nodes,depth=0){
            const index=nodes.findIndex(node=>node.block?.key===key);
            if(index>=0){
                if(depth+Math.max(0,...insert.map(layerGroupDepth))>8)throw Error("Insertion would exceed eight group levels; existing blocks unchanged");
                nodes.splice(index+(position==="after"?1:0),0,...insert);return true;
            }
            return nodes.some(node=>node.children&&place(node.children,depth+1));
        }
        if(!place(tree))throw Error("Select a block on the target layout map first");
        placed=flattenLayoutTree(tree);
    }
    if(page){
        pageVisualSnapshot();if(!el("page-layout-enabled").checked)pageVisualLayout=[];
        normalizePageVisual();
        pageVisualEpoch++;pageVisualBlocks.push(...blocks);if(placed)pageVisualLayout=placed;else pageVisualLayout.push(...remapped);el("page-layout-enabled").checked=true;
        clearPageComponent();refreshPageVisual();
    }else{
        rememberCanvas();if(!el("canvas-enabled").checked){canvasState=canvasKeys().size?Array.from(canvasKeys().keys(),key=>({key,span:"full"})):[];}
        syncCanvas(false);
        projectComponents.push(...blocks);if(placed)canvasState=placed;else canvasState.push(...remapped);el("canvas-enabled").checked=true;
        componentEditIndex=-1;renderProjectComponents();queuePreview();
    }
    message("Section copied; existing components preserved");
}
async function saveSection(update){const row=chosenSection(),session=token;try{if(update&&!row)return;const data={name:el("section-preset-name").value,section:captureSection(el("section-preset-source").value==="page")};if(update){data.preset_id=row.id;data.revision=row.revision;}const result=await api("/sections/presets/save",data);if(!token||session!==token)return;await loadSectionPresets(result.id);message("Section preset saved");}catch(err){if(session===token)message(err.message);}}
el("section-preset-search").addEventListener("input",()=>{const prior=chosenSection();renderSectionPresetOptions();if(prior!==chosenSection()){clearSectionPreview();el("section-preset-name").value=chosenSection()?.name||"";el("section-preset-confirm").checked=false;}sectionControls();});
el("section-presets").addEventListener("change",()=>{clearSectionPreview();el("section-preset-name").value=chosenSection()?.name||"";el("section-preset-confirm").checked=false;sectionControls();});
el("section-preset-confirm").addEventListener("change",sectionControls);
el("section-preset-save").addEventListener("click",()=>saveSection(false));
el("section-preset-update").addEventListener("click",()=>saveSection(true));
el("section-preset-home").addEventListener("click",()=>{try{insertSection(false);}catch(err){message(err.message);}});
el("section-preset-page").addEventListener("click",()=>{try{insertSection(true);}catch(err){message(err.message);}});
el("section-preset-remove").addEventListener("click",async()=>{const row=chosenSection(),session=token;if(!row||!el("section-preset-confirm").checked)return;try{await api("/sections/presets/remove",{preset_id:row.id,revision:row.revision});if(!token||session!==token)return;await loadSectionPresets();el("section-preset-name").value="";message("Section preset removed; copies preserved");}catch(err){if(session===token)message(err.message);}});
el("logout").addEventListener("click",()=>{clearSectionPreview();el("section-preview-project-theme").checked=false;el("section-preview-width").value="full";el("section-preview-frame").style.width="100%";reusableSections=[];el("section-preset-search").value="";el("section-preset-search-status").textContent="";el("section-presets").replaceChildren(new Option("Choose saved section",""));el("section-preset-name").value="";el("section-preset-confirm").checked=false;el("section-preset-subset").checked=false;el("section-insertion-position").value="append";refreshSectionSelection(true);sectionControls();});


function renderStylePresetOptions(selected=el("style-presets").value){const q=el("style-preset-search").value.trim().toLowerCase(),rows=stylePresets.filter(row=>[row.name,...Object.entries(row.style).flat().map(String)].some(v=>v.toLowerCase().includes(q)));const select=el("style-presets");select.replaceChildren(new Option("Choose saved style",""),...rows.map(row=>new Option(row.name,String(row.id))));select.value=rows.some(row=>String(row.id)===String(selected))?String(selected):"";el("style-preset-search-status").textContent=q?rows.length+" matching saved styles":"";}
function selectedStylePreset(){return stylePresets.find(row=>String(row.id)===el("style-presets").value);}
function stylePresetControls(){
 const row=selectedStylePreset();
 el("style-preset-save").disabled=!blockStyleClipboard;
 el("style-preset-update").disabled=!row||!blockStyleClipboard;
 el("style-preset-load").disabled=!row;
 el("style-preset-remove").disabled=!row||!el("style-preset-confirm").checked;
 el("style-preset-summary").textContent=(blockStyleClipboard?"Clipboard ready. ":"Clipboard empty. ")+(row?Object.entries(row.style).map(([k,v])=>k+": "+v).join(" · ")||"Default style":"No saved style selected");
}
async function loadStylePresets(selected=null){
 const session=token,rows=await api("/styles/presets");if(!token||session!==token)return;
 stylePresets=rows;if(selected!==null)el("style-preset-search").value="";renderStylePresetOptions(selected??"");
 el("style-preset-confirm").checked=false;stylePresetControls();
}
async function saveStylePreset(update){
 const row=selectedStylePreset(),session=token;
 if(!blockStyleClipboard||(update&&!row))return;
 try{const data={name:el("style-preset-name").value,style:structuredClone(blockStyleClipboard)};
 if(update){data.preset_id=row.id;data.revision=row.revision;}
 const result=await api("/styles/presets/save",data);if(!token||session!==token)return;await loadStylePresets(result.id);message("Block style saved");}catch(err){if(session===token)message(err.message);}
}
el("style-preset-search").addEventListener("input",()=>{const prior=selectedStylePreset();renderStylePresetOptions();if(prior!==selectedStylePreset()){el("style-preset-name").value=selectedStylePreset()?.name||"";el("style-preset-confirm").checked=false;}stylePresetControls();});
el("style-presets").addEventListener("change",()=>{el("style-preset-name").value=selectedStylePreset()?.name||"";el("style-preset-confirm").checked=false;stylePresetControls();});
el("style-preset-confirm").addEventListener("change",stylePresetControls);
el("style-preset-save").addEventListener("click",()=>saveStylePreset(false));
el("style-preset-update").addEventListener("click",()=>saveStylePreset(true));
el("style-preset-load").addEventListener("click",()=>{const row=selectedStylePreset();if(row){blockStyleClipboard=structuredClone(row.style);updateStyleClipboard();message("Saved style loaded to clipboard");}});
el("style-preset-remove").addEventListener("click",async()=>{const row=selectedStylePreset(),session=token;if(!row||!el("style-preset-confirm").checked)return;try{await api("/styles/presets/remove",{preset_id:row.id,revision:row.revision});if(!token||session!==token)return;await loadStylePresets();el("style-preset-name").value="";message("Saved style removed; existing blocks preserved");}catch(err){if(session===token)message(err.message);}});
el("logout").addEventListener("click",()=>{stylePresets=[];el("style-preset-search").value="";el("style-preset-search-status").textContent="";el("style-presets").replaceChildren(new Option("Choose saved style",""));el("style-preset-name").value="";el("style-preset-confirm").checked=false;stylePresetControls();});
