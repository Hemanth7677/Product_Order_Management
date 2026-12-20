import test from 'node:test';
import assert from 'node:assert/strict';
import { api } from '../src/lib/api.js';

test('products fetch uses backend pagination', async () => {
  const originalFetch = globalThis.fetch;
  const seen = [];
  globalThis.fetch = async (url) => {
    seen.push(url);
    const offset = Number(new URL(url, 'http://test.local').searchParams.get('offset'));
    return { ok: true, json: async () => offset === 0 ? Array.from({length: 100}, (_, i) => ({id:i+1})) : [{id:101}] };
  };
  try {
    const products = await api.products();
    assert.equal(products.length,101);
    assert.deepEqual(seen, ['/api/v1/products?offset=0&limit=100','/api/v1/products?offset=100&limit=100']);
  } finally { globalThis.fetch = originalFetch; }
});

test('create order preserves server route and request JSON', async () => {
  const originalFetch = globalThis.fetch;
  let called;
  globalThis.fetch = async (url, options) => {
    called = {url, options};
    return {ok:true,json:async () => ({id:'abc'})};
  };
  try {
    const payload = {customer_name:'Rahul', items:[{product_id:1, quantity:2}], coupon_code:'SAVE10'};
    const result = await api.createOrder(payload);
    assert.deepEqual(result,{id:'abc'});
    assert.equal(called.url,'/api/v1/orders');
    assert.equal(called.options.method,'POST');
    assert.deepEqual(JSON.parse(called.options.body),payload);
  } finally { globalThis.fetch = originalFetch; }
});

test('API propagates useful FastAPI validation errors', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => ({ok:false,status:422,json:async () => ({detail:[{loc:['body','items',0,'quantity'],msg:'Input should be greater than 0'}]})});
  try {
    await assert.rejects(api.createOrder({}), /items → 0 → quantity: Input should be greater than 0/);
  } finally { globalThis.fetch = originalFetch; }
});

test('readiness requires both services', async () => {
  const originalFetch = globalThis.fetch;
  const seen = [];
  globalThis.fetch = async (url) => { seen.push(url); return {ok: url !== '/ready/products'}; };
  try {
    await assert.rejects(api.ready(), /API unavailable/);
    assert.deepEqual(seen, ['/ready', '/ready/products']);
  } finally { globalThis.fetch = originalFetch; }
});
