export const BASE_FILTERS={start_date:'',end_date:'',region:'',category:'',segment:''};
export const TARGET_FILTERS={start_month:'',end_month:'',region:''};
export function paramsFor(values, allowed=Object.keys(values)) {
  const out=new URLSearchParams();
  for(const k of allowed) {
    const v=values[k];
    if(v!==undefined && v!==null && v!=='') out.set(k,String(v));
  }
  return out;
}
export function urlFor(path, params={}) {
  const query=paramsFor(params).toString();
  return path+(query?'?'+query:'');
}
export function cleanFilters(values){
  return Object.fromEntries(paramsFor(values,Object.keys(BASE_FILTERS)));
}
export function targetParams(values){
  const result={...values};
  for(const k of ['start_month','end_month']) if(result[k] && /^\d{4}-\d{2}$/.test(result[k])) result[k]+='-01';
  return Object.fromEntries(paramsFor(result,Object.keys(TARGET_FILTERS)));
}
export async function request(path, params={}, {signal,body,fetcher=fetch}={}) {
  let res;
  try {
    res=await fetcher(urlFor(path,params),{signal, ...(body!==undefined?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});
  } catch(err) {
    if(err.name==='AbortError') throw err;
    throw new Error('Cannot reach the API. Confirm FastAPI is running on port 8000.');
  }
  let data;
  try{data=await res.json()}catch{throw new Error('API returned an invalid response. Confirm the FastAPI server and proxy are running.')}
  if(!res.ok){
    const detail=Array.isArray(data.detail)?data.detail.map(d=>d.msg).join('; '):typeof data.detail==='string'?data.detail:'Request failed';
    throw new Error('HTTP '+res.status+': '+detail);
  }
  return data;
}
export const get=(name,params,signal)=>request('/api/v1/'+name,params,{signal});
export function targetSummary(rows){
  const valid=rows.filter(x=>Number.isFinite(x.revenue_target));
  const actual=valid.reduce((s,x)=>s+x.revenue,0), target=valid.reduce((s,x)=>s+x.revenue_target,0);
  return {actual,target,variance:actual-target,achievement:target?100*actual/target:null,missing:rows.length-valid.length};
}
export function monthlyTargets(rows){
  const months=new Map();
  for(const row of rows){
    if(!months.has(row.month_start)) months.set(row.month_start,{month_start:row.month_start,revenue:0,revenue_target:0,missing:0,matched:0});
    const m=months.get(row.month_start);
    if(Number.isFinite(row.revenue_target)){m.revenue+=row.revenue;m.revenue_target+=row.revenue_target;m.matched++}
    else m.missing++;
  }
  return [...months.values()].sort((a,b)=>a.month_start.localeCompare(b.month_start)).map(m=>({...m,revenue:m.matched?m.revenue:null,revenue_target:m.matched?m.revenue_target:null}));
}
export function csvText(rows,columns){
  const safe=v=>{
    if(v===null||v===undefined)return '';
    let text=String(v);
    if(typeof v==='string' && /^[=+\-@\t\r]/.test(text)) text="'"+text;
    return '"'+text.replaceAll('"','""')+'"';
  };
  return [columns.map(c=>safe(c.label)).join(','),...rows.map(r=>columns.map(c=>safe(r[c.key])).join(','))].join('\r\n');
}
