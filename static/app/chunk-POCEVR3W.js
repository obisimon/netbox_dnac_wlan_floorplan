import{A as se,a as L,b as R,c as z,d as U,e as H,f as $,g as q,h as X,i as W,j as J,k as K,l as Q,m as Y,n as Z,o as ee,p as te,q as ae,r as ne,s as ie,t as re,u as oe,v as de,w as le,x as me,z as ce}from"./chunk-BWYD6GDY.js";import{a as pe}from"./chunk-6LHNQD34.js";import{Da as l,Db as j,Fb as d,Gb as E,Hb as _,La as y,Ma as O,Na as w,Vb as u,Z as N,Za as C,_ as T,_a as x,a as k,aa as v,b as P,bb as D,cb as F,db as c,eb as o,fb as i,gb as g,hb as V,ib as B,o as S,oc as G,pa as b,pb as f,sb as I,tb as M}from"./chunk-KOU57TP4.js";var _e=["*"];var Se=[[["","mat-card-avatar",""],["","matCardAvatar",""]],[["mat-card-title"],["mat-card-subtitle"],["","mat-card-title",""],["","mat-card-subtitle",""],["","matCardTitle",""],["","matCardSubtitle",""]],"*"],we=["[mat-card-avatar], [matCardAvatar]",`mat-card-title, mat-card-subtitle,
      [mat-card-title], [mat-card-subtitle],
      [matCardTitle], [matCardSubtitle]`,"*"],De=new T("MAT_CARD_CONFIG"),ue=(()=>{class n{appearance;constructor(){let a=v(De,{optional:!0});this.appearance=a?.appearance||"raised"}static \u0275fac=function(e){return new(e||n)};static \u0275cmp=y({type:n,selectors:[["mat-card"]],hostAttrs:[1,"mat-mdc-card","mdc-card"],hostVars:8,hostBindings:function(e,r){e&2&&j("mat-mdc-card-outlined",r.appearance==="outlined")("mdc-card--outlined",r.appearance==="outlined")("mat-mdc-card-filled",r.appearance==="filled")("mdc-card--filled",r.appearance==="filled")},inputs:{appearance:"appearance"},exportAs:["matCard"],ngContentSelectors:_e,decls:1,vars:0,template:function(e,r){e&1&&(I(),M(0))},styles:[`.mat-mdc-card {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  position: relative;
  border-style: solid;
  border-width: 0;
  background-color: var(--mat-card-elevated-container-color, var(--mat-sys-surface-container-low));
  border-color: var(--mat-card-elevated-container-color, var(--mat-sys-surface-container-low));
  border-radius: var(--mat-card-elevated-container-shape, var(--mat-sys-corner-medium));
  box-shadow: var(--mat-card-elevated-container-elevation, var(--mat-sys-level1));
}
.mat-mdc-card::after {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  border: solid 1px transparent;
  content: "";
  display: block;
  pointer-events: none;
  box-sizing: border-box;
  border-radius: var(--mat-card-elevated-container-shape, var(--mat-sys-corner-medium));
}

.mat-mdc-card-outlined {
  background-color: var(--mat-card-outlined-container-color, var(--mat-sys-surface));
  border-radius: var(--mat-card-outlined-container-shape, var(--mat-sys-corner-medium));
  border-width: var(--mat-card-outlined-outline-width, 1px);
  border-color: var(--mat-card-outlined-outline-color, var(--mat-sys-outline-variant));
  box-shadow: var(--mat-card-outlined-container-elevation, var(--mat-sys-level0));
}
.mat-mdc-card-outlined::after {
  border: none;
}

.mat-mdc-card-filled {
  background-color: var(--mat-card-filled-container-color, var(--mat-sys-surface-container-highest));
  border-radius: var(--mat-card-filled-container-shape, var(--mat-sys-corner-medium));
  box-shadow: var(--mat-card-filled-container-elevation, var(--mat-sys-level0));
}

.mdc-card__media {
  position: relative;
  box-sizing: border-box;
  background-repeat: no-repeat;
  background-position: center;
  background-size: cover;
}
.mdc-card__media::before {
  display: block;
  content: "";
}
.mdc-card__media:first-child {
  border-top-left-radius: inherit;
  border-top-right-radius: inherit;
}
.mdc-card__media:last-child {
  border-bottom-left-radius: inherit;
  border-bottom-right-radius: inherit;
}

.mat-mdc-card-actions {
  display: flex;
  flex-direction: row;
  align-items: center;
  box-sizing: border-box;
  min-height: 52px;
  padding: 8px;
}

.mat-mdc-card-title {
  font-family: var(--mat-card-title-text-font, var(--mat-sys-title-large-font));
  line-height: var(--mat-card-title-text-line-height, var(--mat-sys-title-large-line-height));
  font-size: var(--mat-card-title-text-size, var(--mat-sys-title-large-size));
  letter-spacing: var(--mat-card-title-text-tracking, var(--mat-sys-title-large-tracking));
  font-weight: var(--mat-card-title-text-weight, var(--mat-sys-title-large-weight));
}

.mat-mdc-card-subtitle {
  color: var(--mat-card-subtitle-text-color, var(--mat-sys-on-surface));
  font-family: var(--mat-card-subtitle-text-font, var(--mat-sys-title-medium-font));
  line-height: var(--mat-card-subtitle-text-line-height, var(--mat-sys-title-medium-line-height));
  font-size: var(--mat-card-subtitle-text-size, var(--mat-sys-title-medium-size));
  letter-spacing: var(--mat-card-subtitle-text-tracking, var(--mat-sys-title-medium-tracking));
  font-weight: var(--mat-card-subtitle-text-weight, var(--mat-sys-title-medium-weight));
}

.mat-mdc-card-title,
.mat-mdc-card-subtitle {
  display: block;
  margin: 0;
}
.mat-mdc-card-avatar ~ .mat-mdc-card-header-text .mat-mdc-card-title,
.mat-mdc-card-avatar ~ .mat-mdc-card-header-text .mat-mdc-card-subtitle {
  padding: 16px 16px 0;
}

.mat-mdc-card-header {
  display: flex;
  padding: 16px 16px 0;
}

.mat-mdc-card-content {
  display: block;
  padding: 0 16px;
}
.mat-mdc-card-content:first-child {
  padding-top: 16px;
}
.mat-mdc-card-content:last-child {
  padding-bottom: 16px;
}

.mat-mdc-card-title-group {
  display: flex;
  justify-content: space-between;
  width: 100%;
}

.mat-mdc-card-avatar {
  height: 40px;
  width: 40px;
  border-radius: 50%;
  flex-shrink: 0;
  margin-bottom: 16px;
  object-fit: cover;
}
.mat-mdc-card-avatar ~ .mat-mdc-card-header-text .mat-mdc-card-subtitle,
.mat-mdc-card-avatar ~ .mat-mdc-card-header-text .mat-mdc-card-title {
  line-height: normal;
}

.mat-mdc-card-sm-image {
  width: 80px;
  height: 80px;
}

.mat-mdc-card-md-image {
  width: 112px;
  height: 112px;
}

.mat-mdc-card-lg-image {
  width: 152px;
  height: 152px;
}

.mat-mdc-card-xl-image {
  width: 240px;
  height: 240px;
}

.mat-mdc-card-subtitle ~ .mat-mdc-card-title,
.mat-mdc-card-title ~ .mat-mdc-card-subtitle,
.mat-mdc-card-header .mat-mdc-card-header-text .mat-mdc-card-title,
.mat-mdc-card-header .mat-mdc-card-header-text .mat-mdc-card-subtitle,
.mat-mdc-card-title-group .mat-mdc-card-title,
.mat-mdc-card-title-group .mat-mdc-card-subtitle {
  padding-top: 0;
}

.mat-mdc-card-content > :last-child:not(.mat-mdc-card-footer) {
  margin-bottom: 0;
}

.mat-mdc-card-actions-align-end {
  justify-content: flex-end;
}
`],encapsulation:2,changeDetection:0})}return n})(),ge=(()=>{class n{static \u0275fac=function(e){return new(e||n)};static \u0275dir=w({type:n,selectors:[["mat-card-title"],["","mat-card-title",""],["","matCardTitle",""]],hostAttrs:[1,"mat-mdc-card-title"]})}return n})();var fe=(()=>{class n{static \u0275fac=function(e){return new(e||n)};static \u0275dir=w({type:n,selectors:[["mat-card-content"]],hostAttrs:[1,"mat-mdc-card-content"]})}return n})(),he=(()=>{class n{static \u0275fac=function(e){return new(e||n)};static \u0275dir=w({type:n,selectors:[["mat-card-subtitle"],["","mat-card-subtitle",""],["","matCardSubtitle",""]],hostAttrs:[1,"mat-mdc-card-subtitle"]})}return n})();var ve=(()=>{class n{static \u0275fac=function(e){return new(e||n)};static \u0275cmp=y({type:n,selectors:[["mat-card-header"]],hostAttrs:[1,"mat-mdc-card-header"],ngContentSelectors:we,decls:4,vars:0,consts:[[1,"mat-mdc-card-header-text"]],template:function(e,r){e&1&&(I(Se),M(0),V(1,"div",0),M(2,1),B(),M(3,2))},encapsulation:2,changeDetection:0})}return n})();var be=(()=>{class n{static \u0275fac=function(e){return new(e||n)};static \u0275mod=O({type:n});static \u0275inj=N({imports:[L]})}return n})();var A=(n,t)=>t.id;function Ie(n,t){if(n&1&&(o(0,"mat-option",11),d(1),i()),n&2){let a=t.$implicit;c("value",a.id),l(),E(a.name)}}function Ee(n,t){n&1&&(o(0,"mat-hint"),d(1,"Load floors first."),i())}function Ae(n,t){if(n&1&&(o(0,"mat-option",11),d(1),i()),n&2){let a=t.$implicit;c("value",a.id),l(),_(" ",a.name," ")}}function ke(n,t){n&1&&(o(0,"mat-hint"),d(1,"No building for this site."),i())}function Pe(n,t){if(n&1&&(o(0,"mat-option",11),d(1),i()),n&2){let a=t.$implicit;c("value",a.id),l(),E(a.name)}}function Ne(n,t){n&1&&(o(0,"mat-hint"),d(1,"No floor for this building."),i())}function Te(n,t){if(n&1&&(o(0,"ob-alert",27),d(1),i()),n&2){let a=t;c("type",a.type),l(),_(" ",a.text," ")}}var ye=class n{api=v(pe);fb=v(Z);form=this.fb.group({host:["",X.required],username:[""],password:[""],search:[""],siteId:[""],buildingId:[""],floorId:[""],scope:this.fb.control("floor"),apMode:this.fb.control("both"),landscape:[!1]});formValue=R(this.form.valueChanges,{initialValue:this.form.getRawValue()});sites=b([]);loading=b(!1);generating=b(!1);message=b(null);filteredSites=u(()=>Oe(this.sites(),this.formValue().search));selectedSite=u(()=>{let t=this.formValue().siteId,a=this.filteredSites();return a.find(e=>e.id===t)??a[0]??null});buildings=u(()=>this.selectedSite()?.buildings??[]);selectedBuilding=u(()=>{let t=this.formValue().buildingId,a=this.buildings();return a.find(e=>e.id===t)??a[0]??null});floors=u(()=>this.selectedBuilding()?.floors??[]);selectedFloor=u(()=>{let t=this.formValue().floorId,a=this.floors();return a.find(e=>e.id===t)??a[0]??null});canGenerate=u(()=>{switch(this.formValue().scope){case"site":return this.selectedSite()!==null;case"building":return this.selectedBuilding()!==null;default:return this.selectedFloor()!==null}});async ngOnInit(){try{let t=await S(this.api.getConfig());this.form.patchValue({host:t.defaultHost,username:t.defaultUsername})}catch{}}onSiteChange(t){let e=this.filteredSites().find(r=>r.id===t)?.buildings[0];this.form.patchValue({siteId:t,buildingId:e?.id??"",floorId:e?.floors[0]?.id??""})}onBuildingChange(t){let a=this.buildings().find(e=>e.id===t);this.form.patchValue({buildingId:t,floorId:a?.floors[0]?.id??""})}onFloorChange(t){this.form.patchValue({floorId:t})}async loadFloors(){if(!this.loading()){this.loading.set(!0),this.message.set(null);try{let t=await S(this.api.loadFloors(this.credentials())),a=t.tree??[];this.sites.set(a);let e=a[0],r=e?.buildings[0];this.form.patchValue({search:"",siteId:e?.id??"",buildingId:r?.id??"",floorId:r?.floors[0]?.id??""});let m=a.reduce((p,h)=>p+h.buildings.length,0),s=a.reduce((p,h)=>p+h.buildings.reduce((Ce,xe)=>Ce+xe.floors.length,0),0);this.message.set({type:"success",text:`${a.length} site(s), ${m} building(s), ${s} floor(s) loaded`+(t.mock?" (mock data).":".")})}catch(t){this.message.set({type:"error",text:await this.describeError(t,"Failed to load floors.")})}finally{this.loading.set(!1)}}}async generate(){if(!(!this.canGenerate()||this.generating())){this.generating.set(!0),this.message.set({type:"info",text:"Generating PDF\u2026"});try{let t=this.formValue(),a=P(k({},this.credentials()),{scope:t.scope,floorId:this.selectedFloor()?.id??"",buildingId:this.selectedBuilding()?.id??"",siteId:this.selectedSite()?.id??"",apMode:t.apMode,landscape:t.landscape}),e=await S(this.api.generate(a));if(!e.body)throw new Error("The server returned an empty PDF.");this.download(e.body,Ve(e.headers.get("Content-Disposition"))),this.message.set({type:"success",text:"PDF generated and downloaded."})}catch(t){this.message.set({type:"error",text:await this.describeError(t,"Generation failed.")})}finally{this.generating.set(!1)}}}credentials(){let t=this.form.getRawValue();return{host:t.host.trim(),username:t.username.trim(),password:t.password}}download(t,a){let e=URL.createObjectURL(t),r=document.createElement("a");r.href=e,r.download=a,document.body.appendChild(r),r.click(),r.remove(),URL.revokeObjectURL(e)}async describeError(t,a){if(t instanceof G){let e=t.error;if(e instanceof Blob)try{let r=JSON.parse(await e.text());if(r.error)return r.error}catch{}else if(e!==null&&typeof e=="object"&&"error"in e){let r=e.error;if(typeof r=="string")return r}return t.message||a}return t instanceof Error&&t.message?t.message:a}static \u0275fac=function(a){return new(a||n)};static \u0275cmp=y({type:n,selectors:[["app-floorplan"]],decls:89,vars:15,consts:[[1,"page"],["appearance","outlined",1,"card"],[1,"form",3,"ngSubmit","formGroup"],["appearance","outline",1,"full"],["matInput","","formControlName","host","placeholder","dnac1.svz.admin.ch","autocomplete","off"],[1,"grid"],["appearance","outline"],["matInput","","formControlName","username","autocomplete","username"],["matInput","","type","password","formControlName","password","autocomplete","current-password"],["matInput","","formControlName","search","placeholder","e.g. AARBAH29, Geb29, OG_03","autocomplete","off"],[3,"selectionChange","value","disabled"],[3,"value"],["formControlName","apMode"],["value","both"],["value","deployed"],["value","planned"],["formControlName","scope"],["value","floor"],["value","building"],["value","site"],[1,"legend"],[1,"dot","deployed"],[1,"dot","planned"],["formControlName","landscape"],[1,"actions"],["mat-stroked-button","","type","button",3,"click","disabled"],["mat-flat-button","","color","primary","type","button",3,"click","disabled"],[1,"message",3,"type"]],template:function(a,e){if(a&1&&(o(0,"section",0)(1,"mat-card",1)(2,"mat-card-header")(3,"mat-card-title"),d(4,"Export a floorplan"),i(),o(5,"mat-card-subtitle"),d(6," Download a PDF with the floor plan and the positions of deployed and/or planned access points. "),i()(),o(7,"mat-card-content")(8,"form",2),f("ngSubmit",function(){return e.generate()}),o(9,"mat-form-field",3)(10,"mat-label"),d(11,"Catalyst Center host"),i(),g(12,"input",4),o(13,"mat-hint"),d(14," Use "),o(15,"code"),d(16,"mock"),i(),d(17," to generate a sample PDF without a live Catalyst Center. "),i()(),o(18,"div",5)(19,"mat-form-field",6)(20,"mat-label"),d(21,"Username"),i(),g(22,"input",7),i(),o(23,"mat-form-field",6)(24,"mat-label"),d(25,"Password"),i(),g(26,"input",8),i()(),o(27,"mat-form-field",3)(28,"mat-label"),d(29,"Search site, building or floor"),i(),g(30,"input",9),i(),o(31,"mat-form-field",6)(32,"mat-label"),d(33,"Site"),i(),o(34,"mat-select",10),f("selectionChange",function(m){return e.onSiteChange(m.value)}),D(35,Ie,2,2,"mat-option",11,A),i(),C(37,Ee,2,0,"mat-hint"),i(),o(38,"div",5)(39,"mat-form-field",6)(40,"mat-label"),d(41,"Building"),i(),o(42,"mat-select",10),f("selectionChange",function(m){return e.onBuildingChange(m.value)}),D(43,Ae,2,2,"mat-option",11,A),i(),C(45,ke,2,0,"mat-hint"),i(),o(46,"mat-form-field",6)(47,"mat-label"),d(48,"Floor"),i(),o(49,"mat-select",10),f("selectionChange",function(m){return e.onFloorChange(m.value)}),D(50,Pe,2,2,"mat-option",11,A),i(),C(52,Ne,2,0,"mat-hint"),i()(),o(53,"div",5)(54,"mat-form-field",6)(55,"mat-label"),d(56,"Access points"),i(),o(57,"mat-select",12)(58,"mat-option",13),d(59,"Deployed + planned"),i(),o(60,"mat-option",14),d(61,"Deployed only"),i(),o(62,"mat-option",15),d(63,"Planned only"),i()()(),o(64,"mat-form-field",6)(65,"mat-label"),d(66,"Scope"),i(),o(67,"mat-select",16)(68,"mat-option",17),d(69,"Single floor"),i(),o(70,"mat-option",18),d(71,"Whole building"),i(),o(72,"mat-option",19),d(73,"Whole site"),i()()()(),o(74,"div",20)(75,"span"),g(76,"span",21),d(77,"Deployed AP"),i(),o(78,"span"),g(79,"span",22),d(80,"Planned AP"),i(),o(81,"mat-checkbox",23),d(82," Landscape PDF "),i()(),o(83,"div",24)(84,"button",25),f("click",function(){return e.loadFloors()}),d(85),i(),o(86,"button",26),f("click",function(){return e.generate()}),d(87),i()()(),C(88,Te,2,2,"ob-alert",27),i()()()),a&2){let r,m,s,p;l(8),c("formGroup",e.form),l(26),c("value",((r=e.selectedSite())==null?null:r.id)??"")("disabled",!e.filteredSites().length),l(),F(e.filteredSites()),l(2),x(e.filteredSites().length?-1:37),l(5),c("value",((m=e.selectedBuilding())==null?null:m.id)??"")("disabled",!e.buildings().length),l(),F(e.buildings()),l(2),x(e.buildings().length?-1:45),l(4),c("value",((s=e.selectedFloor())==null?null:s.id)??"")("disabled",!e.floors().length),l(),F(e.floors()),l(2),x(e.floors().length?-1:52),l(32),c("disabled",e.loading()),l(),_(" ",e.loading()?"Loading\u2026":"Load floors"," "),l(),c("disabled",!e.canGenerate()||e.generating()),l(),_(" ",e.generating()?"Generating\u2026":"Generate PDF"," "),l(),x((p=e.message())?88:-1,p)}},dependencies:[ee,K,q,W,J,Y,Q,de,oe,be,ue,fe,ve,he,ge,ae,te,$,H,z,U,me,le,re,ie,ne,se,ce],styles:[".page[_ngcontent-%COMP%]{max-width:760px;margin:0 auto;padding:24px 16px 56px}.card[_ngcontent-%COMP%]{border-radius:4px}.form[_ngcontent-%COMP%]{display:flex;flex-direction:column;gap:4px;margin-top:16px}.grid[_ngcontent-%COMP%]{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 16px}.full[_ngcontent-%COMP%]{width:100%}.legend[_ngcontent-%COMP%]{display:flex;align-items:center;gap:20px;flex-wrap:wrap;margin:4px 0 16px;font-size:.875rem;color:#2f4356}.legend[_ngcontent-%COMP%]   mat-checkbox[_ngcontent-%COMP%]{margin-left:auto}.dot[_ngcontent-%COMP%]{display:inline-block;width:12px;height:12px;margin-right:6px;border-radius:50%;vertical-align:middle}.dot.deployed[_ngcontent-%COMP%]{background:#2e7d32}.dot.planned[_ngcontent-%COMP%]{background:#e67e22}.actions[_ngcontent-%COMP%]{display:flex;justify-content:flex-end;gap:12px;flex-wrap:wrap}.message[_ngcontent-%COMP%]{display:block;margin-top:16px}code[_ngcontent-%COMP%]{padding:1px 4px;border-radius:3px;background:#f0f4f7}@media(max-width:640px){.grid[_ngcontent-%COMP%]{grid-template-columns:1fr}.legend[_ngcontent-%COMP%]   mat-checkbox[_ngcontent-%COMP%]{margin-left:0}.actions[_ngcontent-%COMP%]{flex-direction:column-reverse}.actions[_ngcontent-%COMP%]   button[_ngcontent-%COMP%]{width:100%}}"],changeDetection:0})};function Oe(n,t){let a=t.trim().toLowerCase();if(!a)return n;let e=[];for(let r of n){if((r.name??"").toLowerCase().includes(a)){e.push(r);continue}let m=[];for(let s of r.buildings){if((s.name??"").toLowerCase().includes(a)){m.push(s);continue}let p=s.floors.filter(h=>(h.name??"").toLowerCase().includes(a));p.length&&m.push({id:s.id,name:s.name,floors:p})}m.length&&e.push({id:r.id,name:r.name,buildings:m})}return e}function Ve(n){let t=/filename\*=UTF-8''(.+)/.exec(n??"");return t?decodeURIComponent(t[1]):"floorplan.pdf"}export{ye as FloorplanComponent};
