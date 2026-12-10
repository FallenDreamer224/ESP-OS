'use strict';
const Stream=require('../firmware/core/remote_web/controller.js').Stream;
const lines=require('node:readline').createInterface({input:process.stdin,crlfDelay:Infinity});let link,started=false;
function emit(value){process.stdout.write(JSON.stringify(value)+'\n');}
lines.on('line',async line=>{
 try {
  if(line.length>512)throw Error('Bridge input bound');const value=JSON.parse(line);
  if(!started){
   started=true;link=new Stream('ws://192.168.4.1:7342/stream',value.token,{socketFactory:(url,protocols)=>new WebSocket(url,{protocols,headers:{Origin:'http://192.168.4.1:7342'}}),onFatal:error=>emit({event:'closed',reason:error.message})});await link.ready;emit({ready:true});return;
  }
  if(!Number.isInteger(value.id)||value.id<1||typeof value.path!=='string'||typeof value.payload!=='string')throw Error('Bridge frame');
  const data=await link.send(value.path,value.payload);emit({id:value.id,data});
 }catch(error){emit({id:0,error:error.message});}
});
lines.on('close',()=>{if(link)link.close();setTimeout(()=>process.exit(0),200).unref();});
process.stdout.on('error',()=>process.exit(1));
