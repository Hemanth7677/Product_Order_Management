/** Parse decimal currency values without floating point multiplication. */
export function toCents(value) {
  const text = String(value ?? '').trim();
  if (!/^\d+(\.\d{1,2})?$/.test(text)) {
    throw new Error('Amount must have no more than two decimal places');
  }
  const [whole, fraction = ''] = text.split('.');
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
  if (!Number.isSafeInteger(cents)) throw new Error('Amount is too large');
  return cents;
}

export function formatMoney(value) {
  const cents = typeof value === 'number' ? value : toCents(value);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

export function couponPercentage(code) {
  if (code === 'SAVE10') return 10;
  if (code === 'SAVE20') return 20;
  return 0;
}

/** For display only; the API remains the authority for all prices and totals. */
export function estimateOrder(cart, products, coupon = '') {
  const byId = new Map(products.map((p) => [p.id, p]));
  const subtotalCents = cart.reduce((acc, item) => {
    const product = byId.get(item.product_id);
    return acc + (product ? toCents(product.price) * item.quantity : 0);
  }, 0);
  const discountCents = Math.round(subtotalCents * couponPercentage(coupon) / 100);
  return { subtotalCents, discountCents, totalCents: subtotalCents - discountCents };
}
