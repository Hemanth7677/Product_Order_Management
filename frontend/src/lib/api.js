const BASE_URL = '/api/v1';

function readableError(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const path = (item.loc || []).filter((part) => part !== 'body').join(' → ');
      return `${path ? `${path}: ` : ''}${item.msg || 'Invalid value'}`;
    }).join('; ');
  }
  return 'The request could not be completed.';
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers },
    });
  } catch {
    throw new Error('Cannot reach the API. Check that all containers are running.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(readableError(data?.detail) || `HTTP ${response.status}`);
  }
  return data;
}

/** Fetch the backend's offset/limit endpoints across multiple pages. */
async function listAll(path) {
  const result = [];
  for (let offset = 0; offset < 2000; offset += 100) {
    const page = await request(`${path}?offset=${offset}&limit=100`);
    result.push(...page);
    if (page.length < 100) return result;
  }
  return result;
}

export const api = {
  products: () => listAll('/products'),
  orders: () => listAll('/orders'),
  createProduct: (payload) => request('/products', { method: 'POST', body: JSON.stringify(payload) }),
  createOrder: (payload) => request('/orders', { method: 'POST', body: JSON.stringify(payload) }),
  cancelOrder: (id) => request(`/orders/${id}/cancel`, { method: 'POST' }),
  getOrder: (id) => request(`/orders/${id}`),
  ready: async () => {
    const responses = await Promise.all([fetch('/ready'), fetch('/ready/products')]);
    if (responses.some(response => !response.ok)) throw new Error('API unavailable');
    return { status: 'ready' };
  },
};
