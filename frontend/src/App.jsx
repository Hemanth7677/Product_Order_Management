import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from './lib/api.js';
import { couponPercentage, estimateOrder, formatMoney, toCents } from './lib/money.mjs';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: 'grid' },
  { id: 'products', label: 'Products', icon: 'box' },
  { id: 'orders', label: 'Orders', icon: 'receipt' },
];

function Icon({ name, size = 19, strokeWidth = 1.8, ...props }) {
  const content = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1.4" /><rect x="14" y="3" width="7" height="7" rx="1.4" /><rect x="3" y="14" width="7" height="7" rx="1.4" /><rect x="14" y="14" width="7" height="7" rx="1.4" /></>,
    box: <><path d="m12 3-9 5 9 5 9-5-9-5Z"/><path d="m3 8 0 9 9 5 9-5V8M12 13v9" /></>,
    receipt: <><path d="M5 3h14v18l-3-2-4 2-4-2-3 2V3Z"/><path d="M9 8h6M9 12h6M9 16h3"/></>,
    plus: <path d="M12 5v14M5 12h14"/>,
    arrow: <path d="M5 12h14m-6-6 6 6-6 6"/>,
    trend: <><path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/></>,
    bag: <><path d="M4 8h16l-1.5 13h-13L4 8Z"/><path d="M9 9V6a3 3 0 0 1 6 0v3"/></>,
    warehouse: <><path d="M3 21V8l9-5 9 5v13H3Z"/><path d="M3 11h18M8 15h8v6H8z"/></>,
    search: <><circle cx="10.7" cy="10.7" r="6.7"/><path d="m16 16 5 5"/></>,
    chevron: <path d="m9 18 6-6-6-6"/>,
    down: <path d="m6 9 6 6 6-6"/>,
    close: <path d="M5 5 19 19M19 5 5 19"/>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.8 9A7 7 0 0 1 18 7l2 5M4 12l2 5a7 7 0 0 0 12.2-2"/></>,
    check: <path d="m5 12 4 4L19 6"/>,
    alert: <><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 17h.01"/></>,
    spark: <><path d="m12 2 2.8 7.2L22 12l-7.2 2.8L12 22l-2.8-7.2L2 12l7.2-2.8L12 2Z"/></>,
    clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    filter: <><path d="M4 7h16M7 12h10M10 17h4"/></>,
    menu: <path d="M4 6h16M4 12h16M4 18h16"/>,
    info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/></>,
    trash: <><path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6"/></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18"/></>,
    tag: <><path d="m3 12 9 9 9-9-9-9H3v9Z"/><circle cx="8" cy="8" r="1"/></>,
    loader: <path d="M12 3a9 9 0 1 0 9 9"/>,
    shield: <><path d="M12 2 4 6v6c0 5 3.6 8.2 8 10 4.4-1.8 8-5 8-10V6l-8-4Z"/><path d="m9 12 2 2 4-4"/></>,
    chart: <><path d="M4 20V10M10 20V5M16 20v-9M22 20V3"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>{content[name] || content.box}</svg>;
}

function Button({ children, variant = 'primary', icon, className = '', ...props }) {
  return <button className={`btn btn-${variant} ${className}`} {...props}>{icon && <Icon name={icon} size={17}/>}<span>{children}</span></button>;
}

function StatusBadge({ status }) {
  return <span className={`status status-${status === 'created' ? 'success' : status === 'cancelled' ? 'muted' : 'warning'}`}><span className="status-dot" />{status === 'created' ? 'Created' : status === 'cancelled' ? 'Cancelled' : status}</span>;
}

