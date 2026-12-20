import test from 'node:test';
import assert from 'node:assert/strict';
import { toCents, estimateOrder, formatMoney } from '../src/lib/money.mjs';

test('parses prices without float multiplication errors', () => {
  assert.equal(toCents('0.10'), 10);
  assert.equal(toCents('100'), 10000);
  assert.equal(toCents('12.3'), 1230);
  assert.equal(toCents('0.01'), 1);
});

test('rejects invalid price precision and negative prices', () => {
  assert.throws(() => toCents('1.234'));
  assert.throws(() => toCents('-5'));
  assert.throws(() => toCents('abc'));
});

test('estimates server price and coupons correctly', () => {
  const products = [
    { id: 1, price: '500.00' },
    { id: 2, price: '2000.00' },
  ];
  const cart = [{ product_id: 1, quantity: 2 }, { product_id: 2, quantity: 1 }];
  assert.deepEqual(estimateOrder(cart, products, 'SAVE10'), {
    subtotalCents: 300000,
    discountCents: 30000,
    totalCents: 270000,
  });
  assert.equal(estimateOrder(cart, products, 'SAVE20').totalCents, 240000);
  assert.equal(estimateOrder(cart, products).totalCents, 300000);
});

test('formats INR totals', () => {
  assert.match(formatMoney(270000), /2,700\.00/);
});
