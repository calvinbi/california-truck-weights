"use strict";
const report = JSON.parse(document.getElementById("dataset").textContent);
const el = id => document.getElementById(id);
const number = new Intl.NumberFormat("en-US", {maximumFractionDigits: 0});
const pct = n => (n * 100).toFixed(1) + "%";
const months = new Intl.DateTimeFormat("en-US", {year:"numeric",month:"short",timeZone:"UTC"});
const days = new Intl.DateTimeFormat("en-US", {year:"numeric",month:"short",day:"numeric",timeZone:"UTC"});
const asDate = s => new Date((s.length === 7 ? s+"-01" : s)+"T00:00:00Z");
const localDate = s => days.format(asDate(s));
const formats = {
  port:["Loaded imports at Oakland","Monthly · twenty-foot equivalent units (TEU)"],
  count:["Truck passages at "+report.station,"Weekly · observed truck passages"],
  weight:["Average gross truck weight at "+report.station,"Weekly · pounds per valid weighing"]
};
let key = "port", rows = [], selected = 0, positions = [];
function svgNode(type, attrs, value) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", type);
  Object.entries(attrs).forEach(([k,v]) => n.setAttribute(k,v));
  if (value !== undefined) n.textContent = value;
  el("graph").append(n);
  return n;
}
function dateLabel(row) {
  return key === "port" ? months.format(asDate(row.date)) : "Week of "+localDate(row.date);
}
function selectPoint(index) {
  selected = index;
  el("cursor").value = index;
  const r = rows[index];
  if (!r) return;
  el("value").textContent = r.value === null ? "—" : number.format(r.value);
  el("when").textContent = dateLabel(r);
  el("cursor").setAttribute("aria-valuetext",dateLabel(r)+", "+(r.value === null ? "missing" : number.format(r.value)));
  el("source").href = r.source || "https://dot.ca.gov/programs/traffic-operations/wim";
  el("source").textContent = r.release ? "Published "+localDate(r.release) : "WIM source";
  document.querySelectorAll(".cursor-mark").forEach(n => n.remove());
  if (positions[index]) {
    const [x,y] = positions[index];
    svgNode("line",{x1:x,x2:x,y1:12,y2:el("graph-box").clientHeight-30,stroke:"#80918d","stroke-dasharray":"3 4",class:"cursor-mark"});
    if (y !== null) svgNode("circle",{cx:x,cy:y,r:5,fill:"#af481f",stroke:"white","stroke-width":2,class:"cursor-mark"});
  }
}
function draw() {
  const box = el("graph-box"), graph = el("graph");
  const width = box.clientWidth, height = box.clientHeight;
  graph.replaceChildren();
  positions = [];
  graph.setAttribute("viewBox","0 0 "+width+" "+height);
  el("chart-title").textContent = formats[key][0];
  el("chart-unit").textContent = formats[key][1];
  const values = rows.map(r=>r.value).filter(v=>v !== null);
  const empty = values.length === 0;
  el("empty").hidden = !empty;
  el("cursor").disabled = empty;
  el("range").disabled = !report.weeks.length && key !== "port";
  if (empty) {
    el("empty").textContent = key === "port" ? "No dated port observations in this range." : (report.weeks.length ? "No valid readings in this range." : "Waiting for the "+report.station+" station export.");
    el("value").textContent = "—"; el("when").textContent = ""; el("source").href = "https://dot.ca.gov/programs/traffic-operations/wim"; el("source").textContent = "WIM source";
    return;
  }
  const pad = {left:50,right:18,top:18,bottom:30};
  const low = Math.min(...values), high = Math.max(...values);
  const spread = (high-low) || Math.max(1,high*.08);
  const unit = Math.pow(10,Math.floor(Math.log10(spread/3)));
  const step = [1,2,5,10].map(x=>x*unit).find(x=>x>=spread/3);
  const floor = Math.max(0,Math.floor(low/step)*step);
  const ceil = Math.max(floor+step,Math.ceil(high/step)*step);
  const t0 = +asDate(rows[0].date), t1 = +asDate(rows.at(-1).date);
  const x = t => pad.left + (t1 === t0 ? .5 : (t-t0)/(t1-t0))*(width-pad.left-pad.right);
  const y = v => height-pad.bottom - (v-floor)/(ceil-floor)*(height-pad.bottom-pad.top);
  for(let v=floor;v<=ceil+step*.01;v+=step){
    svgNode("line",{x1:pad.left,x2:width-pad.right,y1:y(v),y2:y(v),stroke:"#dce3df"});
    svgNode("text",{x:pad.left-7,y:y(v)+4,fill:"#4d6266","text-anchor":"end","font-size":12},v>=1000?(+(v/1000).toFixed(2))+"k":number.format(v));
  }
  let path = "", previous = null;
  for(const row of rows){
    const t = +asDate(row.date), xx = x(t), yy = row.value === null ? null : y(row.value);
    positions.push([xx,yy]);
    if (yy !== null) {
      const gap = previous === null || t-previous > (key==="port"?32:8)*86400000;
      path += (gap?" M ":" L ")+xx+" "+yy;
      svgNode("circle",{cx:xx,cy:yy,r:rows.length>70?1.6:2.6,fill:"#08645f"});
    }
    previous = yy === null ? null : t;
  }
  svgNode("path",{d:path,fill:"none",stroke:"#08645f","stroke-width":2.5,"stroke-linejoin":"round"});
  const labels = Math.min(rows.length, width < 490 ? 3 : 6);
  for(let i=0;i<labels;i++){
    const idx = labels===1 ? 0 : Math.round(i*(rows.length-1)/(labels-1));
    svgNode("text",{x:positions[idx][0],y:height-7,fill:"#4d6266","font-size":12,"text-anchor":i===0?"start":i===labels-1?"end":"middle"},months.format(asDate(rows[idx].date)));
  }
  selectPoint(selected);
}
function changeSeries() {
  rows = key === "port" ? report.port.map(r=>({date:r.month,value:r.loaded_import_teu,source:r.source_url,release:r.released_on})) : report.weeks.map(w=>({date:w.week,value:w[key]}));
  if (el("range").value === "year" && rows.length) {
    const cutoff = asDate(rows.at(-1).date);
    cutoff.setUTCFullYear(cutoff.getUTCFullYear()-1);
    rows = rows.filter(r=>asDate(r.date)>cutoff);
  }
  selected = Math.max(0,rows.length-1);
  el("cursor").max = selected;
  draw();
}
document.querySelectorAll("[data-key]").forEach(button=>button.addEventListener("click",()=>{
  key=button.dataset.key;
  document.querySelectorAll("[data-key]").forEach(b=>b.setAttribute("aria-pressed",String(b===button)));
  changeSeries();
}));
el("cursor").addEventListener("input",e=>selectPoint(Number(e.target.value)));
el("range").addEventListener("change",changeSeries);
function pointer(e){
  if (!positions.length) return;
  const xx = e.clientX-el("graph").getBoundingClientRect().left;
  let best = 0;
  positions.forEach(([x],i)=>{if(Math.abs(x-xx)<Math.abs(positions[best][0]-xx)) best=i;});
  selectPoint(best);
}
el("graph").addEventListener("pointermove",pointer);
el("graph").addEventListener("pointerdown",pointer);
el("station-method").textContent = "The selected site is "+report.station+", Caltrans WIM "+report.station_id+", on I‑5 in District 10. "+(report.station_id==="1"?"The Lodi station is at San Joaquin postmile 43.7.":"Tracy is the I‑5 fallback at San Joaquin postmile 7.4.");
const f = report.forecast;
el("overlap").textContent = "Before checking truck coverage, the dated port archive supports at most "+f.port_only.earlier_known_outcomes+" earlier training outcomes and "+f.port_only.eligible_holdout_months.length+" of 12 scheduled test months. The final sample depends on which station weeks were complete and available in time.";
el("test-note").textContent = f.note + (f.scores.length ? " Scored "+f.predictions.length+" of 12 scheduled months." : "");
el("holdout").textContent = (f.scores.length?"Scored":"Planned")+" holdout · "+months.format(asDate(f.period[0]))+" – "+months.format(asDate(f.period[1]))+" · Errors in TEU";
f.scores.forEach((r,i)=>{el("mae"+i).textContent=number.format(r.mae);el("rmse"+i).textContent=number.format(r.rmse);});
if(report.weeks.length){
  const n = report.weeks.filter(w=>w.count!==null).length;
  el("study-status").textContent=f.scores.length?"Forecast test complete":"Station data imported";
  el("study-detail").textContent=n+" observed weeks at "+report.station+". "+(f.scores.length?"All three models scored on the same "+f.predictions.length+" months.":"Forecast comparison pending.");
  if(!report.week_note) el("week-copy").textContent="No adjacent pair passed the coverage screens and showed truck count and average weight moving in opposite directions.";
}
const w=report.week_note;
if(w){
  el("week-title").textContent="Week of "+localDate(w.week);
  const verb=v=>v>0?"rose":"fell";
  el("week-copy").textContent="Compared with the prior week, truck passages "+verb(w.count_change)+" "+pct(Math.abs(w.count_change))+" while average gross weight "+verb(w.weight_change)+" "+pct(Math.abs(w.weight_change))+".";
  const adj=v=>v===null?"unavailable":(v>=0?"+":"−")+number.format(Math.abs(v))+" lb";
  const par=document.createElement("p");
  par.textContent="The observed change was "+adj(w.weight_delta)+". Holding the earlier class mix fixed gives "+adj(w.class_adjusted_lb)+". Holding direction mix fixed gives "+adj(w.direction_adjusted_lb)+". A smaller adjusted change suggests mix contributed.";
  el("diagnostics").append(par);
  const qual=document.createElement("p");
  qual.textContent="The least-covered lane recorded activity in "+pct(w.coverage[0])+" then "+pct(w.coverage[1])+" of hours. Valid weights covered "+pct(w.valid[0])+" then "+pct(w.valid[1])+" of passages. "+(report.lanes_confirmed?"Short outages can still affect the comparison.":"The lane inventory is unconfirmed, so entire missing lanes could also explain the pattern.");
  el("diagnostics").append(qual);
}
changeSeries();
new ResizeObserver(draw).observe(el("graph-box"));

