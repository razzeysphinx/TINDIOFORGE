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
 const rows=await api("/catalog?q="+encodeURIComponent(q));el("rows").replaceChildren();
 for(const row of rows){const tr=document.createElement("tr");for(const value of [row.id+' · '+row.name,row.category,row.sha,row.license,row.status]){const td=document.createElement("td");td.textContent=value;tr.append(td);}el("rows").append(tr);}
 message(rows.length+" resource versions");
}
bind("login",async data=>{token=(await api("/login",data)).token;el("login").reset();const who=await api("/identity");el("identity").textContent=who.username+" · "+who.role;el("signin").hidden=true;el("workspace").hidden=false;el("admin").hidden=who.role!=="admin";await search();});
bind("search",data=>search(data.q));
bind("register",async data=>{await api("/resources",data);el("register").reset();await search();});
el("logout").addEventListener("click",async()=>{try{await api("/logout",{});}catch(err){message(err.message);}finally{token="";el("rows").replaceChildren();el("identity").textContent="";el("workspace").hidden=true;el("signin").hidden=false;}});

bind("review",async data=>{data.resource_id=Number(data.resource_id);data.approve=data.approve==="true";await api("/review",data);el("review").reset();await search();});
