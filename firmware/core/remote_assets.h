#pragma once
#include <Arduino.h>
namespace os {
const char remoteHTML[] PROGMEM=R"ESP07(<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ESP OS Remote PC</title><link rel="stylesheet" href="/style.css"><script src="/app.js" defer></script></head><body><main>
<header><span class="brand">◈ ESP OS</span><h1>Remote PC</h1><p>Local, approved control through your ESP32.</p><strong id="status" role="status">Not paired</strong></header>
<section id="pairing"><h2>Pair with Windows</h2><p>Enable Remote PC in the Windows app. Enter its single-use code, then approve this request locally.</p><label>Pairing code <input id="code" inputmode="numeric" maxlength="6" autocomplete="off"></label><button id="pair">Request local approval</button><p id="pending"></p><small>Trusted local Wi-Fi only. HTTP has no end-to-end TLS. Credentials stay in this page's memory.</small></section>
<div id="controls" hidden><section data-cap="1"><h2>Touchpad</h2><label>Sensitivity <input id="sensitivity" type="range" min="0.25" max="3" step="0.25" value="1"></label><div id="pad" role="application" aria-label="Relative mouse touchpad" tabindex="0">Drag one finger to move<br>Use Scroll mode for vertical scrolling</div><label><input id="scrollmode" type="checkbox"> Scroll mode</label><label><input id="dragmode" type="checkbox"> Drag with left button (2-second maximum)</label><div class="grid"><button data-action="click:left">Left click</button><button data-action="click:right">Right click</button><button data-action="click:middle">Middle click</button><button data-action="double:left">Double click</button><button data-action="scroll:3">Scroll up</button><button data-action="scroll:-3">Scroll down</button><button data-action="hscroll:-3">Scroll left</button><button data-action="hscroll:3">Scroll right</button></div></section>
<section data-cap="2"><h2>Keyboard</h2><p>Input reaches only a window approved locally in Windows. No command interpreter or unrestricted shortcut scripting.</p><label>Text (48 UTF-8 bytes) <input id="text" maxlength="48" autocomplete="off" spellcheck="false"></label><button id="sendtext">Send text</button><div class="grid"><button data-action="key:left">←</button><button data-action="key:up">↑</button><button data-action="key:down">↓</button><button data-action="key:right">→</button><button data-action="key:enter">Enter</button><button data-action="key:escape">Escape</button><button data-action="key:backspace">Backspace</button><button data-action="key:delete">Delete</button><button data-action="key:tab">Tab</button><button data-action="key:space">Space</button><button data-action="key:home">Home</button><button data-action="key:end">End</button><button data-action="key:pageup">Page up</button><button data-action="key:pagedown">Page down</button><button data-modifier="shift">Hold Shift</button><button data-modifier="ctrl">Hold Control</button><button data-modifier="alt">Hold Alt</button><button data-action="shortcut:selectall">Select all</button><button data-action="shortcut:undo">Undo</button><button data-action="shortcut:redo">Redo</button></div></section>
<section data-cap="4"><h2>Media</h2><div class="grid"><button data-action="media:playpause">Play / pause</button><button data-action="media:stop">Stop</button><button data-action="media:previous">Previous</button><button data-action="media:next">Next</button><button data-action="media:volup">Volume +</button><button data-action="media:voldown">Volume −</button><button data-action="media:mute">Mute</button><button data-action="media:unmute">Unmute</button></div></section>
<section data-cap="8"><h2>Presentation</h2><p>Only a locally approved presentation window accepts these keys.</p><div class="grid"><button data-action="present:start">Start</button><button data-action="present:end">End</button><button data-action="present:previous">Previous slide</button><button data-action="present:next">Next slide</button></div><p id="timer">Controller timer: 0 s</p></section>
<section data-cap="16"><h2>Approved applications</h2><div id="apps" class="grid"></div><p>Only locally configured identifiers can launch. No remote paths or arguments.</p></section>
<section data-cap="32"><h2>Windows host telemetry</h2><pre id="telemetry">Waiting for an actual host sample</pre></section>
<section><h2>Session</h2><p id="activity">No actions submitted</p><button id="cancel">Cancel last pending action</button><button id="disconnect" class="danger">Disconnect and revoke</button><p>Held controls release on timeout or revocation. Use the Windows emergency-stop button at any time.</p></section></div><footer>ESP32 coordinates commands. Windows performs approved actions. No screenshots, clipboard reading or keyboard recording.</footer>
<details><summary>Connection timing</summary><pre id="diagnostics">No approved session measured yet. Controller 0.7.1.</pre></details></main></body></html>
)ESP07";
const char remoteCSS[] PROGMEM=R"ESP07(:root{color-scheme:dark;font:16px system-ui,sans-serif;background:#0d121b;color:#dce5f3}*{box-sizing:border-box}body{margin:0}main{max-width:850px;margin:auto;padding:20px}header{padding:10px 0 20px}.brand{color:#62e6bd;font-weight:700;letter-spacing:.1em}h1{font-size:2rem;margin:.5rem 0}h2{font-size:1.2rem}p,small{line-height:1.55;color:#a5b6ca}section{background:#151e2c;border:1px solid #2c3e55;border-radius:14px;padding:18px;margin-bottom:18px}label{display:block;margin:10px 0}button,input{font:inherit}button{min-height:48px;padding:11px 16px;border:1px solid #3a566e;border-radius:8px;background:#244355;color:#e7f4fa;cursor:pointer}button:disabled{opacity:.4;cursor:not-allowed}button:focus-visible,input:focus-visible,#pad:focus-visible{outline:3px solid #62e6bd;outline-offset:2px}input:not([type=checkbox]):not([type=range]){display:block;width:100%;max-width:100%;background:#0d1725;color:#e7f4fa;padding:12px;border:1px solid #3a566e;border-radius:8px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin-top:12px}.danger{background:#76343d}#pad{touch-action:none;user-select:none;min-height:220px;display:grid;place-content:center;text-align:center;background:#112d35;border:2px solid #62e6bd;border-radius:12px;color:#96d8ca;padding:15px}#status{display:block;color:#62e6bd}pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.6}footer{font-size:.85rem;color:#a5b6ca;padding:15px 0 30px}[hidden]{display:none!important}@media(min-width:650px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}#pad{min-height:300px}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
)ESP07";
const char remoteJS[] PROGMEM=R"ESP07(/* Bounded controller scheduling. No retries of an uncertain mutation. */

