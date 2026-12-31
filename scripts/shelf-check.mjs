// Holds what deploy/recserve-shelf.liquid does in a page to what docs/SHELF-SHOPIFY.md says of it. Shopify's own parser renders the file
// (shelf-check.rb), and its script runs here, on stand-ins for the browser, the shop and the gateway. So this shows what a change of the
// file does, and nothing of Shopify (docs/DECISIONS.md, D409).
// usage: node scripts/shelf-check.mjs    needs ruby with the gem liquid
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHmac} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {runInNewContext} from 'node:vm';

const KEY = 'f00dfacade';
const file = readFileSync(new URL('../deploy/recserve-shelf.liquid', import.meta.url), 'utf8').replace("assign key = ''", `assign key = '${KEY}'`);
assert(file.includes(KEY));
const ruby = spawn('ruby', [new URL('shelf-check.rb', import.meta.url).pathname], {stdio: ['pipe', 'pipe', 'inherit']});
ruby.on('exit', code => { if (code) process.exit(1); });
const lines = createInterface({input: ruby.stdout})[Symbol.asyncIterator]();
let turn = Promise.resolve();
const render = given => turn = turn.then(async () => { ruby.stdin.write(JSON.stringify(given) + '\n'); return JSON.parse((await lines.next()).value); });

const DAY = 86400, NOW = 1798700000;
const thing = n => 'thing-' + n;
const products = Object.fromEntries([...Array(30).keys()].map(n => [thing(n), {id: 7000 + n, handle: thing(n), available: true}]));
// An order as Shopify gives it, some days old, its status that of the export's Financial Status.
const order = (days, items, more) => ({created_at: new Date((NOW - days * DAY) * 1000).toISOString(), financial_status: 'paid', cancelled: false,
  line_items: items.map(n => ({product: n === null ? null : products[thing(n)]})), ...more});

// Opens a page as somebody and returns what they see and what the gateway got, the purchases as a list if their signature is right. `now` can change while the page is open.
async function open(now) {
  now = {source: file, products, answer: [...Array(20).keys()].map(thing), ...now};
  const shopify = (id, vars) => render({source: now.source, products: now.products, id, vars: {customer: now.customer, routes: {search_url: '/de/search'}, ...vars}});
  const sent = [], asked = [], answers = [], listeners = {}, waiting = [];
  const row = {shown: '', replaceChildren(shelf) { row.shown = shelf; }};
  const place = {hidden: true, querySelector: () => row};
  const fetch = async (url, options = {}) => {
    if (now.held) await new Promise(go => waiting.push(go));
    if (url === 'https://shelf.example.com/v1/shelf') {
      const {bought, signature, ...rest} = JSON.parse(options.body);
      const right = signature === createHmac('sha256', KEY).update(bought ?? '').digest('hex');
      sent.push(signature === undefined && bought === undefined ? rest : {bought: right ? bought.split(' ').filter(Boolean) : 'a wrong signature', ...rest});
      return {ok: true, status: 200, json: async () => ({items: now.answer})};
    }
    const {pathname, searchParams} = new URL(url, 'https://shop.example.com');
    asked.push(pathname + ' ' + searchParams.get('q'));
    const html = now.cache?.[url] ?? await shopify(searchParams.get('section_id'), {search: {terms: searchParams.get('q')}, request: {page_type: 'search'}});
    answers.push(html);
    if (now.cache) now.cache[url] = html;
    return {ok: true, status: 200, text: async () => html};
  };
  class DOMParser { // enough of one for what the file prints
    parseFromString(html) {
      const cards = [...html.matchAll(/<b>(.*?)<\/b>/g)].map(card => card[1]);
      const dataset = Object.fromEntries([...html.matchAll(/ data-(\w+)="(.*?)"/g)].map(([, name, value]) => [name, value]));
      const found = {'.recserve-row': html.includes('class="recserve-row"') ? cards : null, '[data-bought]': 'bought' in dataset ? {dataset} : null};
      return {body: {textContent: html.replace(/<[^>]*>/g, ' '), querySelector: name => found[name]}};
    }
  }
  const page = await shopify('template--1__recserve', now.page ?? {request: {page_type: 'index'}});
  runInNewContext(page.match(/<script>(.*)<\/script>/s)[1], {
    document: {getElementById: id => { assert(page.includes(`id="${id}"`)); return place; }}, window: {Shopify: {designMode: now.editor}},
    addEventListener: (name, listener) => { listeners[name] = listener; }, fetch, DOMParser, AbortSignal,
  });
  const settle = async () => { for (let calm = 0; calm < 3; calm++) { const before = turn; await new Promise(go => setTimeout(go, 5)); await turn; if (before !== turn) calm = 0; } };
  await settle();
  return {now, page, sent, asked, answers, settle, listeners, go: () => waiting.splice(0).forEach(go => go()), see: () => place.hidden ? null : row.shown instanceof Array ? [...row.shown] : row.shown};
}

