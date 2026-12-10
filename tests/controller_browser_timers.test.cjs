const {test}=require('node:test');const assert=require('node:assert/strict');const fs=require('node:fs');const vm=require('node:vm');const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../firmware/core/remote_web/controller.js'),'utf8');
function browser(code){
 const identity={},timers=new Map();let next=1;const listeners=new Map();
 const scope={module:{exports:{}},windowIdentity:identity,performance:{now:()=>0},setInterval(){return 1;},clearInterval(){},
  setTimeout:function(callback,ms){if(this.windowIdentity!==identity)throw TypeError('Call only Window.setTimeout on instances of Window');const id=next++;timers.set(id,{callback,ms});return id;},
  clearTimeout:function(id){if(this.windowIdentity!==identity)throw TypeError('Call only Window.clearTimeout on instances of Window');timers.delete(id);}};
 vm.runInNewContext(code,scope);const socket={readyState:0,protocol:'esp-os-remote-v1',bufferedAmount:0,addEventListener:(name,fn)=>listeners.set(name,fn),send(){},close(){this.readyState=3;}};
 return {Ctor:scope.module.exports.Stream,timers,listeners,socket,options:{manual:true,now:()=>0,socketFactory:()=>socket}};
}
test('regression reproduces the iPhone Window receiver error in the previous implementation',()=>{
 const old=source.replace("this.setTimer=options.setTimeout||((callback,ms)=>globalThis.setTimeout(callback,ms));this.clearTimer=options.clearTimeout||(id=>globalThis.clearTimeout(id));","this.setTimer=options.setTimeout||setTimeout;this.clearTimer=options.clearTimeout||clearTimeout;");assert.notEqual(old,source);const f=browser(old);assert.throws(()=>new f.Ctor('ws://192.168.4.1:7342/stream','a'.repeat(32),f.options),/Call only Window.setTimeout/);
});
test('default browser timers use the Window receiver for open, reply and close cleanup',async()=>{
 const f=browser(source),link=new f.Ctor('ws://192.168.4.1:7342/stream','a'.repeat(32),f.options);assert.equal([...f.timers.values()][0].ms,2000);f.socket.readyState=1;f.listeners.get('open')();await link.ready;assert.equal(f.timers.size,0);
 const reply=link.send('/beat');assert.equal([...f.timers.values()][0].ms,2000);f.listeners.get('message')({data:JSON.stringify({n:1,data:{ok:true}})});await reply;assert.equal(f.timers.size,0);link.close();assert.equal(link.running,false);
});
