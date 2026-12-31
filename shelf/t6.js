const {open,shelf}=require('./lib.js');const fs=require('fs');const D=JSON.parse(fs.readFileSync('shop/data0.json'));
(async()=>{const {b,c}=await open();const all=Object.keys(D.customers).filter(x=>x);const n={};let bad=0;const lists={};
await Promise.all([0,1,2,3].map(async k=>{const c=await b.newContext({ignoreHTTPSErrors:true});const p=await c.newPage();for(const w of all.filter((_,i)=>i%4==k)){await p.goto('http://127.0.0.1:19000/login?as='+w);await p.goto('http://127.0.0.1:19000/');const s=await shelf(p,2500);const h=[...s.matchAll(/products\/([\w-]+)/g)].map(m=>m[1]);
const had=new Set(D.customers[w].flatMap(o=>o.lines));const paid=new Set(D.customers[w].filter(o=>/paid|part/.test(o.financial_status)&&!o.cancelled).flatMap(o=>o.lines));
const x=h.filter(i=>had.has(i));if(h.length!=4||x.length){bad++;console.log(w,D.customers[w].length,'orders',paid.size,'things',s,'BOUGHT:',x,'paid:',x.filter(i=>paid.has(i)));}lists[h]=(lists[h]||0)+1;n[h.length]=(n[h.length]||0)+1}}));
console.log(n,'bad',bad,'different lists',Object.keys(lists).length);await b.close();})();