const checks = {
  async 'a visitor gets the first four, and the shop is not asked what they bought'() {
    const p = await open();
    assert.deepEqual(p.see(), [0, 1, 2, 3].map(thing));
    assert.deepEqual([p.sent, p.asked.length], [[{}], 1]);
  },
  async 'a customer\'s purchases go to the gateway, signed and with no word of who they are, and the page holds neither them nor the key'() {
    const lamp = {id: 1, handle: 'lampe-à-huile-羊毛', available: true};
    const p = await open({customer: {email: 'jane@example.com', orders: [order(2, [22, null, 23]), {...order(9, []), line_items: [{product: lamp}]}]}});
    assert.deepEqual(p.sent, [{bought: [`thing-22:${NOW - 2 * DAY}`, `thing-23:${NOW - 2 * DAY}`, `lampe-à-huile-羊毛:${NOW - 9 * DAY}`]}]);
    assert.match(p.asked[0], /^\/search recserve:bought:/); // where handles are not translated
    assert(p.asked[1].startsWith('/de/search recserve:') && !/jane|thing-2\d/.test(p.page) && !(p.page + p.answers).includes(KEY));
  },
  async 'an order counts once it is paid, and before that its products are only left out of the row'() {
    const other = ['authorized', 'pending', 'refunded', 'voided', 'expired', 'unpaid'].map((financial_status, n) => order(n, [n], {financial_status}));
    const paid = ['paid', 'partially_paid', 'partially_refunded'].map((financial_status, n) => order(9, [25 + n], {financial_status}));
    const p = await open({customer: {orders: [...other, order(1, [2], {cancelled: true}), ...paid]}});
    assert.deepEqual(p.sent[0].bought, [25, 26, 27].map(n => `thing-${n}:${NOW - 9 * DAY}`));
    assert.deepEqual(p.see(), [2, 3, 4, 5].map(thing));
  },
  async 'a cache that keeps every answer by its address gives nobody the purchases of another'() {
    const cache = {}, buyer = n => ({customer: {orders: [order(1, [n])]}, cache});
    const [first, second, again] = [await open(buyer(21)), await open(buyer(22)), await open(buyer(21))];
    assert.deepEqual([first, second, again].map(p => p.sent[0].bought[0].split(':')[0]), [21, 22, 21].map(thing));
    assert.equal(new Set([first, second, again].map(p => p.asked[0])).size, 3);
    const answer = terms => render({source: file, products, id: 'recserve-shelf', vars: {...buyer(21), search: {terms}}});
    assert.equal(await answer('recserve:bought'), await answer('recserve:bought:0.5'));
  },
  async 'sold out and hidden products are left out, and a row that is not full is not shown'() {
    const {[thing(1)]: hidden, ...rest} = products;
    const some = {...rest, [thing(0)]: {...products[thing(0)], available: false}};
    assert.deepEqual((await open({products: some})).see(), [2, 3, 4, 5].map(thing));
    const few = {products: some, answer: [0, 1, 2, 3, 4].map(thing)};
    assert.equal((await open(few)).see(), null);
    assert.match((await open({...few, editor: true})).see(), /Only the theme editor.* 3 products to show, and a row has 4/);
  },
  async 'the page of a product names it and leaves it out, and that of a collection asks for it alone'() {
    const beside = await open({page: {request: {page_type: 'product'}, product: products[thing(1)]}});
    assert.deepEqual(beside.see(), [0, 2, 3, 4].map(thing));
    assert.deepEqual(beside.sent, [{item: thing(1)}]);
    const collection = handle => open({page: {request: {page_type: 'collection'}, collection: {handle}}});
    assert.deepEqual((await collection('hoodies')).sent, [{category: 'hoodies'}]);
    assert.deepEqual((await collection('all')).sent, [{}]);
  },
  async 'the shelf goes when the page does, and Back after a logout asks as a visitor'() {
    const p = await open({customer: {orders: [order(1, [26])]}});
    assert.equal(p.see().length, 4);
    p.now.customer = undefined;
    p.listeners.pagehide();
    assert.equal(p.see(), null);
    p.listeners.pageshow({persisted: true});
    await p.settle();
    assert.deepEqual([p.see().length, p.sent.at(-1)], [4, {bought: []}]);
    const late = await open({held: true}); // on its way when the page goes
    late.listeners.pagehide();
    for (let n = 0; n < 3; n++) { late.go(); await late.settle(); }
    assert.deepEqual([late.sent.length, late.see()], [1, null]);
  },
  async 'a theme without that card shows nothing to a visitor, and why in the editor'() {
    const source = file.replace('render \'card-product\'', 'render \'another-card\'');
    assert.equal((await open({source})).see(), null);
    assert.match((await open({source, editor: true})).see(), /Could not find asset snippets\/another-card.liquid/);
  },
  async 'without the lines that docs/SHELF-SHOPIFY.md names nothing of a purchase leaves the shop'() {
    const source = file.replace(/^.*For best sellers alone, delete from here[^]*?to here.*\n/m, '');
    assert(source.length < file.length - 300);
    const p = await open({source, customer: {orders: [order(1, [27])]}});
    assert.deepEqual([p.sent, p.see().length], [[{bought: []}], 4]);
  },
};
let failed = 0;
for (const [what, check] of Object.entries(checks)) {
  try { await check(); console.log('ok     ' + what); } catch (why) { failed++; console.log('FAILED ' + what + '\n' + why.message); }
}
ruby.stdin.end();
process.exitCode = failed ? 1 : 0;