'use strict';

class ESPRemoteScheduler {

  constructor(send, options={}) {

    this.send=send;this.now=options.now||(()=>performance.now());

    this.onReply=options.onReply||(()=>{});this.onFatal=options.onFatal||(()=>{});

    this.onBusy=options.onBusy||(()=>{});this.queue=[];this.motion=null;this.queueHigh=0;

    this.running=true;this.inFlight=false;this.urgentInFlight=false;this.canUrgent=options.canUrgent||null;this.lastDispatch=this.now();

    this.lastStatus=this.now()-1800;this.nextAction=0;this.dropped=0;this.coalesced=0;

    this.timer=options.manual?null:setInterval(()=>this.pump(),25);

  }

  stop() {this.running=false;if(this.timer!==null)clearInterval(this.timer);this.queue.length=0;this.motion=null;}

  move(x,y) {

    if(!this.running)return;

    const old=this.motion||{x:0,y:0,time:this.now()};

    if(this.motion)this.coalesced++;

    this.motion={x:Math.max(-128,Math.min(128,old.x+x)),y:Math.max(-128,Math.min(128,old.y+y)),time:this.now()};

  }

  clearMotion() {this.motion=null;}

  enqueue(path,payload='') {

    if(!this.running)return false;

    const time=this.now(),release=/^(mup|kup):/.test(payload);

    if(path==='/disconnect'){this.queue.length=0;this.motion=null;this.queue.push({path,payload,time,release:true});this.disconnecting=true;this.pump();return true;}

    if(release){

      this.motion=null;const down=payload.replace(/^mup:/,'mdown:').replace(/^kup:/,'kdown:');

      const pending=this.queue.findIndex(x=>x.payload===down);

      if(pending>=0){this.queue.splice(pending,1);return true;}

      if(this.queue.length>=4)this.queue.pop();

    }

    const tail=this.queue[this.queue.length-1],match=/^(h?scroll):(-?\d+)$/.exec(payload);

    if(match&&tail&&tail.path==='/action'&&tail.payload.startsWith(match[1]+':')){

      const sum=Math.max(-5,Math.min(5,Number(tail.payload.split(':')[1])+Number(match[2])));

      tail.payload=match[1]+':'+sum;tail.time=time;this.coalesced++;return true;

    }

    if(this.queue.length>=4){this.dropped++;this.onBusy('Controller busy — action was not sent');return false;}

    const item={path,payload,time,release};if(release)this.queue.unshift(item);else this.queue.push(item);this.queueHigh=Math.max(this.queueHigh,this.queue.length);

    this.pump();return true;

  }

