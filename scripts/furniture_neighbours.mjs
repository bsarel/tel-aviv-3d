// positions of the lamps, benches, bins and bollards that kirya.js draws, so that furniture.js leaves the doubles out
// node furniture_neighbours.mjs > neighbours.json   (run it again whenever kirya_data.js changes)
import * as K from '../kirya_data.js';
const o={lamp:[],bench:[],bin:[],bollard:[]}; for (const [n,v] of Object.entries(K)) { if(!v||typeof v!=='object') continue; const Q=v.square||v; if(Q.lampRows) for(const [ax,c,a0,a1,step] of Q.lampRows) for(let a=a0;a<=a1;a+=step) o.lamp.push(ax==='x'?[a,c]:[c,a]); for(const [k,t] of [['lamps','lamp'],['benches','bench'],['whiteBenches','bench'],['bins','bin'],['bollards','bollard']]) if(Array.isArray(Q[k])) for(const q of Q[k]) o[t].push(k==='whiteBenches'?[(q[0]+q[2])/2,(q[1]+q[3])/2]:[q[0],q[1]]);  }
for(const k in o) o[k]=o[k].map(p=>p.map(v=>Math.round(v*10)/10)); console.log(JSON.stringify(o));
