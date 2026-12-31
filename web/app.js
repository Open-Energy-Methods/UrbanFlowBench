"use strict";

const byId = id => document.getElementById(id);
const model = JSON.parse(byId("model").textContent);
const studies = {
  I: {
    title: "Layout", options: [["podium","Podium"],["canopy","Canopy"],["windbreak","Windbreak"]],
    angles: [22.5,45], fields: ["Baseline","Modified","Speed change"],
    csv: ["baseline_m_s","variant_m_s","delta_m_s","target","excess_rise","new_hotspot"],
    z: 5, note: "06"
  },
  D: {
    title: "Layout", options: [["district","Original district"]], angles: [0,22.5,45],
    fields: ["Thermistor","CFD speed","CFD − tunnel"], csv: ["thermistor_m_s","cfd_m_s","difference_m_s"],
    z: 5, note: "05"
  },
  C: {
    title: "Centre height", options: [["2D","Double · 2D"],["1D","Equal · 1D"]],
    angles: [22.5,45,0], fields: ["Tunnel Δ","CFD Δ","CFD Δ − tunnel Δ"],
    csv: ["tunnel_change_m_s","cfd_change_m_s","difference_m_s"], z: 20, note: "04"
  },
  A: {
    title: "Grid / inlet", options: [["A","Fine · measured"]], angles: [0],
    fields: ["Tunnel U","CFD U","U error"], csv: ["tunnel_u_m_s","cfd_u_m_s","error_m_s"],
    z: 10, note: "03"
  }
};
const study = byId("study"), variant = byId("variant"), quantity = byId("quantity");
const probe = byId("probe");
const fixed = (x, n=3) => x.toFixed(n);
const signed = (x, n=3) => (x > 0 ? "+" : "") + fixed(x,n);
let cfg, angle, group, key, selected;