// A dated replay keeps the July observation out of the pre-release view.
const june = report.port.find(row => row.month === "2025-06");
const july = report.port.find(row => row.month === "2025-07");
if (june && july && june.released_on <= "2025-07-29" && july.released_on > "2025-07-29") {
  el("desk").hidden = false;
  el("after").textContent = months.format(asDate(july.released_on)).split(" ")[0]
    + " " + asDate(july.released_on).getUTCDate() + " · Release date";
  function showRelease(released) {
    const row = released ? july : june;
    const difference = july.loaded_import_teu - june.loaded_import_teu;
    el("before").setAttribute("aria-pressed", String(!released));
    el("after").setAttribute("aria-pressed", String(released));
    el("case-value").textContent = number.format(row.loaded_import_teu) + " TEU";
    el("case-label").textContent = released ? "Reported July imports" : "July estimate using June’s reading";
    el("case-note").textContent = released
      ? "Oakland reported " + number.format(Math.abs(difference)) + " " + (difference >= 0 ? "more" : "fewer")
        + " TEU than the carry-forward estimate. We still need truck records to test whether weight could have narrowed that miss."
      : "June was the latest dated reading. The baseline carries that figure forward as the estimate for July.";
    el("case-source").href = row.source_url;
    el("case-source").textContent = "Source · " + localDate(row.released_on);
  }
  el("before").addEventListener("click", () => showRelease(false));
  el("after").addEventListener("click", () => showRelease(true));
  showRelease(false);
} else {
  const start = document.querySelector(".hero-copy .primary");
  start.href = "#evidence";
  start.textContent = "Explore the freight record";
}

const surprise = el("surprise");
function reviseRevenue() {
  const percent = Number(surprise.value);
  const delta = 20 * percent / 100;
  const sign = percent < 0 ? "−" : percent > 0 ? "+" : "";
  el("shock-label").textContent = sign + Math.abs(percent) + "%";
  el("revenue-change").textContent = sign + "$" + Math.abs(delta).toFixed(1) + "m";
  surprise.setAttribute("aria-valuetext", el("shock-label").textContent + ", monthly revenue change " + el("revenue-change").textContent);
}
surprise.addEventListener("input", reviseRevenue);
reviseRevenue();
el("scene-location").textContent = "Interstate 5 · " + report.station + ", CA";