  pump() {

    if(!this.running)return;
    if(this.inFlight||this.urgentInFlight){
      if(this.inFlight&&!this.urgentInFlight&&this.queue[0]?.release&&this.canUrgent&&this.canUrgent())this.dispatch(this.queue.shift(),true);
      return;
    }

    const now=this.now();let item=null;

    while(this.queue.length&&now-this.queue[0].time>500&&!this.queue[0].release){this.queue.shift();this.dropped++;this.onBusy('Stale local action discarded; no input was sent');}

    if(this.queue.length&&this.queue[0].release)item=this.queue.shift();

    else if(!this.disconnecting&&now-this.lastDispatch>=600)item={path:'/beat',payload:'',time:now};

    else if(!this.disconnecting&&now-this.lastStatus>=2000&&(!this.motion||now-this.lastStatus>=5000))item={path:'/status',payload:'',time:now};

    else if(this.queue.length&&now>=this.nextAction)item=this.queue.shift();

    else if(this.motion&&now>=this.nextAction){

      const motion=this.motion;this.motion=null;

      if(now-motion.time<=250){const x=Math.round(motion.x),y=Math.round(motion.y);if(x||y)item={path:'/action',payload:'move:'+x+','+y,time:now};}

      else this.dropped++;

    }

    if(!item)return;

    if(item.path==='/action')this.nextAction=now+50;

    if(item.path==='/status')this.lastStatus=now;

    // Device liveness starts at request receipt, not at delayed reply arrival.

    this.dispatch(item,false);
  }

  dispatch(item,urgent) {
    this.lastDispatch=this.now();if(urgent)this.urgentInFlight=true;else this.inFlight=true;
    Promise.resolve().then(()=>this.send(item.path,item.payload)).then(reply=>{
      if(!this.running)return;
      this.onReply(reply,item.path,item.payload.split(':')[0]);
      if(item.path==='/disconnect')this.stop();
    }).catch(error=>{
      if(!this.running)return;
      if(error.message==='E_RATE'||error.message==='E_STATE'||error.message==='E_PERMISSION')this.onBusy(error.message);
      else {this.stop();this.onFatal(error);}
    }).finally(()=>{if(urgent)this.urgentInFlight=false;else this.inFlight=false;if(this.running)this.pump();});
  }

}

if(typeof module==='object'&&module.exports)module.exports=ESPRemoteScheduler;



/* One locally approved WebSocket; header-only credential, bounded correlation. */

