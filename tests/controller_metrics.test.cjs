const {test}=require('node:test');const assert=require('node:assert/strict');
const {Metrics}=require('../firmware/core/remote_web/controller.js');
test('numeric timing correlates exact ACK IDs without subtracting device clocks',()=>{
 const m=new Metrics(()=>0);m.observe(1,{path:'/action',sent:20},{ok:true,id:7},40);m.observe(2,{path:'/beat',sent:50},{ok:true,last_ack:7},100);const s=m.summary();assert.equal(s[5],1);assert.equal(s[6],80000);assert.equal(s[1],2);assert.equal(m.waiting.size,0);
});
test('later ACK does not fabricate execution for skipped or cancelled identifiers',()=>{
 const m=new Metrics(()=>0);m.observe(1,{path:'/action',sent:0},{ok:true,id:1},2);m.observe(2,{path:'/action',sent:5},{ok:true,id:2},10);m.observe(3,{path:'/beat',sent:20},{ok:true,last_ack:2},30);assert.equal(m.ackCount,1);assert.equal(m.lost,1);
});
test('metrics arrays, action waiters and integer report stay bounded',()=>{
 const m=new Metrics(()=>0);for(let i=1;i<=1000;i++)m.observe(i,{path:'/action',sent:0},{ok:true,id:i},i);assert.equal(m.rtts.length,256);assert.equal(m.waiting.size,16);const report=m.summary({queueHigh:4,coalesced:1000000000,dropped:1000000000});assert.equal(report.length,15);assert.ok(('4294967294 /beat '+report.join(',')).length<=160);
});
test('diagnostics never retain action payloads or credentials',()=>{
 const m=new Metrics(()=>0);m.observe(1,{path:'/action',sent:1,payload:'PRIVATE_TEXT',token:'SECRET'},{ok:true,id:1},5);const json=JSON.stringify(m);assert.ok(!json.includes('PRIVATE_TEXT')&&!json.includes('SECRET'));
});
