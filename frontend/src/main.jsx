import React,{useState,useEffect,useMemo} from 'react';
import {createRoot} from 'react-dom/client';
import {LayoutDashboard, TrendingUp, Target, Users, ShieldCheck, SlidersHorizontal, ChartNoAxesCombined, Menu, X, RefreshCw, ArrowUpRight, DollarSign, ShoppingBag, Percent, RotateCcw, CircleAlert, Download, ChevronLeft, ChevronRight, Database, Layers, CheckCircle2} from 'lucide-react';
import {ResponsiveContainer, BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell, ReferenceLine} from 'recharts';
import {BASE_FILTERS,TARGET_FILTERS,cleanFilters,targetParams,get,request,targetSummary,monthlyTargets,csvText} from './api.js';
import './styles.css';

const C={green:'#087e72',blue:'#356eb1',orange:'#c77941',red:'#c34949',grid:'#e6ecea',text:'#647977'};
const money=x=>x==null?'—':Number(x).toLocaleString('en-US',{style:'currency',currency:'USD',minimumFractionDigits:2,maximumFractionDigits:2});
const num=x=>x==null?'—':Number(x).toLocaleString('en-US');
const pct=x=>x==null?'—':Number(x).toFixed(2)+'%';
const compact=x=>x==null?'—':new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1}).format(x);
const month=x=>x?new Date(x+'T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'2-digit',timeZone:'UTC'}):'—';
const dateTime=x=>x?new Date(x).toLocaleString('en-US',{dateStyle:'medium',timeStyle:'short'}):'—';
const navigation=[['overview','Executive overview',LayoutDashboard],['profit','Profitability',TrendingUp],['targets','Target performance',Target],['customers','Customer analytics',Users],['quality','Data quality',ShieldCheck],['simulator','What-if simulator',SlidersHorizontal]];
const descriptions={overview:'Monitor business performance across your selected sales scope.',profit:'Identify margin pressure and review underperforming products.',targets:'Compare actual revenue against the monthly regional plan.',customers:'Review customer value, profitability and return activity.',quality:'Inspect ingestion batches and rule-level validation outcomes.',simulator:'Model the effect of relative discount reductions on profitability.'};

function useLoad(loader,deps){
  const [state,setState]=useState({loading:true,data:null,error:null}),[retry,setRetry]=useState(0);
  useEffect(()=>{
    const controller=new AbortController();let active=true;
    setState({loading:true,data:null,error:null});
    Promise.resolve().then(()=>loader(controller.signal)).then(data=>{if(active)setState({loading:false,data,error:null})}).catch(e=>{if(active&&e.name!=='AbortError')setState({loading:false,data:null,error:e.message})});
    return()=>{active=false;controller.abort()};
  },[...deps,retry]);
  return {...state,retry:()=>setRetry(x=>x+1)};
}
function Status({state,children}){
  if(state.loading)return <div className="state"><span className="spinner"/> Loading from PostgreSQL…</div>;
  if(state.error)return <div className="state error"><CircleAlert size={24}/><strong>Unable to load data</strong><span>{state.error}</span><button className="btn secondary" onClick={state.retry}><RefreshCw size={15}/> Retry</button></div>;
  return children(state.data);
}
function Empty({text='No records match the selected filters.'}){return <div className="empty"><Layers size={24}/>{text}</div>}
function Card({title,sub,children,action}){return <section className="card"><div className="card-head"><div><h2>{title}</h2>{sub&&<p>{sub}</p>}</div>{action}</div>{children}</section>}
function Metric({label,value,detail,icon:Icon=ArrowUpRight,kind=''}){
  return <div className="metric"><div className="metric-top"><span>{label}</span><span className={'metric-icon '+kind}><Icon size={18}/></span></div><strong className={kind==='negative'?'negative-text':''}>{value}</strong>{detail&&<small>{detail}</small>}</div>;
}
function ChartFrame({rows,children}){return rows?.length?<div className="chart"><ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer></div>:<Empty/>}
const tick={fill:C.text,fontSize:11};
const tip={contentStyle:{border:'1px solid #dce6e2',borderRadius:10,boxShadow:'0 8px 24px #153b2610'},labelStyle:{color:'#183c38'},formatter:(v,n)=>[money(v),n]};
function MoneyLine({rows,series}){return <ChartFrame rows={rows}><LineChart data={rows} margin={{top:10,right:14,bottom:0,left:0}}><CartesianGrid vertical={false} stroke={C.grid} strokeDasharray="4 4"/><XAxis dataKey="month_start" tickFormatter={month} tick={tick} tickLine={false} axisLine={false} minTickGap={26}/><YAxis tickFormatter={v=>'$'+compact(v)} tick={tick} axisLine={false} tickLine={false} width={64}/><Tooltip {...tip} labelFormatter={month}/><Legend iconType="circle"/>{series.map(s=><Line key={s.key} type="linear" dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2.6} dot={false} connectNulls={false} isAnimationActive={false}/>)}</LineChart></ChartFrame>}
function DataTable({rows,columns,name='Export',rowKey,exportable=true}){
  function exportCsv(){
    const file=new Blob([csvText(rows,columns)],{type:'text/csv;charset=utf-8'});
    const u=URL.createObjectURL(file);const a=document.createElement('a');a.href=u;a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
  }
  return rows.length?<><div className="table-toolbar"><span>{num(rows.length)} records shown</span>{exportable&&<button className="btn ghost" onClick={exportCsv}><Download size={15}/> Export shown rows</button>}</div><div className="table-scroll"><table><thead><tr>{columns.map(c=><th key={c.key} className={c.numeric?'numeric':''}>{c.label}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={rowKey?rowKey(r):i}>{columns.map(c=><td key={c.key} className={(c.numeric?'numeric ':'')+(c.signed&&r[c.key]<0?'negative-text':'')}>{c.render?c.render(r[c.key],r):c.format?c.format(r[c.key]):r[c.key]??'—'}</td>)}</tr>)}</tbody></table></div></>:<Empty/>;
}
const col=(key,label,format,extra={})=>({key,label,format,numeric:!!format,...extra});
function Select({name,value,onChange,options,all='All'}){return <label className="field"><span>{name}</span><select aria-label={name} value={value} onChange={e=>onChange(e.target.value)}><option value="">{all}</option>{(options||[]).map(x=><option key={x} value={x}>{x}</option>)}</select></label>}
function Filters({options,applied,onApply,targets=false}){
  const [draft,setDraft]=useState(applied);
  useEffect(()=>setDraft(applied),[applied]);
  const change=(k,v)=>setDraft(x=>({...x,[k]:v}));
  const [start,end]=targets?['start_month','end_month']:['start_date','end_date'];
  const invalid=!!(draft[start]&&draft[end]&&draft[start]>draft[end]);
  return <form className="filter-panel" onSubmit={e=>{e.preventDefault();if(!invalid)onApply({...draft})}}>
    <div className="filters-label"><SlidersHorizontal size={16}/> {targets?'Target scope':'Sales filters'}</div>
    <div className="filter-fields">
      <label className="field"><span>From {targets?'month':'date'}</span><input aria-label={targets?'From month':'From date'} type={targets?'month':'date'} value={draft[start]} onChange={e=>change(start,e.target.value)}/></label>
      <label className="field"><span>To {targets?'month':'date'}</span><input aria-label={targets?'To month':'To date'} type={targets?'month':'date'} value={draft[end]} onChange={e=>change(end,e.target.value)}/></label>
      <Select name="Region" value={draft.region} onChange={v=>change('region',v)} options={options?.regions}/>
      {!targets&&<><Select name="Category" value={draft.category} onChange={v=>change('category',v)} options={options?.categories}/><Select name="Segment" value={draft.segment} onChange={v=>change('segment',v)} options={options?.segments}/></>}
      <div className="filter-actions"><button className="btn primary" disabled={invalid} type="submit">Apply filters</button><button className="btn ghost" type="button" onClick={()=>onApply({... (targets?TARGET_FILTERS:BASE_FILTERS)})}>Reset</button></div>
    </div>{invalid&&<p className="negative-text">Start must not be after end.</p>}
  </form>;
}
function Overview({filters,refresh}){
  const state=useLoad(async signal=>{const [k,m,r]=await Promise.all(['kpis','monthly','regions'].map(n=>get(n,filters,signal)));return {k,m,r}},[JSON.stringify(filters),refresh]);
  return <Status state={state}>{({k,m,r})=><>
    <div className="metrics six">
      <Metric label="Total revenue" value={money(k.revenue)} icon={DollarSign} detail={num(k.sales_lines)+' sales lines'}/>
      <Metric label="Total profit" value={money(k.profit)} icon={TrendingUp} detail={num(k.units_sold)+' units sold'}/>
      <Metric label="Profit margin" value={pct(k.profit_margin_pct)} icon={Percent} detail="Weighted by revenue"/>
      <Metric label="Orders" value={num(k.orders)} icon={ShoppingBag} detail={num(k.customers)+' distinct customers'}/>
      <Metric label="Average order value" value={money(k.aov)} icon={DollarSign} detail="Selected revenue / distinct orders"/>
      <Metric label="Return rate" value={pct(k.return_rate_pct)} icon={RotateCcw} detail={num(k.returned_orders)+' returned orders'}/>
    </div>
    <div className="dash-grid">
      <Card title="Revenue and profit trend" sub="Monthly actuals · USD"><MoneyLine rows={m} series={[{key:'revenue',name:'Revenue',color:C.green},{key:'profit',name:'Profit',color:C.blue}]}/></Card>
      <Card title="Regional performance" sub="Revenue and profit by region"><ChartFrame rows={r}><BarChart data={r} margin={{top:10,right:8,bottom:0,left:0}}><CartesianGrid vertical={false} stroke={C.grid}/><XAxis dataKey="region" tick={tick} tickLine={false} axisLine={false}/><YAxis tick={tick} tickFormatter={v=>'$'+compact(v)} width={54} tickLine={false} axisLine={false}/><Tooltip {...tip}/><Legend iconType="circle"/><Bar name="Revenue" dataKey="revenue" fill={C.green} radius={[4,4,0,0]} isAnimationActive={false}/><Bar name="Profit" dataKey="profit" fill={C.blue} radius={[4,4,0,0]} isAnimationActive={false}/></BarChart></ChartFrame></Card>
    </div><Card title="Monthly breakdown" sub="Actual sales performance, not adjusted for refunds"><DataTable rows={m} name="monthly-performance" rowKey={r=>r.month_start} columns={[col('month_start','Month',month,{numeric:false}),col('revenue','Revenue',money),col('profit','Profit',money,{signed:true}),col('profit_margin_pct','Margin',pct,{signed:true}),col('orders','Orders',num),col('return_rate_pct','Return rate',pct)]}/></Card>
  </>}</Status>;
}
const pCols=[col('product_name','Product'),col('category','Category'),col('revenue','Revenue',money),col('profit','Profit',money,{signed:true}),col('profit_margin_pct','Margin',pct,{signed:true}),col('units_sold','Units',num)];
function Pager({page,setPage,rows,size}){return <div className="pager"><button className="btn secondary" disabled={page===0} onClick={()=>setPage(p=>p-1)}><ChevronLeft size={16}/> Previous</button><span>Page {page+1}</span><button className="btn secondary" disabled={rows.length<size} onClick={()=>setPage(p=>p+1)}>Next <ChevronRight size={16}/></button></div>}
function Profit({filters,refresh}){
  const [page,setPage]=useState(0),size=15;
  const chart=useLoad(s=>Promise.all([get('discounts',filters,s),get('products',{...filters,limit:10,offset:0},s)]),[JSON.stringify(filters),refresh]);
  const table=useLoad(s=>get('products',{...filters,limit:size,offset:page*size},s),[JSON.stringify(filters),page,refresh]);
  return <><Status state={chart}>{([d,p])=><div className="dash-grid">
    <Card title="Discount vs. margin" sub="Weighted margin by observed discount band"><ChartFrame rows={d}><BarChart data={d} margin={{top:15,right:12,bottom:0,left:0}}><CartesianGrid vertical={false} stroke={C.grid}/><XAxis dataKey="discount_band" tick={tick}/><YAxis tick={tick} tickFormatter={v=>v+'%'} width={52}/><ReferenceLine y={0} stroke="#7a8b87"/><Tooltip formatter={v=>[pct(v),'Profit margin']}/><Bar dataKey="profit_margin_pct" radius={[5,5,0,0]} isAnimationActive={false}>{d.map((x,i)=><Cell key={i} fill={x.profit_margin_pct<0?C.red:C.green}/>)}</Bar></BarChart></ChartFrame><p className="note">Observed association, not proof of causal impact.</p></Card>
    <Card title="Lowest-profit products" sub="Bottom 10 by total profit, including profitable products if applicable"><ChartFrame rows={p}><BarChart data={p} layout="vertical" margin={{left:10,right:20}}><CartesianGrid horizontal={false} stroke={C.grid}/><YAxis type="category" dataKey="product_name" tick={{...tick,fontSize:10}} width={116} axisLine={false} tickLine={false}/><XAxis type="number" tick={tick} tickFormatter={v=>'$'+compact(v)}/><ReferenceLine x={0} stroke="#899b95"/><Tooltip formatter={v=>[money(v),'Profit']}/><Bar dataKey="profit" radius={[0,4,4,0]} isAnimationActive={false}>{p.map(x=><Cell key={x.product_id} fill={x.profit<0?C.red:C.blue}/>)}</Bar></BarChart></ChartFrame></Card>
    </div>}</Status><Card title="Product profitability" sub="Sorted from lowest to highest profit"><Status state={table}>{rows=><><DataTable rows={rows} columns={pCols} rowKey={r=>r.product_id} name="products"/><Pager page={page} setPage={setPage} rows={rows} size={size}/></>}</Status></Card></>;
}
function Targets({filters,refresh}){
  const state=useLoad(s=>get('targets',targetParams(filters),s),[JSON.stringify(filters),refresh]);
  return <Status state={state}>{rows=>{if(!rows.length)return <Empty text="No month-region targets match the selected scope."/>;const t=targetSummary(rows),m=monthlyTargets(rows);return <>
    <div className="notice"><Target size={18}/><span>Targets exist only at <strong>month × region</strong> grain. Category and segment filters do not apply. The totals below compare matched targets only.</span></div>
    <div className="metrics four"><Metric label="Actual (matched)" value={money(t.actual)} icon={DollarSign}/><Metric label="Revenue target" value={money(t.target)} icon={Target}/><Metric label="Variance" value={money(t.variance)} kind={t.variance<0?'negative':''}/><Metric label="Target achievement" value={pct(t.achievement)} icon={Percent}/></div>
    {t.missing>0&&<div className="notice">{t.missing} month-region rows have no target and are excluded from matched totals.</div>}
    <Card title="Revenue vs. target" sub="Matched month-region totals aggregated by month"><MoneyLine rows={m} series={[{key:'revenue',name:'Actual',color:C.green},{key:'revenue_target',name:'Target',color:C.orange}]}/></Card>
    <Card title="Target variance details" sub="One record per month and region"><DataTable rows={rows} name="target-variance" rowKey={r=>r.month_start+r.region} columns={[col('month_start','Month',month,{numeric:false}),col('region','Region'),col('revenue','Actual',money),col('revenue_target','Target',money),col('variance','Variance',money,{signed:true}),col('target_achievement_pct','Achievement',pct)]}/></Card>
  </>}}</Status>;
}
function Customers({filters,refresh}){
  const [page,setPage]=useState(0),size=20;
  const top=useLoad(s=>get('customers',{...filters,limit:10,offset:0},s),[JSON.stringify(filters),refresh]);
  const table=useLoad(s=>get('customers',{...filters,limit:size,offset:page*size},s),[JSON.stringify(filters),page,refresh]);
  return <><Card title="Top customers by revenue" sub="Top 10 within the selected scope"><Status state={top}>{rows=><ChartFrame rows={rows}><BarChart data={rows} layout="vertical" margin={{top:4,right:24,left:10,bottom:4}}><CartesianGrid horizontal={false} stroke={C.grid}/><YAxis type="category" dataKey="customer_name" tick={tick} width={133}/><XAxis type="number" tickFormatter={v=>'$'+compact(v)} tick={tick}/><Tooltip formatter={v=>[money(v),'Revenue']}/><Bar dataKey="revenue" fill={C.green} radius={[0,5,5,0]} isAnimationActive={false}/></BarChart></ChartFrame>}</Status></Card>
    <Card title="Customer records" sub="Revenue-ranked customers; use the segment filter to narrow scope"><Status state={table}>{rows=><><DataTable rows={rows} name="customers" rowKey={r=>r.customer_id} columns={[col('customer_id','ID'),col('customer_name','Name'),col('segment','Segment'),col('revenue','Revenue',money),col('profit','Profit',money,{signed:true}),col('orders','Orders',num),col('return_rate_pct','Return rate',pct)]}/><Pager page={page} setPage={setPage} rows={rows} size={size}/></>}</Status></Card></>;
}
function Quality({refresh}){
  const b=useLoad(s=>get('data-quality',{limit:1000,offset:0},s),[refresh]);
  const [id,setId]=useState('');
  return <Status state={b}>{rows=>{const chosen=rows.find(x=>x.batch_id===id)||rows[0];return rows.length?<><div className="filter-panel quality-select"><Database size={18}/><label className="field"><span>Audit batch</span><select aria-label="Audit batch" value={chosen.batch_id} onChange={e=>setId(e.target.value)}>{rows.map(r=><option key={r.batch_id} value={r.batch_id}>{r.source_name} · {r.status} · {dateTime(r.started_at)} · {r.batch_id.slice(0,8)}</option>)}</select></label></div><BatchDetail key={chosen.batch_id} batch={chosen} refresh={refresh}/><Card title="Ingestion history" sub="Up to 1,000 most recent batches; distinct runs are not combined"><DataTable rows={rows} name="batch-history" rowKey={r=>r.batch_id} columns={[col('source_name','Source'),col('status','Status',null,{render:v=><span className={'status-tag '+(v==='COMPLETED'?'good':'warn')}>{v}</span>}),col('engine','Engine'),col('input_rows','Input',num),col('rejected_rows','Rejected',num),col('violations','Violations',num),col('started_at','Started',dateTime,{numeric:false}),col('batch_id','Batch ID')]}/></Card></>:<Empty text="No ingestion batches found."/>}}</Status>;
}
function BatchDetail({batch:b,refresh}){
  const rules=useLoad(s=>get('rule-failures',{batch_id:b.batch_id,limit:1000,offset:0},s),[b.batch_id,refresh]);
  return <><div className="notice"><ShieldCheck size={18}/><span><strong>{b.status}</strong> · {b.mode} · {b.engine} · Batch <code>{b.batch_id}</code> · {dateTime(b.started_at)}</span></div>
    <div className="metrics five"><Metric label="Processed" value={num(b.input_rows)} icon={Database}/><Metric label="Accepted" value={num(b.accepted_rows)} icon={CheckCircle2}/><Metric label="Quarantined" value={num(b.rejected_rows)} icon={CircleAlert}/><Metric label="Violations" value={num(b.violations)} icon={ShieldCheck}/><Metric label="Acceptance rate" value={pct(b.acceptance_rate_pct)} icon={Percent}/></div>
    <Status state={rules}>{rows=>{const counts={};rows.forEach(r=>counts[r.rule_code]=(counts[r.rule_code]||0)+r.violations);const data=Object.entries(counts).map(([rule_code,violations])=>({rule_code,violations})).sort((a,b)=>b.violations-a.violations||a.rule_code.localeCompare(b.rule_code));return <div className="dash-grid"><Card title="Rule violations" sub="Counts by rule code, not distinct rejected records"><ChartFrame rows={data}><BarChart data={data} margin={{left:0,right:10,bottom:24}}><CartesianGrid vertical={false} stroke={C.grid}/><XAxis dataKey="rule_code" tick={{...tick,fontSize:10}} angle={-40} textAnchor="end" interval={0}/><YAxis tick={tick} allowDecimals={false} width={35}/><Tooltip/><Bar dataKey="violations" fill={C.blue} radius={[4,4,0,0]} isAnimationActive={false}/></BarChart></ChartFrame></Card><Card title="Rule and field detail" sub="Up to 1,000 records, one per rule and field"><DataTable rows={rows} name="rule-failures" rowKey={r=>r.rule_code+r.field_name} columns={[col('rule_code','Rule'),col('field_name','Field'),col('violations','Violations',num),col('failed_rows','Failed rows',num)]}/></Card></div>}}</Status></>;
}
function Simulator({filters,refresh}){
  const [value,setValue]=useState(10),[applied,setApplied]=useState(10);
  const state=useLoad(s=>request('/api/v1/simulate-discount',{}, {signal:s,body:{...filters,reduction_pct:applied}}),[JSON.stringify(filters),applied,refresh]);
  return <><Card title="Define your scenario" sub="Reduce the existing discount proportionally: 10% reduction changes a 20% discount to 18%."><div className="scenario-control"><div><label htmlFor="reduction">Relative discount reduction</label><strong>{value}%</strong></div><input id="reduction" type="range" min="0" max="100" step="1" value={value} onChange={e=>setValue(Number(e.target.value))}/><div className="range-labels"><span>0% · no change</span><span>100% · remove discounts</span></div><button className="btn primary" onClick={()=>value===applied?state.retry():setApplied(value)}>Run simulation <ArrowUpRight size={16}/></button></div></Card>
    <Status state={state}>{r=><><div className="metrics four"><Metric label="Projected revenue" value={money(r.projected_revenue)} detail={'Base: '+money(r.base_revenue)} icon={DollarSign}/><Metric label="Projected profit" value={money(r.projected_profit)} detail={'Base: '+money(r.base_profit)} icon={TrendingUp}/><Metric label="Incremental profit" value={money(r.incremental_profit)} detail={r.reduction_pct+'% relative reduction'} icon={ArrowUpRight}/><Metric label="Projected margin" value={pct(r.projected_margin_pct)} detail={'Base: '+pct(r.base_margin_pct)} icon={Percent}/></div><Card title="Base versus scenario" sub={num(r.sales_lines)+' selected sales lines'}><ChartFrame rows={[r]}><BarChart data={[{metric:'Revenue',base:r.base_revenue,projected:r.projected_revenue},{metric:'Profit',base:r.base_profit,projected:r.projected_profit}]}><CartesianGrid vertical={false} stroke={C.grid}/><XAxis dataKey="metric" tick={tick}/><YAxis tickFormatter={v=>'$'+compact(v)} tick={tick} width={72}/><Tooltip {...tip}/><Legend/><Bar dataKey="base" name="Base" fill={C.blue} radius={[4,4,0,0]} isAnimationActive={false}/><Bar dataKey="projected" name="Scenario" fill={C.green} radius={[4,4,0,0]} isAnimationActive={false}/></BarChart></ChartFrame></Card><div className="notice"><CircleAlert size={19}/><span>{r.assumption}</span></div></>}</Status></>;
}
function App(){
  const [page,setPage]=useState('overview'),[menu,setMenu]=useState(false),[sales,setSales]=useState({...BASE_FILTERS}),[targets,setTargets]=useState({...TARGET_FILTERS}),[refresh,setRefresh]=useState(0);
  const system=useLoad(s=>Promise.all([request('/health',{},{signal:s}),get('filter-options',{},s)]),[refresh]);
  const opts=system.data?.[1],health=system.data?.[0],filters=useMemo(()=>cleanFilters(sales),[sales]);
  const nav=n=>{setPage(n);setMenu(false);};
  const title=navigation.find(n=>n[0]===page)[1];
  const filterKey=JSON.stringify(filters);
  return <div className="app-shell">
    {menu&&<button className="mobile-overlay" aria-label="Close navigation" onClick={()=>setMenu(false)}/>}
    <aside className={'sidebar '+(menu?'open':'')}>
      <div className="brand"><span className="brand-icon"><ChartNoAxesCombined size={25}/></span><div>OptiMargin<small>RETAIL INTELLIGENCE</small></div></div>
      <nav aria-label="Main navigation">{navigation.map(([id,label,Icon])=><button key={id} className={'nav-item '+(page===id?'active':'')} aria-current={page===id?'page':undefined} onClick={()=>nav(id)}><Icon size={19}/>{label}</button>)}</nav>
      <div className="sidebar-foot"><span className={'connection-dot '+(health?.status==='ok'?'connected':'')}/><div>{system.loading?'Connecting…':health?.status==='ok'?'Database connected':'Connection unavailable'}<small>Local analytics service</small></div></div>
    </aside>
    <main><header className="topbar"><button className="menu-button" aria-label="Open navigation" onClick={()=>setMenu(true)}>{menu?<X/>:<Menu/>}</button><span className="breadcrumb">Analytics <ChevronRight size={14}/> <strong>{title}</strong></span><div className="top-actions"><span className="dataset"><span className="connection-dot connected"/> Synthetic retail dataset</span><button className="btn secondary" onClick={()=>setRefresh(x=>x+1)}><RefreshCw size={16}/> Refresh</button></div></header>
      <div className="content"><div className="page-heading"><div><h1>{title}</h1><p>{descriptions[page]}</p></div>{page!=='quality'&&opts?.min_date&&<span className="period">{opts.min_date} — {opts.max_date}</span>}</div>
      {system.error&&<div className="notice danger"><CircleAlert size={18}/><span>{system.error}</span><button className="btn secondary" onClick={system.retry}>Retry connection</button></div>}
      {page==='targets'?<Filters targets options={opts} applied={targets} onApply={setTargets}/>:page!=='quality'?<Filters options={opts} applied={sales} onApply={setSales}/>:null}
      {page==='overview'&&<Overview filters={filters} refresh={refresh}/>}
      {page==='profit'&&<Profit key={filterKey} filters={filters} refresh={refresh}/>}
      {page==='targets'&&<Targets filters={targets} refresh={refresh}/>}
      {page==='customers'&&<Customers key={filterKey} filters={filters} refresh={refresh}/>}
      {page==='quality'&&<Quality refresh={refresh}/>}
      {page==='simulator'&&<Simulator filters={filters} refresh={refresh}/>}
      <footer>OptiMargin • PostgreSQL / FastAPI • USD · source-reported revenue and profit</footer>
      </div>
    </main>
  </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