/* Numeric bounded diagnostics; no payload, credential, title or typed text. */
class ESPRemoteMetrics {
  constructor(now){this.now=now;this.rtts=[];this.acks=[];this.waiting=new Map();this.replyCount=0;this.ackCount=0;this.lastSequence=0;this.loopLag=0;this.pendingHigh=0;this.lost=0;this.lastTick=now();this.lastFailure=null;}
  bounded(list,value){list.push(Math.max(0,value));if(list.length>256)list.shift();}
  percentile(list,f){if(!list.length)return 0;const sorted=[...list].sort((a,b)=>a-b);if(f===.5){const middle=(sorted.length-1)/2;return (sorted[Math.floor(middle)]+sorted[Math.ceil(middle)])/2;}return sorted[Math.max(0,Math.ceil(sorted.length*f)-1)];}
  observe(n,item,data,received){
    this.lastSequence=n;this.replyCount++;this.bounded(this.rtts,received-item.sent);
    if(item.path==='/action'&&data.ok&&Number.isInteger(data.id)&&data.id>0){
      if(!this.waiting.has(data.id)){
        if(this.waiting.size>=16){this.waiting.delete(this.waiting.keys().next().value);this.lost++;}
        this.waiting.set(data.id,item.sent);
      }
    }
    const ack=Number.isInteger(data.last_ack)?data.last_ack:data.state&&data.state.last_ack;
    if(Number.isInteger(ack)&&ack>0){
      if(this.waiting.has(ack)){this.bounded(this.acks,received-this.waiting.get(ack));this.ackCount++;this.waiting.delete(ack);}
      // A later ACK does not prove a skipped/cancelled action executed. Count
      // only the exact observed ID and report other measurement samples lost.
      for(const id of this.waiting.keys())if(id<ack){this.waiting.delete(id);this.lost++;}
    }
  }
  tick(now){this.loopLag=Math.max(this.loopLag,Math.max(0,now-this.lastTick-100));this.lastTick=now;}
  summary(local={}){
    const quantile=(list,f)=>Math.round(Math.min(10000000,this.percentile(list,f)*1000));
    return [this.lastSequence,this.replyCount,quantile(this.rtts,.5),quantile(this.rtts,.95),quantile(this.rtts,1),this.ackCount,quantile(this.acks,.5),quantile(this.acks,.95),quantile(this.acks,1),Math.round(Math.min(60000,this.loopLag)),local.queueHigh||0,local.coalesced||0,local.dropped||0,this.lost,this.pendingHigh].map(x=>Math.max(0,Math.min(1000000000,Math.round(x))));
  }
  describe(local={}){
    const s=this.summary(local);return 'Browser response samples '+s[1]+' (last 256 retained)\nResponse median / p95 / max: '+[s[2],s[3],s[4]].map(v=>(v/1000).toFixed(1)).join(' / ')+' ms\nExact ACK observations '+s[5]+' · request start to observed ACK median / p95 / max: '+[s[6],s[7],s[8]].map(v=>(v/1000).toFixed(1)).join(' / ')+' ms\nEvent-loop delay max '+s[9]+' ms · pending replies max '+s[14]+'\nUnsent queue max '+s[10]+' · coalesced '+s[11]+' · stale/dropped '+s[12]+' · unobserved ACK samples '+s[13]+(this.lastFailure?'\nLast stop: '+this.lastFailure:'');
  }
}

class ESPRemoteStream {

  constructor(url,token,options={}) {

    this.now=options.now||(()=>performance.now());this.onFatal=options.onFatal||(()=>{});

    this.setTimer=options.setTimeout||((callback,ms)=>globalThis.setTimeout(callback,ms));this.clearTimer=options.clearTimeout||(id=>globalThis.clearTimeout(id));

    this.running=true;this.opened=false;this.sequence=0;this.receivedSequence=0;

    this.pending=new Map();this.beat=null;this.lastSent=this.lastReceived=this.now();this.metrics=new ESPRemoteMetrics(this.now);this.diagnostics=options.diagnostics===true;this.local=options.local||(()=>({}));

    this.ready=new Promise((resolve,reject)=>{this.resolveOpen=resolve;this.rejectOpen=reject;});

    this.openTimer=this.setTimer(()=>this.fail(Error('Controller connection timed out; input stopped')),2000);

    this.interval=options.manual?null:setInterval(()=>this.tick(),100);

    try {

      if(!/^[0-9a-f]{32}$/.test(token))throw Error('E_AUTH');

      this.socket=(options.socketFactory||((u,p)=>new WebSocket(u,p)))(url,['esp-os-remote-v1','auth.'+token]);

      this.socket.addEventListener('open',()=>{

        if(!this.running)return;

        if(this.socket.protocol!=='esp-os-remote-v1'){this.fail(Error('Controller protocol mismatch'));return;}

        this.clearTimer(this.openTimer);this.opened=true;this.lastReceived=this.now();this.resolveOpen();

      });

      this.socket.addEventListener('message',event=>this.message(event.data));

      this.socket.addEventListener('error',()=>this.fail(Error('Controller connection failed; input stopped')));

      this.socket.addEventListener('close',event=>this.fail(Error(event.reason||'Controller connection closed; input stopped')));

    } catch(error){this.fail(error);}

  }