function route() {
  const page = ["report","data"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "explorer";
  for (const id of ["explorer","report","data"]) byId(id).hidden = page!==id;
  for (const a of document.querySelectorAll("nav a")) {
    if (a.hash==="#"+page) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  window.scrollTo(0,0);
}

function configure() {
  cfg = studies[study.value];
  angle = cfg.angles[0];
  byId("variantTitle").textContent = cfg.title;
  variant.replaceChildren(...cfg.options.map(([id,text])=>new Option(text,id)));
  variant.disabled = cfg.options.length===1;
  quantity.replaceChildren(...cfg.fields.map((text,i)=>new Option(text,i+3)));
  quantity.value = "5";
  byId("angles").replaceChildren(...cfg.angles.map(a=>{
    const button = document.createElement("button");
    button.textContent = a+"°";
    button.onclick = ()=>{angle=a; update(true);};
    return button;
  }));
  update(false);
}

function update(keep) {
  key = study.value==="A" ? "A" : variant.value+"_"+angle;
  group = model.cases[key];
  const {points,stats} = group;
  [...byId("angles").children].forEach((el,i)=>el.setAttribute("aria-pressed",cfg.angles[i]===angle));
  const initial = stats.largest_change_id ?? (study.value==="A" ? 57 :
    points.reduce((a,b)=>Math.abs(a[5])>=Math.abs(b[5])?a:b)[0]);
  selected = keep && points.some(p=>p[0]===selected) ? selected : initial;
  probe.replaceChildren(...points.map(([id])=>new Option("ID "+label(id),id)));
  byId("count").textContent = `${points.length} locations · z = ${cfg.z} mm`;
  byId("tableCount").textContent = `· ${points.length} locations · speeds in m/s`;
  showMetrics();
  showTable();
  draw();
}

function label(id) {
  return group.stats.ids?.[id]?.join("/") ?? String(id);
}

function selectProbe(id) {
  selected = id;
  probe.value = id;
  const point=group.points.find(p=>p[0]===id);
  const [,x,y,,,delta,target,excess,hot] = point;
  let tag = "";
  if (study.value==="I") {
    const notes = [target?"Frontage":"Outside"];
    if(excess) notes.push("Rise over limit");
    if(hot) notes.push("New hotspot");
    tag = " · "+notes.join(" · ");
  }
  byId("reading").innerHTML = `<div class="coords">x ${+fixed(x*1000,2)} · y ${+fixed(y*1000,2)} mm${tag}</div>
    <div class="numbers">${cfg.fields.map((name,i)=>`<div><span>${name} · m/s</span>
      <strong class="${i===2 && delta ? (delta>0?"positive":"negative"):""}">${i===2?signed(delta):fixed(point[3+i])}</strong></div>`).join("")}</div>`;
  for (const node of document.querySelectorAll(".dot")) {
    const active = +node.dataset.id===id;
    node.classList.toggle("selected",active);
    node.setAttribute("aria-pressed",active);
    node.setAttribute("tabindex",active?"0":"-1");
  }
  for(const row of byId("readings").tBodies[0].rows) row.classList.toggle("active",+row.dataset.id===id);
}

function showMetrics() {
  const {stats:s,points} = group;
  let heading,badge,rows,note,context,ok=false;
  switch(study.value) {
    case "I":
      heading="Layout screen";
      ok=s.passed;
      badge=ok?"Passed":"Failed";
      rows=[
        ["Target mean · 4 probes",signed(-100*s.mean_reduction,1)+"%",s.criteria.target_mean],
        ["Target peak change",signed(s.target_after.peak-s.target_before.peak)+" m/s",s.criteria.target_peak],
        ["Largest outside rise",signed(s.largest_outside_change,4)+" m/s",s.criteria.outside_rise],
        ["Over rise limit",s.excess_rise_ids.length+" / 62",s.criteria.outside_rise],
        ["New hotspots",s.new_hotspot_ids.length,s.criteria.new_hotspots]
      ];
      note=`Largest outside rise at <button class="probeBtn" data-pick="${s.largest_change_id}">ID ${s.largest_change_id}</button>. The limit is ${fixed(model.limit,4)} m/s. All eight runs passed numerical checks.`;
      context="<b>Decision rule.</b> Both angles must cut the target mean by at least 10% without raising its peak, exceeding the outside rise limit or creating a new hotspot. None of the three layouts passed. The two directions leave 700 of 1,000 synthetic hours unresolved.";
      break;
    case "C":
      heading="Change from open centre";
      ok=s.passed;
      badge=ok?"Numerics passed":"Failed numerics";
      rows=[["CFD mean absolute error",fixed(s.change_mae)+" m/s"],
        ["No-change error",fixed(s.zero_change_mae)+" m/s"],["CFD advantage",signed(s.advantage_m_s,4)+" m/s"],
        ["Sign matches",s.matches+" / "+s.n]];
      note= !ok?"Velocity stability failed. This pair is excluded from ranking.":s.strict_leader?
        (s.strict_leader==="CFD"?"CFD":"Predicting no change")+" leads after every single-probe omission.":
        "Omitting ID 59, 60 or 116 individually reverses the result.";
      context="<b>Case C.</b> Neighbouring cubes are 200 mm high. Each change subtracts the open-centre speed at the same probe. A positive advantage means CFD gave lower absolute error. Flow angles run from +x towards −y.";
      break;
    case "D":
      heading="District comparison";
      ok=s.run.passed && s.control.passed;
      badge=ok?"Numerics passed":"Control failed";
      rows=[["Mean absolute error",fixed(s.mae)+" m/s"],["Mean bias",signed(s.bias)+" m/s"],
        ["Root mean square error",fixed(s.rmse)+" m/s"],["Observed locations",s.n+" / 78"]];
      note=ok?"District and empty control passed numerical checks. The approach flow still drifted.":
        "The empty control failed the residual check. The district run passed. Treat this angle as diagnostic.";
      context="<b>Case D.</b> Thermistors measure mean scalar speed. CFD gives the magnitude of the mean velocity. The original district grid differs from the later matched intervention grid. Flow angles run from +x towards +y.";
      break;
    case "A":
      heading="Wake direction";
      badge="Inflow failed";
      rows=[["Measured reversal",points.filter(p=>p[3]<0).length+" / 60"],
        ["Predicted reversal",points.filter(p=>p[4]<0).length+" / 60"],
        ["Sign disagreements",points.filter(p=>p[3]*p[4]<0).length+" / 60"],
        ["Wake at x = 260 mm",signed(points.find(p=>p[0]===57)[4])+" m/s"]];
      note="The downstream tunnel readings are positive at x = 160 and 260 mm. CFD still gives reverse flow. No inlet passed the approach checks.";
      context="<b>Case A.</b> U is signed streamwise velocity. Only the sampled half-plane is shown. At five repeated coordinates, the map and export use the mean reading and list both IDs. The full study averages absolute errors within each coordinate.";
      break;
  }
  byId("metrics").innerHTML=`<div class="row"><h2>${heading}</h2><span class="badge ${ok?"ok":""}">${badge}</span></div>
    <dl>${rows.map(([name,value,pass])=>`<div><dt>${name}</dt><dd class="${pass===false?"warn":pass?"good":""}">${value}</dd></div>`).join("")}</dl><p>${note}</p>`;
  byId("context").innerHTML=context+` <a href="${model.source}docs/RESULTS_${cfg.note}.md">Study details ↗</a>`;
}

function showTable() {
  const head=["Probe","x (mm)","y (mm)",...cfg.fields];
  if(study.value==="I") head.push("Zone","Rise over limit","New hotspot");
  byId("readings").innerHTML=`<thead><tr>${head.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>`+
    group.points.map(([id,x,y,a,b,d,t,e,h])=>{
      const values=[`<button class="probeBtn" data-pick="${id}">${label(id)}</button>`,+fixed(x*1000,2),+fixed(y*1000,2),fixed(a),fixed(b),signed(d)];
      if(study.value==="I") values.push(t?"Frontage":"Outside",e?"Yes":"No",h?"Yes":"No");
      return `<tr data-id="${id}">${values.map(v=>`<td>${v}</td>`).join("")}</tr>`;
    }).join("")+"</tbody>";
}

function draw() {
  const c=study.value, field=+quantity.value;
  const title=cfg.fields[field-3]+" (m/s)";
  byId("mapTitle").textContent=title;
  const sequential = field!==5 && (c==="I" || c==="D");
  const cuts=sequential?[1,2,3,4,5]:[-1,-0.25,-0.05,0.05,0.25,1];
  const colors=sequential?["#cbdfe8","#86becc","#3d9fae","#137987","#095568","#072f4b"]:
    ["#00574f","#008e81","#54beb0","#a9b5bf","#f4ad62","#df692b","#ad3212"];
  const legend=cuts.map((n,i)=>i===0?"< "+n:cuts[i-1]+" to "+n);
  legend.push("≥ "+cuts.at(-1));
  byId("legend").innerHTML=legend.map((t,i)=>`<span><i style="background:${colors[i]}"></i>${t}</span>`).join("");
  byId("mapNote").textContent=(c==="I"?"Squares mark targets. ":"")+"Select a probe or use arrow keys.";
  const [scale,cx,cy,bar]=c==="A"?[1900,0.1,-0.08,0.05]:c==="C"?[602,0,0,0.1]:[1550,0.0125,0,0.05];
  const X=x=>380+(x-cx)*scale, Y=y=>220-(y-cy)*scale;
  const rect=([x0,x1,y0,y1],fill,stroke,extra="")=>
    `<rect x="${X(x0)}" y="${Y(y1)}" width="${(x1-x0)*scale}" height="${(y1-y0)*scale}" fill="${fill}" stroke="${stroke}" ${extra}/>`;
  let blocks="";
  const dark="#244358", light="#dce6eb";
  if(c==="A") blocks=rect([-.04,.04,-.04,.04],dark,dark);
  else if(c==="C") {
    for(const x of [-.4,0,.4]) for(const y of [-.4,0,.4]) {
      blocks+=rect([x-.1,x+.1,y-.1,y+.1],x||y?light:dark,"#b7cbd4");
    }
  } else {
    for(const b of model.boxes) {
      if(b[0]>.27 || b[1]<-.25 || b[2]>.15 || b[3]<-.15) continue;
      blocks+=rect(b,b[4]>.1?dark:light,"#bdced7");
    }
    if(c==="I") {
      blocks+=rect(model.bounds[variant.value],"url(#hatch)","#507992",'stroke-width="2"');
      blocks+=rect([-.03125,.03125,-.03125,.03125],dark,dark);
    }
  }
  const theta=c==="C"?angle:-angle;
  const radius=c==="C"?8.7:c==="A"?8:11;
  const dots=group.points.map(p=>{
    const v=p[field],color=colors[cuts.filter(cut=>v>=cut).length];
    const mark=r=>p[6]?`<rect x="-${r}" y="-${r}" width="${2*r}" height="${2*r}" rx="3"/>`:`<circle r="${r}"/>`;
    const desc=`Probe ${label(p[0])} · ${cfg.fields[field-3]} ${fixed(v)} m/s`;
    return `<g transform="translate(${X(p[1])} ${Y(p[2])})" role="button" class="dot" data-id="${p[0]}" aria-label="${desc}">
      <title>${desc}</title><g class="ring">${mark(radius+3)}</g>
      <g fill="${color}" stroke="#fff" stroke-width="1.7">${mark(radius)}</g></g>`;
  }).join("");
  const name=c==="C"?variant.value:c==="A"?"Block":"Tower";
  byId("map").innerHTML=`<svg viewBox="0 0 760 440" role="group" aria-label="Plan view of ${title}">
    <defs>
      <pattern id="grid" width="${bar*scale/2}" height="${bar*scale/2}" x="${X(0)}" y="${Y(0)}" patternUnits="userSpaceOnUse"><path d="M0 50V0H50" stroke="#dbe5e9" stroke-width="1.3" fill="none"/></pattern>
      <pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L8 0" stroke="#7c9db1" stroke-width="2"/></pattern>
    </defs><rect width="760" height="440" fill="url(#grid)"/>${blocks}
    <text x="${X(0)}" y="${Y(0)+5}" fill="white" text-anchor="middle" font-size="16" font-weight="bold">${name}</text>
    <g transform="translate(63 57)"><circle r="38" fill="#fff" stroke="#afc7d2"/>
      <path d="M-23 0H22M9 -11L23 0 9 11" fill="none" stroke="#123b50" stroke-width="4" transform="rotate(${theta})"/>
      <text text-anchor="middle" y="57" font-size="15" font-weight="bold" fill="#123b50">Flow ${angle}°</text>
    </g>
    <g transform="translate(${760-42-bar*scale},404)" fill="#123b50">
      <rect x="-12" y="-30" width="${bar*scale+24}" height="45" fill="white" rx="4" opacity=".92"/>
      <text x="${bar*scale/2}" text-anchor="middle" y="-10" font-size="14">${bar*1000} mm</text>
      <path d="M0 -4V4M0 0H${bar*scale}v-4 8" stroke="#123b50" stroke-width="2"/>
    </g>${dots}</svg>`;
  selectProbe(selected);
}

function exportView() {
  const s=group.stats;
  const status=study.value==="I"?(s.passed?"screen_pass":"screen_fail"):
    study.value==="A"?"inlet_unqualified":study.value==="D"?
    (s.control.passed?"inflow_drift":"empty_control_failed"):(s.passed?"exploratory":"failed_numerics");
  const header=["case","configuration","flow_deg","status","probe_id","second_id","x_m","y_m","z_m",...cfg.csv];
  const lines=group.points.map(([id,x,y,...values])=>[
    study.value==="I"?"D":study.value,key,angle,status,id,s.ids?.[id]?.[1]??"",x,y,cfg.z/1000,...values
  ]);
  const csv=[header,...lines].map(row=>row.join(",")).join("\r\n")+"\r\n";
  const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  const link=document.createElement("a");
  link.href=url;
  link.download="UrbanFlowBench_"+key+".csv";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}

byId("map").onclick=e=>{
  const node=e.target.closest(".dot");
  if(node) selectProbe(+node.dataset.id);
};
byId("map").onkeydown=e=>{
  if(!e.target.matches(".dot")) return;
  const nodes=[...byId("map").querySelectorAll(".dot")];
  const step={ArrowRight:1,ArrowDown:1,ArrowLeft:-1,ArrowUp:-1,Enter:0," ":0}[e.key];
  if(step===undefined) return;
  e.preventDefault();
  const next=nodes[(nodes.indexOf(e.target)+step+nodes.length)%nodes.length];
  selectProbe(+next.dataset.id);
  next.focus({preventScroll:true});
};
byId("explorer").addEventListener("click",e=>{
  if(e.target.dataset.pick) {
    selectProbe(+e.target.dataset.pick);
    probe.focus();
  }
});
byId("reset").onclick=()=>{study.value="I";configure();};
byId("download").onclick=exportView;
byId("print").onclick=()=>window.print();
study.onchange=configure;
variant.onchange=()=>update(true);
quantity.onchange=draw;
probe.onchange=()=>selectProbe(+probe.value);
byId("files").innerHTML=model.files.map(path=>`<a href="${model.source}${path}">${path} ↗</a>`).join("");
window.addEventListener("hashchange",route);
configure();
route();
