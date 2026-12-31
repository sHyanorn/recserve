const {chromium} = require('playwright'); const http = require('http');
const B = 'http://127.0.0.1:19000', G = 'https://localhost';
let bad = 0; const ok = (what, yes, more = '') => { bad += !yes; console.log((yes ? 'ok   ' : 'FAIL ') + what + ' ' + more); };
const J = 'jane2001@example.com';
(async () => {
  const browser = await chromium.launch({channel: 'chromium', ignoreDefaultArgs: ['--disable-back-forward-cache']});
  const fresh = async who => { const c = await browser.newContext({ignoreHTTPSErrors: true}); const p = await c.newPage(); if (who) await p.goto(B + '/login?as=' + encodeURIComponent(who)); return p; };
  const names = p => p.evaluate(() => { const e = document.querySelector('[id^=recserve-]'); return e.hidden ? [] : [...e.querySelectorAll('li a')].map(l => l.getAttribute('href').split('/').pop()).filter((x, i, a) => a.indexOf(x) === i); });
  const see = async (p, url) => { await p.goto(B + url); await p.waitForLoadState('networkidle'); return names(p); };
  let p = await fresh(); const v = await see(p, '/');
  // what the browser sends to the gateway
  p = await fresh(J); const sent = []; p.on('request', r => { if (r.url().startsWith(G)) sent.push({m: r.method(), h: r.headers(), b: r.postData()}); }); await see(p, '/');
  ok('one request to the gateway, a POST without a preflight, cookie or address', sent.length === 1 && sent[0].m === 'POST' && !sent[0].h.cookie && !/jane|user_id|email/.test(sent[0].b + JSON.stringify(sent[0].h)), JSON.stringify(sent[0].h) + sent[0].b.slice(0, 90));
  // many orders, orders that are undone, products that are gone
  p = await fresh('many@x'); let body; p.on('request', r => { if (r.url().startsWith(G)) body = JSON.parse(r.postData()); }); const many = await see(p, '/');
  ok('60 orders of 20: 50 orders go, signed', body.bought.trim().split(' ').length === 1000 && body.signature.length === 64 && many.length === 4, many.join());
  p = await fresh('undone@x'); p.on('request', r => { if (r.url().startsWith(G)) body = JSON.parse(r.postData()); }); ok('refunded, voided and cancelled orders are not sent', String(await see(p, '/')) === String(v) && !body.bought.trim());
  p = await fresh('gone@x'); p.on('request', r => { if (r.url().startsWith(G)) body = JSON.parse(r.postData()); }); ok('a product that is gone is not sent, one that the bundle lacks does no harm', String(await see(p, '/')) === String(v) && body.bought.trim().split(' ').length === 1, JSON.stringify(body));
  // another shop's page
  const evil = http.createServer((q, r) => { r.setHeader('content-type', 'text/html'); r.end('<h1>another shop</h1>'); }).listen(19077);
  p = await fresh(J); await p.goto('http://127.0.0.1:19077/');
  ok('another page cannot read what the customer bought', (await p.evaluate(u => fetch(u, {credentials: 'include'}).then(r => r.text(), e => 'refused: ' + e.message), B + '/search?section_id=recserve-shelf&q=recserve:bought')).startsWith('refused'));
  const got = await p.evaluate(g => fetch(g + '/v1/shelf', {method: 'POST', credentials: 'omit', body: '{"bought":" thing-01:1797000000","signature":"' + 'ab'.repeat(32) + '"}'}).then(r => r.text()), G); const nob = await p.evaluate(g => fetch(g + '/v1/shelf', {method: 'POST', body: '{}'}).then(r => r.text()), G); ok('made-up purchases get nobody\'s answer', got === nob, got.slice(0, 80));
  ok('with a customer\'s ID it is refused', await p.evaluate(g => fetch(g + '/v1/shelf', {method: 'POST', body: '{"user_id":"x"}'}).then(r => r.status), G) === 400);
  // a page from a cache: the customer's own page given to a visitor, and a visitor's to the customer
  p = await fresh(); ok('a visitor who is given a customer\'s page gets a visitor\'s row', String(await see(p, '/?kept=' + J)) === String(v) && (await p.textContent('header')).includes('Hello'));
  p = await fresh(J); const none = await see(p, '/?kept='); ok('a customer who is given a visitor\'s page gets a visitor\'s row', String(none) === String(v) && (await p.textContent('header')).includes('Log in'));
  // words from an address
  p = await fresh(); let ran = false; p.on('dialog', d => { ran = true; d.dismiss(); });
  for (const q of ['recserve::<img src=x onerror=alert(1)>', 'recserve:<script>alert(1)</script>:thing-01', 'recserve:bought:<img src=x onerror=alert(1)>', "'-alert(1)-'"]) for (const s of ['&section_id=recserve-shelf', '']) { const r = await (await p.request.get(B + '/search?q=' + encodeURIComponent(q) + s)).text(); if (r.includes('<img src=x') || r.includes('<script>alert')) ran = true; await p.goto(B + '/search?q=' + encodeURIComponent(q) + s); }
  ok('a script in the address does not come into the page', !ran);
  // a gateway that lies
  const lie = async (what, status, text, design = '') => { const p = await fresh(); let ran = false; p.on('dialog', d => { ran = true; d.dismiss(); }); await p.route(G + '/**', r => r.fulfill({status, body: text, headers: {'access-control-allow-origin': '*'}})); const row = await see(p, '/' + design); ok(what, !ran && !(await p.$('[id^=recserve-] img[src="x"]')), row.length + ' ' + (design ? (await p.textContent('[id^=recserve-] h2 + div')).slice(0, 200) : '')); };
  await lie('a gateway that answers HTML as an ID', 200, '{"items":["<img src=x onerror=alert(1)>"]}'); await lie('the same in an error, in the editor', 400, '{"error":"<img src=x onerror=alert(1)>"}', '?design=1');
  await lie('another service at the address', 200, '<html>hello</html>', '?design=1'); await lie('no items', 200, '{}', '?design=1'); await lie('503', 503, '{"error":"overloaded: retry later"}', '?design=1');
  // a gateway that hangs
  p = await fresh(); await p.route(G + '/**', () => {}); let t = Date.now(); await p.goto(B + '/?design=1'); const loaded = Date.now() - t; await p.waitForFunction(() => !document.querySelector('[id^=recserve-]').hidden); ok('a gateway that hangs: the page came in', loaded < 1500, loaded + ' ms, the line after ' + (Date.now() - t) + ': ' + (await p.textContent('[id^=recserve-] h2 + div')).slice(0, 160));
  // a shelf on its way when the page goes
  p = await fresh(J); await p.route(G + '/**', async r => { await new Promise(f => setTimeout(f, 700)); await r.continue().catch(() => {}); }); await p.goto(B + '/', {waitUntil: 'load'}); await p.goto(B + '/logout'); await p.goBack({waitUntil: 'commit'}); await p.waitForTimeout(2500);
  ok('a shelf that was on its way at the logout is not shown after Back', String(await names(p)) === String(v), (await names(p)).join());
  evil.close(); await browser.close(); console.log(bad ? bad + ' FAILED' : 'all ok');
})();