  fail(error,notify=true) {

    if(!this.running)return;

    this.metrics.lastFailure=error.message;this.running=false;this.clearTimer(this.openTimer);if(this.interval!==null)clearInterval(this.interval);

    this.rejectOpen(error);

    for(const item of this.pending.values()){this.clearTimer(item.timer);item.reject(error);}

    this.pending.clear();this.beat=null;

    try{if(this.socket&&this.socket.readyState<2)this.socket.close(1000);}catch(_){}

    if(notify)this.onFatal(error);

  }

  close(){this.fail(Error('Controller closed locally'),false);}

  send(path,payload='') {

    if(!this.running||!this.opened||this.socket.readyState!==1)return Promise.reject(Error('Controller unavailable'));

    if(path==='/beat'&&this.beat)return this.beat;

    if(!['/action','/beat','/status','/cancel','/disconnect'].includes(path)||this.pending.size>=2||this.socket.bufferedAmount>1024||this.sequence>=0xfffffffe)return Promise.reject(Error('Controller transport limit; input stopped'));

    if(path==='/beat'&&!payload&&this.diagnostics)payload=this.metrics.summary(this.local()).join(',');
    const n=this.sequence+1,body=String(n)+' '+path+(payload?' '+payload:'');

    if(body.length>160||/[^\x20-\x7e]/.test(body))return Promise.reject(Error('E_INPUT'));

    const promise=new Promise((resolve,reject)=>{

      const timer=this.setTimer(()=>this.fail(Error('Request timed out at '+path+'; input stopped')),2000);

      this.pending.set(n,{path,resolve,reject,timer,sent:this.now()});this.metrics.pendingHigh=Math.max(this.metrics.pendingHigh,this.pending.size);this.sequence=n;this.lastSent=this.now();

      try{this.socket.send(body);}catch(error){this.fail(error);}

    });

    if(path==='/beat'){

      this.beat=promise;const clear=()=>{if(this.beat===promise)this.beat=null;};promise.then(clear,clear);

    }

    return promise;

  }

  message(text) {

    if(!this.running)return;

    try {

      if(typeof text!=='string'||text.length>2044)throw Error('Invalid controller frame');

      const value=JSON.parse(text);

      if(!value||Array.isArray(value)||Object.keys(value).length!==2||!Number.isInteger(value.n)||value.n!==this.receivedSequence+1||!value.data||typeof value.data.ok!=='boolean')throw Error('Invalid controller response');

      const item=this.pending.get(value.n);if(!item)throw Error('Unexpected controller response');
      if(this.now()-item.sent>=2000)throw Error('Request timed out at '+item.path+'; input stopped');
      if(this.now()-this.lastReceived>=2000)throw Error('Controller reply heartbeat timed out; input stopped');

      this.pending.delete(value.n);this.clearTimer(item.timer);this.receivedSequence=value.n;this.lastReceived=this.now();this.metrics.observe(value.n,item,value.data,this.lastReceived);

      if(value.data.ok)item.resolve(value.data);

      else {

        const error=Error(value.data.reason||value.data.code||'Rejected');item.reject(error);

        if(item.path==='/beat'||!['E_RATE','E_STATE','E_PERMISSION','E_INPUT','E_ACTION'].includes(error.message))this.fail(error);

      }

    }catch(error){this.fail(error);}

  }

  tick() {

    if(!this.running||!this.opened)return;

    const now=this.now();this.metrics.tick(now);

    if(now-this.lastReceived>=2000){this.fail(Error('Controller reply heartbeat timed out; input stopped'));return;}

    // A slow action reply cannot queue ahead of presence traffic. The same

    // ordered stream allocates exact sequences for both, with at most two waits.

    if(now-this.lastSent>=600&&!this.beat&&this.pending.size<2)this.send('/beat').catch(error=>this.fail(error));

  }

}

if(typeof module==='object'&&module.exports){module.exports.Stream=ESPRemoteStream;module.exports.Metrics=ESPRemoteMetrics;}