function Modal({ title, eyebrow, children, onClose, wide = false }) {
  useEffect(() => {
    function onKeyDown(event) { if (event.key === 'Escape') onClose(); }
    document.addEventListener('keydown', onKeyDown);
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => { document.removeEventListener('keydown', onKeyDown); document.body.style.overflow = previous; };
  }, [onClose]);

  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section className={`modal ${wide ? 'modal-wide' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
      <header className="modal-header"><div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2></div><button className="icon-btn" onClick={onClose} aria-label="Close dialog"><Icon name="close"/></button></header>
      {children}
    </section>
  </div>;
}

function EmptyState({ icon = 'bag', title, description, action, label }) {
  return <div className="empty-state"><div className="empty-icon"><Icon name={icon} size={27}/></div><h3>{title}</h3><p>{description}</p>{action && <Button icon="plus" onClick={action}>{label}</Button>}</div>;
}

function ProductAvatar({ product, size = 'medium' }) {
  const code = product?.sku || '';
  const label = (product?.name || '?').trim().slice(0, 1).toUpperCase();
  const palette = ['lilac', 'peach', 'aqua', 'sky', 'butter'];
  const sum = [...code].reduce((total, char) => total + char.charCodeAt(0), 0);
  return <div className={`product-avatar avatar-${palette[sum % palette.length]} avatar-${size}`} aria-hidden="true">{label}</div>;
}

function shortId(id) { return id ? `#${id.slice(0, 8).toUpperCase()}` : '—'; }
function prettyDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(date);
}

function Metric({ label, value, helper, icon, tone }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon tone-${tone}`}><Icon name={icon} size={20}/></span></div><strong>{value}</strong><div className="metric-helper">{helper}</div></div>;
}

function RevenueGraph({ orders }) {
  const days = useMemo(() => {
    return Array.from({ length: 7 }, (_, index) => {
      const d = new Date();
      d.setHours(0, 0, 0, 0);
      d.setDate(d.getDate() - 6 + index);
      const next = new Date(d); next.setDate(next.getDate() + 1);
      const cents = orders.filter(o => o.status === 'created' && new Date(o.created_at) >= d && new Date(o.created_at) < next)
        .reduce((sum, order) => sum + toCents(order.total), 0);
      return { name: new Intl.DateTimeFormat('en-IN', { weekday: 'short' }).format(d), cents };
    });
  }, [orders]);
  const max = Math.max(1, ...days.map(x => x.cents));
  const hasData = days.some(day => day.cents > 0);
  return <div className="panel graph-panel">
    <div className="panel-heading"><div><h3>Revenue activity</h3><p>Successful orders · last 7 days</p></div><span className="graph-legend"><span/> Revenue</span></div>
    <div className="chart-wrap">
      <div className="chart-grid"><span>{formatMoney(max)}</span><span>{formatMoney(Math.round(max / 2))}</span><span>{formatMoney(0)}</span></div>
      <div className="chart-bars">{days.map((day, index) => <div className="chart-column" key={index} title={`${day.name}: ${formatMoney(day.cents)}`}><div className="chart-track"><div className={`chart-bar ${day.cents === 0 ? 'is-empty' : ''}`} style={{ height: `${Math.max(2, day.cents / max * 100)}%` }}/></div><span>{day.name}</span></div>)}</div>
    </div>
    {!hasData && <div className="chart-empty">Revenue will appear here after your first order.</div>}
  </div>;
}

function OrdersTable({ orders, onSelect, compact = false }) {
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>Order ID</th><th>Customer</th><th>Date</th><th>Items</th><th>Total</th><th>Status</th><th></th></tr></thead><tbody>{orders.map(order => <tr key={order.id} onClick={() => onSelect(order)} className="clickable-row" tabIndex={0} onKeyDown={e => { if (e.key === 'Enter') onSelect(order); }}><td><span className="id-text">{shortId(order.id)}</span></td><td><span className="customer-avatar">{order.customer_name.slice(0, 1).toUpperCase()}</span><strong className="cell-title">{order.customer_name}</strong></td><td>{prettyDate(order.created_at)}</td><td>{order.items.reduce((sum, x) => sum + x.quantity, 0)} units</td><td className="money-strong">{formatMoney(order.total)}</td><td><StatusBadge status={order.status}/></td><td className="arrow-cell"><Icon name="chevron" size={16}/></td></tr>)}</tbody></table>{!compact && <div className="table-note">Select an order to view details or cancel it.</div>}</div>;
}

function Overview({ products, orders, onPage, onNewOrder, onNewProduct, onSelectOrder }) {
  const hasStock = products.some(p => p.is_active && p.stock > 0);
  const activeOrders = orders.filter(order => order.status === 'created');
  const revenue = activeOrders.reduce((sum, order) => sum + toCents(order.total), 0);
  const totalStock = products.reduce((sum, p) => sum + p.stock, 0);
  const lowStock = products.filter(p => p.is_active && p.stock <= 5);
  const recentOrders = [...orders].sort((a, b) => new Date(b.created_at) - new Date(a.created_at)).slice(0, 5);
  return <div className="page-content">
    <div className="welcome-banner"><div className="banner-decoration d1"/><div className="banner-decoration d2"/><div className="welcome-text"><span className="banner-kicker"><Icon name="spark" size={15}/> YOUR COMMERCE WORKSPACE</span><h2>Everything your store needs,<br/><em>in one place.</em></h2><p>Manage products, stay on top of orders, and keep inventory in check.</p><div className="banner-actions"><Button icon="plus" onClick={hasStock ? onNewOrder : onNewProduct}>{hasStock ? 'Create an order' : 'Add first product'}</Button><button className="banner-link" onClick={() => onPage('products')}>View products <Icon name="arrow" size={16}/></button></div></div><div className="banner-art" aria-hidden="true"><div className="art-orbit"/><div className="art-back-card"><Icon name="warehouse" size={37}/></div><div className="art-main-card"><Icon name="bag" size={60}/></div><div className="art-small-card"><Icon name="check" size={22}/></div></div></div>
    <div className="metrics-grid">
      <Metric label="Total revenue" value={formatMoney(revenue)} helper="From non-cancelled orders" icon="trend" tone="purple"/>
      <Metric label="Orders placed" value={orders.length.toLocaleString('en-IN')} helper={`${activeOrders.length} active · ${orders.length - activeOrders.length} cancelled`} icon="receipt" tone="blue"/>
      <Metric label="Products" value={products.length.toLocaleString('en-IN')} helper={`${products.filter(p => p.is_active).length} active in your catalog`} icon="box" tone="orange"/>
      <Metric label="Stock on hand" value={totalStock.toLocaleString('en-IN')} helper={`${lowStock.length} products low or out of stock`} icon="warehouse" tone="green"/>
    </div>
    <div className="overview-grid"><RevenueGraph orders={orders}/><div className="panel stock-panel"><div className="panel-heading"><div><h3>Inventory watch</h3><p>Products with 5 units or fewer</p></div><span className="small-pill">{lowStock.length} alerts</span></div>{lowStock.length ? <div className="stock-items">{lowStock.slice(0, 4).map(p => <div className="stock-item" key={p.id}><ProductAvatar product={p} size="small"/><div className="stock-copy"><strong>{p.name}</strong><span>{p.sku}</span></div><span className={`stock-value ${p.stock === 0 ? 'stock-out' : ''}`}>{p.stock} left</span></div>)}</div> : <div className="all-good"><span className="good-icon"><Icon name="check" size={24}/></span><strong>Looking good!</strong><p>No products are running low on stock.</p></div>}<button className="panel-footer" onClick={() => onPage('products')}>Manage inventory <Icon name="arrow" size={16}/></button></div></div>
    <div className="panel recent-panel"><div className="panel-heading"><div><h3>Recent orders</h3><p>A quick look at your latest customer activity</p></div><button className="text-button" onClick={() => onPage('orders')}>View all <Icon name="arrow" size={16}/></button></div>{recentOrders.length ? <OrdersTable orders={recentOrders} onSelect={onSelectOrder} compact/> : <EmptyState icon="receipt" title="Your orders will appear here" description="Once you've added products, create your first order to get started." action={products.some(p => p.stock > 0) ? onNewOrder : onNewProduct} label={products.some(p => p.stock > 0) ? 'Create an order' : 'Add a product'}/>}</div>
  </div>;
}

function Products({ products, onNewProduct }) {
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const filtered = products.filter(product => {
    const q = search.toLowerCase();
    const matches = product.name.toLowerCase().includes(q) || product.sku.toLowerCase().includes(q);
    const matchesFilter = filter === 'all' || (filter === 'in-stock' ? product.stock > 0 : product.stock === 0);
    return matches && matchesFilter;
  });
  return <div className="page-content"><div className="page-intro"><div><div className="eyebrow">CATALOG MANAGEMENT</div><h2>Product catalog</h2><p>Keep track of what you sell, pricing, and available stock.</p></div><Button icon="plus" onClick={onNewProduct}>Add product</Button></div>
    <div className="panel content-panel"><div className="toolbar"><div className="search-field"><Icon name="search" size={19}/><input aria-label="Search products" placeholder="Search products or SKU..." value={search} onChange={e => setSearch(e.target.value)}/></div><div className="filter-wrap"><Icon name="filter" size={17}/><select aria-label="Filter products" value={filter} onChange={e => setFilter(e.target.value)}><option value="all">All products</option><option value="in-stock">In stock</option><option value="out">Out of stock</option></select></div></div>
      {filtered.length ? <div className="table-scroll"><table className="data-table"><thead><tr><th>Product</th><th>SKU</th><th>Price</th><th>Inventory</th><th>Status</th></tr></thead><tbody>{filtered.map(p => <tr key={p.id}><td><div className="product-cell"><ProductAvatar product={p}/><div><strong className="cell-title">{p.name}</strong><span className="cell-sub">Product #{p.id}</span></div></div></td><td><span className="sku-chip">{p.sku}</span></td><td className="money-strong">{formatMoney(p.price)}</td><td><div className="inventory-cell"><strong>{p.stock.toLocaleString('en-IN')}</strong><span className={`inventory-bar ${p.stock <= 5 ? 'low' : ''}`}><i style={{width:`${Math.max(2, Math.min(100, p.stock / 50 * 100))}%`}}/></span></div></td><td><span className={`status ${p.stock ? 'status-success' : 'status-muted'}`}><span className="status-dot"/>{p.stock ? 'In stock' : 'Out of stock'}</span></td></tr>)}</tbody></table></div> : <EmptyState icon="box" title={products.length ? 'No products found' : 'Start your product catalog'} description={products.length ? 'Try changing your search or stock filter.' : 'Add products with a price and stock quantity to begin creating orders.'} action={products.length ? undefined : onNewProduct} label="Add first product"/>}
      <div className="table-note">Showing {filtered.length} of {products.length} products. Prices are maintained on the server.</div>
    </div></div>;
}

function Orders({ orders, onNewOrder, onSelectOrder, hasProducts }) {
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('all');
  const filtered = [...orders].filter(order => {
    const q = search.toLowerCase();
    return (order.customer_name.toLowerCase().includes(q) || order.id.toLowerCase().includes(q)) && (status === 'all' || order.status === status);
  }).sort((a,b) => new Date(b.created_at) - new Date(a.created_at));
  return <div className="page-content"><div className="page-intro"><div><div className="eyebrow">ORDER OPERATIONS</div><h2>Customer orders</h2><p>Monitor purchases, check order details, and handle cancellations.</p></div><Button icon="plus" onClick={onNewOrder} disabled={!hasProducts}>New order</Button></div>
    <div className="panel content-panel"><div className="toolbar"><div className="search-field"><Icon name="search" size={19}/><input aria-label="Search orders" placeholder="Search by customer or order ID..." value={search} onChange={e=>setSearch(e.target.value)}/></div><div className="filter-wrap"><Icon name="filter" size={17}/><select aria-label="Filter orders" value={status} onChange={e=>setStatus(e.target.value)}><option value="all">All statuses</option><option value="created">Created</option><option value="cancelled">Cancelled</option></select></div></div>
      {filtered.length ? <OrdersTable orders={filtered} onSelect={onSelectOrder}/> : <EmptyState icon="receipt" title={orders.length ? 'No matching orders' : 'No orders yet'} description={orders.length ? 'Try another search term or status.' : hasProducts ? 'Create your first order to see it here.' : 'Add a product first, then create an order.'} action={hasProducts && orders.length === 0 ? onNewOrder : undefined} label="Create first order"/>}
      <div className="table-note">Showing {filtered.length} of {orders.length} orders</div>
    </div></div>;
}

function ProductForm({ onSave, onClose, saving }) {
  const [form, setForm] = useState({ sku: '', name: '', price: '', stock: '0' });
  function field(name, value) { setForm(prev => ({...prev, [name]: value})); }
  function submit(event) {
    event.preventDefault();
    onSave({ sku: form.sku.trim().toUpperCase(), name: form.name.trim(), price: form.price, stock: Number(form.stock) });
  }
  return <Modal title="Add a new product" eyebrow="PRODUCT CATALOG" onClose={onClose}><form className="modal-form" onSubmit={submit}><div className="form-intro">Create a catalog item with a server-owned price and an initial inventory quantity.</div><label className="field"><span>Product name <b>*</b></span><input required minLength={2} maxLength={100} autoFocus placeholder="e.g. Wireless Mouse" value={form.name} onChange={e => field('name', e.target.value)}/></label><label className="field"><span>SKU <b>*</b></span><input required minLength={3} maxLength={40} pattern="[A-Za-z0-9_-]+" placeholder="e.g. MOUSE-001" value={form.sku} onChange={e => field('sku', e.target.value)}/><small>Unique product identifier · letters, numbers, - and _</small></label><div className="field-row"><label className="field"><span>Unit price (₹) <b>*</b></span><input required inputMode="decimal" pattern="[0-9]+(\.[0-9]{1,2})?" placeholder="500.00" value={form.price} onChange={e => field('price', e.target.value)}/></label><label className="field"><span>Starting stock <b>*</b></span><input required type="number" min="0" max="1000000" step="1" value={form.stock} onChange={e => field('stock', e.target.value)}/></label></div><div className="modal-actions"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button type="submit" icon="plus" disabled={saving}>{saving ? 'Adding product...' : 'Add product'}</Button></div></form></Modal>;
}

function NewOrderForm({ products, onSave, onClose, saving }) {
  const [customer, setCustomer] = useState('');
  const [cart, setCart] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [coupon, setCoupon] = useState('');
  const available = products.filter(p => p.is_active && p.stock > 0);
  const estimate = estimateOrder(cart, products, coupon);
  const byId = new Map(products.map(p => [p.id, p]));
  const selectable = available.filter(p => !cart.some(c => c.product_id === p.id));
  function addItem() { if (!selectedProduct) return; const id = Number(selectedProduct); if (cart.some(c => c.product_id === id)) return; setCart(prev => [...prev, {product_id:id, quantity:1}]); setSelectedProduct(''); }
  function setQty(id, value) { setCart(prev => prev.map(item => item.product_id === id ? {...item, quantity: value === '' ? '' : Number(value)} : item)); }
  function submit(event) { event.preventDefault(); onSave({ customer_name:customer.trim(), items:cart, coupon_code:coupon || null }); }
  const cartValid = cart.length > 0 && cart.every(item => {const p = byId.get(item.product_id); return p && Number.isInteger(item.quantity) && item.quantity >= 1 && item.quantity <= Math.min(100,p.stock);});
  return <Modal title="Create a new order" eyebrow="NEW CUSTOMER ORDER" onClose={onClose} wide><form className="modal-form" onSubmit={submit}><div className="form-intro">Select products and quantities. The backend verifies stock and calculates the final total.</div><label className="field"><span>Customer name <b>*</b></span><input required autoFocus minLength={2} maxLength={100} placeholder="e.g. Rahul Kumar" value={customer} onChange={e=>setCustomer(e.target.value)}/></label><div className="form-section-title"><span>Order items</span><small>{cart.length} / 50 products</small></div><div className="add-line"><select value={selectedProduct} onChange={e=>setSelectedProduct(e.target.value)} aria-label="Select a product to add"><option value="">Select a product...</option>{selectable.map(p=><option key={p.id} value={p.id}>{p.name} — {formatMoney(p.price)} ({p.stock} in stock)</option>)}</select><Button variant="secondary" type="button" icon="plus" disabled={!selectedProduct || cart.length>=50} onClick={addItem}>Add</Button></div>{cart.length ? <div className="cart-items">{cart.map(item => {const p=byId.get(item.product_id);if(!p)return null; return <div className="cart-item" key={p.id}><ProductAvatar product={p} size="small"/><div className="cart-item-title"><strong>{p.name}</strong><span>{formatMoney(p.price)} each · {p.stock} available</span></div><label className="quantity-field"><span className="sr-only">Quantity for {p.name}</span><input type="number" min="1" max={Math.min(100,p.stock)} step="1" value={item.quantity} onChange={e=>setQty(p.id,e.target.value)} required/></label><strong className="cart-line-total">{Number.isInteger(item.quantity) && item.quantity>0 ? formatMoney(toCents(p.price)*item.quantity) : '—'}</strong><button type="button" className="icon-btn remove" aria-label={`Remove ${p.name}`} onClick={()=>setCart(c=>c.filter(i=>i.product_id!==p.id))}><Icon name="trash" size={17}/></button></div>})}</div> : <div className="cart-empty"><Icon name="bag" size={24}/><span>Your order is empty. Add a product to begin.</span></div>}<label className="field"><span>Coupon code <span className="optional">(optional)</span></span><select value={coupon} onChange={e=>setCoupon(e.target.value)}><option value="">No discount</option><option value="SAVE10">SAVE10 — 10% off</option><option value="SAVE20">SAVE20 — 20% off</option></select></label><div className="order-summary"><div className="summary-title"><Icon name="receipt" size={18}/> Order summary <span>Estimate</span></div><div><span>Subtotal</span><strong>{formatMoney(estimate.subtotalCents)}</strong></div><div><span>Discount ({couponPercentage(coupon)}%)</span><strong className="discount-text">−{formatMoney(estimate.discountCents)}</strong></div><div className="summary-total"><strong>Total</strong><strong>{formatMoney(estimate.totalCents)}</strong></div><p>Final prices and availability are confirmed by the API when you submit.</p></div><div className="modal-actions"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button type="submit" icon="check" disabled={saving || !cartValid}>{saving ? 'Creating order...' : 'Place order'}</Button></div></form></Modal>;
}

function OrderDetail({ order, onClose, onCancel, saving }) {
  const [confirming, setConfirming] = useState(false);
  const cancellable = order.status === 'created';
  return <Modal title={`Order ${shortId(order.id)}`} eyebrow="ORDER DETAILS" onClose={onClose} wide><div className="detail-body"><div className="detail-meta"><StatusBadge status={order.status}/><span><Icon name="calendar" size={16}/>{prettyDate(order.created_at)}</span></div><div className="detail-customer"><div className="customer-avatar large">{order.customer_name.slice(0,1).toUpperCase()}</div><div><span>Customer</span><strong>{order.customer_name}</strong></div></div><h3 className="detail-title">Items in this order</h3><div className="detail-items">{order.items.map(item => <div className="detail-item" key={item.product_id}><ProductAvatar product={{sku:String(item.product_id),name:item.product_name}} size="small"/><div><strong>{item.product_name}</strong><span>{item.quantity} × {formatMoney(item.unit_price)}</span></div><strong>{formatMoney(item.line_total)}</strong></div>)}</div><div className="detail-totals"><div><span>Subtotal</span><strong>{formatMoney(order.subtotal)}</strong></div><div><span>Discount {order.coupon_code ? `(${order.coupon_code})` : ''}</span><strong className="discount-text">−{formatMoney(order.discount_amount)}</strong></div><div className="summary-total"><strong>Total</strong><strong>{formatMoney(order.total)}</strong></div></div><div className="order-id-note">Full order ID: <code>{order.id}</code></div>{confirming && <div className="warning-box"><Icon name="alert" size={20}/><div><strong>Cancel this order?</strong><p>Inventory will be restored. You cannot cancel the same order twice.</p></div></div>}<div className="modal-actions"><Button type="button" variant="secondary" onClick={onClose}>Close</Button>{cancellable && (confirming ? <><Button variant="secondary" type="button" onClick={()=>setConfirming(false)}>Keep order</Button><Button type="button" variant="danger" disabled={saving} onClick={()=>onCancel(order.id)}>{saving ? 'Cancelling...' : 'Confirm cancellation'}</Button></> : <Button type="button" variant="danger-outline" onClick={()=>setConfirming(true)}>Cancel order</Button>)}</div></div></Modal>;
}

export default function App() {
  const [page, setPage] = useState('overview');
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);
  const [modal, setModal] = useState(null);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [menuOpen, setMenuOpen] = useState(false);

  const load = useCallback(async (showLoading = true) => {
    if (showLoading) setBusy(true);
    try {
      const [nextProducts, nextOrders] = await Promise.all([api.products(), api.orders()]);
      setProducts(nextProducts); setOrders(nextOrders); setError('');
    } catch (err) { setError(err.message); }
    finally { if (showLoading) setBusy(false); }
  }, []);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(timer);
  }, [toast]);

  function navigate(next) { setPage(next); setMenuOpen(false); }
  async function withSave(operation, message, onSuccess) {
    setSaving(true);
    try {
      const result = await operation();
      onSuccess?.(result);
      setToast({message, type:'success'});
      await load(false);
    } catch (err) { setToast({message:err.message, type:'error'}); }
    finally { setSaving(false); }
  }
  async function createProduct(payload) {
    await withSave(() => api.createProduct(payload), 'Product added to your catalog.', () => setModal(null));
  }
  async function createOrder(payload) {
    await withSave(() => api.createOrder(payload), 'Order created successfully.', (result) => {setModal(null);setSelectedOrder(result);});
  }
  async function cancelOrder(id) {
    await withSave(() => api.cancelOrder(id), 'Order cancelled. Inventory was restored.', setSelectedOrder);
  }
  const canOrder = products.some(p => p.is_active && p.stock > 0);
  const title = {overview:'Overview',products:'Products',orders:'Orders'}[page];
  return <div className="app-shell">
    {menuOpen && <div className="sidebar-overlay" onClick={()=>setMenuOpen(false)}/>}
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Icon name="box" size={25} strokeWidth={2.2}/></div><div><strong>orderflow<span>.</span></strong><small>COMMERCE STUDIO</small></div><button className="mobile-close icon-btn" onClick={()=>setMenuOpen(false)} aria-label="Close menu"><Icon name="close"/></button></div>
      <div className="sidebar-label">WORKSPACE</div>
      <nav className="side-nav" aria-label="Main navigation">{NAV_ITEMS.map(item => <button key={item.id} className={`nav-link ${page === item.id ? 'active' : ''}`} onClick={()=>navigate(item.id)}><Icon name={item.icon} size={19}/><span>{item.label}</span>{page === item.id && <span className="nav-active-indicator"/>}</button>)}</nav>
      <div className="sidebar-divider"/><div className="sidebar-label">QUICK ACTIONS</div><button className="side-action" onClick={()=>{setModal('product');setMenuOpen(false)}}><Icon name="plus" size={18}/> Add product</button><button className="side-action" disabled={!canOrder} onClick={()=>{setModal('order');setMenuOpen(false)}}><Icon name="bag" size={18}/> New order</button>
      <div className="sidebar-bottom"><div className="sidebar-tip"><span><Icon name="spark" size={17}/></span><strong>Built for learning</strong><p>A real React + FastAPI + PostgreSQL application, running together.</p></div><div className="sidebar-foot"><span className="foot-avatar">OF</span><div><strong>Local workspace</strong><span>Developer environment</span></div><Icon name="shield" size={17}/></div></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="topbar-left"><button className="mobile-menu icon-btn" aria-label="Open navigation" onClick={()=>setMenuOpen(true)}><Icon name="menu"/></button><div className="breadcrumb">Workspace <Icon name="chevron" size={14}/> <strong>{title}</strong></div></div><div className="topbar-right"><div className={`connection-status ${error ? 'connection-offline' : ''}`}><span/>{error ? 'API offline' : 'API connected'}</div><button className="header-refresh" onClick={()=>load()} disabled={busy} title="Refresh data" aria-label="Refresh data"><Icon name="refresh" size={18}/></button><div className="header-avatar">OF</div></div></header>
      <main className="main-content"><div className="page-heading"><div><span className="section-overline">ORDERFLOW / {title.toUpperCase()}</span><h1>{title}</h1><p>{page==='overview'?'Welcome back. Here’s what’s happening in your store.':page==='products'?'Organize your catalog and keep inventory in sync.':'Your order activity, all in one place.'}</p></div><span className="today-tag"><Icon name="calendar" size={16}/>{new Intl.DateTimeFormat('en-IN',{dateStyle:'medium'}).format(new Date())}</span></div>
        {error && <div className="error-banner"><Icon name="alert" size={21}/><div><strong>Could not reach the backend</strong><p>{error}</p></div><Button variant="secondary" onClick={()=>load()}>Retry</Button></div>}
        {busy ? <div className="loading-area"><Icon name="loader" size={32} className="spin"/><h3>Loading your workspace</h3><p>Fetching products and orders from FastAPI...</p></div> : <>{page==='overview' && <Overview products={products} orders={orders} onPage={navigate} onNewOrder={()=>setModal('order')} onNewProduct={()=>setModal('product')} onSelectOrder={setSelectedOrder}/>} {page==='products' && <Products products={products} onNewProduct={()=>setModal('product')}/>} {page==='orders' && <Orders orders={orders} onNewOrder={()=>setModal('order')} hasProducts={canOrder} onSelectOrder={setSelectedOrder}/>}</>}
      </main><footer className="app-footer"><span>© 2026 OrderFlow · Developer demo</span><span>React <span className="footer-dot">·</span> FastAPI <span className="footer-dot">·</span> PostgreSQL</span></footer>
    </div>
    {modal==='product' && <ProductForm onSave={createProduct} saving={saving} onClose={()=>{if(!saving)setModal(null);}}/>}
    {modal==='order' && <NewOrderForm products={products} onSave={createOrder} saving={saving} onClose={()=>{if(!saving)setModal(null);}}/>}
    {selectedOrder && <OrderDetail order={selectedOrder} onCancel={cancelOrder} saving={saving} onClose={()=>{if(!saving)setSelectedOrder(null);}}/>}
    {toast && <div className={`toast toast-${toast.type}`} role="status"><Icon name={toast.type === 'success' ? 'check' : 'alert'} size={21}/><span>{toast.message}</span><button className="icon-btn" aria-label="Dismiss notification" onClick={()=>setToast(null)}><Icon name="close" size={17}/></button></div>}
  </div>;
}
