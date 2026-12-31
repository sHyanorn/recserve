const {chromium}=require('playwright');
const S=process.env.S;
exports.S=S;
exports.open=async(o={})=>{const b=await chromium.launch(o.launch||{});const c=await b.newContext({ignoreHTTPSErrors:true,viewport:{width:o.w||1280,height:o.h||900},deviceScaleFactor:o.s||1});return {b,c};};
exports.shelf=async(p,ms=2500)=>{ // wait until row filled or ms
  await p.waitForFunction(()=>{const x=document.querySelector('.recserve');return x&&!x.hidden},null,{timeout:ms}).catch(()=>{});
  return p.evaluate(()=>{const x=document.querySelector('.recserve');if(!x)return 'NO PLACE';if(x.hidden)return 'hidden; row='+x.querySelector('h2 + div').childNodes.length;
   const li=[...x.querySelectorAll('li')];return li.length?x.querySelector('h2').textContent+' | '+li.map(l=>l.querySelector('a')?.getAttribute('href')+' '+(l.textContent.match(/[$€][\d.]+/)||[''])[0]).join(', '):'TEXT: '+x.innerText.replace(/\s+/g,' ');});};
exports.port={mine:19000,dawn:19001,horizon:19002};