if(typeof document!=='undefined'){

const $=id=>document.getElementById(id);

let token='',nonce='',seq=0,session=0,permissions=0,channel=null,stream=null,lastAction=0,point=null,held=false,presentationStart=0,pairing=false;

const encode=s=>Array.from(new TextEncoder().encode(s),x=>x.toString(16).padStart(2,'0')).join('');

const reasons={E_SERVICE:'Remote PC service stopped; input released',service_stopped:'Remote PC service stopped; input released',local_revocation:'Session revoked locally; input released',controller_disconnected:'Controller connection closed; input released',wifi_stopped:'ESP32 Wi-Fi stopped; input released',USB_session_changed:'USB connection changed; fresh local approval required',E_AUTH:'Session credentials rejected; fresh local approval required',controller_timeout:'The phone heartbeat was lost; input was released',grant_expired:'The local approval expired (five-minute grant); pair again',E_TARGET:'The approved window check failed; bring it to the front and pair again',host_heartbeat_expired:'The USB host heartbeat was lost; input was released',ack_expired:'An action acknowledgment timed out; input was released',queued_action_expired:'A queued action expired; input was released'};

function status(text){$('status').textContent=text;}

function showTiming(){if(stream&&$('diagnostics'))$('diagnostics').textContent=stream.metrics.describe(channel||{});}
function stop(text){showTiming();if(channel)channel.stop();channel=null;if(stream)stream.close();stream=null;token='';permissions=0;point=null;held=false;$('controls').hidden=true;$('pairing').hidden=false;status(text);}

async function raw(path,body,auth=''){

  let timedOut=false;const abort=new AbortController(),timer=setTimeout(()=>{timedOut=true;abort.abort();},path==='/pair'||path==='/claim'?5000:2000);

  try{

    const response=await fetch(path,{method:'POST',headers:{'Content-Type':'text/plain',...(auth?{'Authorization':'Bearer '+auth}:{})},body,cache:'no-store',credentials:'omit',signal:abort.signal});

    if(!response.ok)throw Error('HTTP '+response.status);

    const value=await response.json();

    if(!value.ok)throw Error(reasons[value.reason]||value.code||'Rejected');

    return value;

  }catch(error){if(error.name==='AbortError')throw Error((timedOut?'Request timed out':'Browser cancelled request')+' at '+path+'; input stopped');throw error;}

  finally{clearTimeout(timer);}

}

function render(value,path,kind){showTiming();

  if(path==='/action'){lastAction=value.id;$('activity').textContent='Action '+value.id+' accepted · unsent movements coalesced '+channel.coalesced;return;}

  if(path==='/cancel'){$('activity').textContent='Pending action cancelled';return;}

  if(path==='/disconnect'){stop('Disconnected — fresh local enable and approval required');return;}

  if(value.state){

    const v=value.state,remaining=Math.ceil((v.grant_remaining_ms||0)/1000);

    status('Paired · host '+(v.host_online?'online':'offline')+' · approval '+Math.floor(remaining/60)+':'+String(remaining%60).padStart(2,'0')+' remaining');

    $('activity').textContent='Accepted '+v.accepted+' · host acknowledged '+v.acked+' · last ACK '+v.last_ack+' · queued '+v.queued;

    const h=value.host;if(h){const n=x=>x<0?'unavailable':String(x);$('telemetry').textContent='Windows CPU: '+n(h[0]/10)+'%\nRAM used / available: '+n(h[1])+' / '+n(h[2])+' MiB\nSystem storage used: '+n(h[3]/10)+'%\nHost uptime: '+n(h[4])+' s\nBattery: '+n(h[5])+'%\nGPU: '+n(h[6])+'% · '+n(h[7])+' / '+n(h[8])+' MiB\nVolume: '+n(h[9])+'%\nESP OS process CPU: '+n(h[10]/10)+'% · RAM '+n(h[11])+' MiB';}

    $('apps').replaceChildren(...value.apps.map(app=>{const b=document.createElement('button');b.textContent=app.name;b.onclick=()=>action('launch:'+app.id);return b;}));

  }

}

function action(payload){if(!channel)return false;const accepted=channel.enqueue('/action',payload);if(accepted&&payload==='present:start')presentationStart=performance.now();if(accepted&&payload==='present:end')presentationStart=0;return accepted;}

$('pair').onclick=async()=>{

  if(pairing)return;pairing=true;$('pair').disabled=true;

  try{

    if(!/^\d{6}$/.test($('code').value))throw Error('Enter six digits');

    nonce=Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');

    const request=await raw('/pair',$('code').value+' '+nonce);$('code').value='';$('pending').textContent='Request '+request.pending+' — approve this identifier in Windows';status('Waiting for local approval');

    const end=performance.now()+30000;

    while(performance.now()<end){

      await new Promise(r=>setTimeout(r,300));const claim=await raw('/claim',nonce);if(claim.waiting)continue;

      token=claim.token;session=claim.session;permissions=claim.permissions;seq=0;

      const credential=token,url=new URL('/stream',location.href);url.protocol=url.protocol==='https:'?'wss:':'ws:';let own;

      let link;link=new ESPRemoteStream(url.href,credential,{diagnostics:claim.diagnostics===1,local:()=>channel||{},onFatal:error=>{if(stream===link)stop((reasons[error.message]||error.message)+' — fresh local approval required');}});stream=link;await link.ready;

      own=new ESPRemoteScheduler((path,payload)=>link.send(path,payload),{canUrgent:()=>link.running&&link.pending.size<2,onReply:(v,p,k)=>{if(channel===own)render(v,p,k);},onBusy:message=>{$('activity').textContent=message;},onFatal:error=>{if(channel===own)stop((reasons[error.message]||error.message)+' — fresh local approval required');}});

      if(channel)channel.stop();channel=own;$('controls').hidden=false;$('pairing').hidden=true;

      document.querySelectorAll('[data-cap]').forEach(x=>x.hidden=!(permissions&Number(x.dataset.cap)));status('Paired · local approval active');channel.pump();return;

    }

    throw Error('Approval expired');

  }catch(error){stop(error.message);}finally{pairing=false;$('pair').disabled=false;}

};

document.querySelectorAll('[data-modifier]').forEach(button=>{let pressed=false;button.onpointerdown=event=>{if(pressed)return;event.preventDefault();button.setPointerCapture(event.pointerId);pressed=action('kdown:'+button.dataset.modifier);};button.onpointerup=button.onpointercancel=button.onlostpointercapture=()=>{if(pressed){pressed=false;action('kup:'+button.dataset.modifier);}};});

document.querySelectorAll('[data-action]').forEach(button=>button.onclick=()=>action(button.dataset.action));

$('sendtext').onclick=()=>{const text=$('text').value,bytes=new TextEncoder().encode(text);if(!text||bytes.length>48||/[\u0000-\u001f\u007f-\u009f]/u.test(text)){$('activity').textContent='Use 1–48 UTF-8 bytes without control characters';return;}if(action('text:'+encode(text)))$('text').value='';};

$('cancel').onclick=()=>{if(channel){channel.queue.length=0;channel.clearMotion();if(lastAction)channel.enqueue('/cancel',String(lastAction));}};

$('disconnect').onclick=()=>{if(channel)channel.enqueue('/disconnect');};

const pad=$('pad');

pad.onpointerdown=event=>{if(!channel||!(permissions&1))return;event.preventDefault();pad.setPointerCapture(event.pointerId);point={x:event.clientX,y:event.clientY};if($('dragmode').checked){held=action('mdown:left');}};

pad.onpointermove=event=>{if(!point||!channel)return;event.preventDefault();const gain=Number($('sensitivity').value),x=event.clientX-point.x,y=event.clientY-point.y;point={x:event.clientX,y:event.clientY};if($('scrollmode').checked){if(Math.abs(y)>3)action('scroll:'+Math.max(-5,Math.min(5,Math.round(-y/10))));}else channel.move(x*gain,y*gain);};

function release(){point=null;if(channel){channel.clearMotion();channel.pump();}if(held){held=false;action('mup:left');}}

pad.onpointerup=release;pad.onpointercancel=release;pad.onlostpointercapture=release;

setInterval(()=>$('timer').textContent='Controller timer: '+(presentationStart?Math.floor((performance.now()-presentationStart)/1000):0)+' s',1000);

addEventListener('pagehide',()=>stop('Controller page closed; input stopped'));

document.addEventListener('visibilitychange',()=>{if(document.hidden&&stream)stop('Controller page hidden; input stopped — fresh local approval required');});

}

)ESP07";
}
