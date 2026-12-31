const {open,shelf}=require('./lib.js');const [,,w,h]=process.argv;
(async()=>{const {b,c}=await open({w:+w,h:+h});const p=await c.newPage();
await p.addInitScript(()=>{window.Z=0;new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)Z+=e.value})).observe({type:'layout-shift',buffered:true});});
await p.goto('http://127.0.0.1:19001/?below=1500');await shelf(p);await p.waitForTimeout(500);console.log('content below the shelf, CLS',w,await p.evaluate(()=>Z.toFixed(3)));await b.close();})();
