import test from 'node:test';
import assert from 'node:assert/strict';
import {paramsFor,urlFor,cleanFilters,targetParams,targetSummary,monthlyTargets,csvText,request} from '../src/api.js';
test('filters omit blanks and unknown query parameters',()=>{
 assert.deepEqual(cleanFilters({region:'Central',start_date:'',utm_source:'chatgpt.com'}),{region:'Central'});
 assert.equal(urlFor('/api/v1/kpis',{category:'Office Supplies',offset:0}),' /api/v1/kpis?category=Office+Supplies&offset=0'.trim());
});
test('target query uses month grain and rejects accidental segment injection by omission',()=>{
 assert.deepEqual(targetParams({start_month:'2024-01',end_month:'2025-12',region:'West',category:'Technology'}),{start_month:'2024-01-01',end_month:'2025-12-01',region:'West'});
});
test('target summary excludes unmatched targets and calculates ratio of sums',()=>{
 const rows=[{month_start:'2024-01-01',revenue:120,revenue_target:100},{month_start:'2024-01-01',revenue:80,revenue_target:200},{month_start:'2024-02-01',revenue:50,revenue_target:null}];
 const sum=targetSummary(rows);
 assert.equal(sum.actual,200);assert.equal(sum.target,300);assert.equal(sum.variance,-100);assert.equal(sum.missing,1);assert.ok(Math.abs(sum.achievement-66.66666666666667)<1e-9);
 assert.deepEqual(monthlyTargets(rows).map(x=>[x.revenue,x.revenue_target]),[[200,300],[null,null]]);
});
test('CSV export escapes quotes and formula-like strings',()=>{
 assert.equal(csvText([{a:'=BAD()',b:'He said "hi"',c:-7}],[{key:'a',label:'A'},{key:'b',label:'B'},{key:'c',label:'C'}]),'"A","B","C"\r\n"\'=BAD()","He said ""hi""","-7"');
});
test('requests send encoded paths and correct JSON',async()=>{
 const f=async (url,opts)=>{assert.equal(url,'/api/v1/simulate-discount');assert.equal(opts.method,'POST');assert.equal(opts.body,'{"reduction_pct":10}');return {ok:true,json:async()=>({ok:true})}};
 assert.deepEqual(await request('/api/v1/simulate-discount',{},{body:{reduction_pct:10},fetcher:f}),{ok:true});
});
test('API validation and network failures are visible',async()=>{
 await assert.rejects(request('/api/v1/kpis',{},{fetcher:async()=>({ok:false,status:422,json:async()=>({detail:[{msg:'Invalid dates'}]})})}),/HTTP 422: Invalid dates/);
 await assert.rejects(request('/health',{},{fetcher:async()=>{throw new Error('offline')}}),/Cannot reach the API/);
});
