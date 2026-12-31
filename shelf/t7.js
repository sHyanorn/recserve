const {chromium}=require('playwright');const {shelf}=require('./lib.js');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium',ignoreDefaultArgs:['--disable-back-forward-cache']});
const c=await b.newContext({ignoreHTTPSErrors:true});const p=await c.newPage();const u='http://127.0.0.1:19002';const q=()=>shelf(p,2500);
await p.goto(u+'/');console.log('visitor       ',await q());
await p.goto(u+'/login?as=jane2001@example.com');await p.goto(u+'/');console.log('2001          ',await q());
await p.evaluate(()=>window.mark=1);
await p.goto(u+'/products/thing-19');console.log('2001 on 19    ',await q());
// buys thing-19
await p.request.get(u+'/ctl?who=jane2001@example.com&buy=thing-19');
await p.goBack({waitUntil:'commit',timeout:5000});console.log('back after buy, from memory:',await p.evaluate(()=>window.mark),await q());
await p.goto(u+'/');console.log('after buying  ',await q());await p.evaluate(()=>window.mark=2);
await p.goto(u+'/logout');await p.goBack({waitUntil:'commit',timeout:5000});const first=await p.evaluate(()=>[window.mark,document.querySelector('header').textContent,document.querySelector('.recserve').hidden,document.querySelectorAll('.recserve li').length]);
await p.waitForTimeout(1500);console.log('out, back: memory/header/hidden/cards at once',first,'then',await q());
await p.goto(u+'/');console.log('out, home     ',await q());
await p.goto(u+'/login?as=jane1042@example.com');await p.goto(u+'/');console.log('1042          ',await q());
await p.goto(u+'/login?as=nobody@example.com');await p.goto(u+'/');console.log('no orders     ',await q());
await p.request.get(u+'/ctl?who=nobody@example.com&buy=thing-06');await p.goto(u+'/');console.log('first purchase',await q());
const r=await p.request.get(u+'/ctl?sold=thing-16');await p.goto(u+'/');console.log('16 sold out   ',await q());await p.goto(u+'/logout');await p.goto(u+'/');console.log('visitor, 16 out',await q());await p.request.get(u+'/ctl?sold=x');
await b.close();})();
