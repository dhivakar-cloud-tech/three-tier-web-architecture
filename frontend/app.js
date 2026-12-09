let allProducts = [];
let currentOrderFilter = "All";

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 3000);
}

function formatINR(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN");
}

function showView(view) {
  document.getElementById("viewStore").classList.toggle("hidden", view !== "store");
  document.getElementById("viewDetail").classList.toggle("hidden", view !== "detail");
  document.getElementById("viewOrders").classList.toggle("hidden", view !== "orders");
  document.getElementById("navStore").classList.toggle("active", view === "store" || view === "detail");
  document.getElementById("navOrders").classList.toggle("active", view === "orders");
  if (view === "orders") loadOrders(currentOrderFilter);
  if (view === "store") loadProducts(document.getElementById("searchInput").value);
}

async function loadRuntimeInfo() {
  try {
    const res = await fetch("/api/info");
    const data = await res.json();
    const dbEl = document.getElementById("pillDb");
    dbEl.textContent = `RDS PostgreSQL: ${data.database_status}`;
    dbEl.className = "pill pill-db " + (data.database_status === "Connected" ? "ok" : "err");
    document.getElementById("pillVer").textContent = `App: ${data.app_version}`;
    document.getElementById("pillAz").textContent = `AZ: ${data.availability_zone}`;
    document.getElementById("pillTask").textContent = `ECS: ${data.ecs_task}`;
    document.getElementById("pillImg").textContent = `Images: ${data.image_delivery}`;
  } catch {
    const dbEl = document.getElementById("pillDb");
    dbEl.textContent = "Backend Unreachable";
    dbEl.className = "pill pill-db err";
  }
}

async function loadProducts(query = "") {
  const url = query.trim() ? `/api/products?q=${encodeURIComponent(query.trim())}` : "/api/products";
  const res = await fetch(url);
  allProducts = await res.json();
  const grid = document.getElementById("productGrid");
  if (!allProducts.length) {
    grid.innerHTML = "<p>No products matched your search.</p>";
    return;
  }
  grid.innerHTML = allProducts.map(p => `
    <article class="product-card">
      <div class="product-img-wrap" onclick="openDetail(${p.id})">
        <img src="${p.image_url}" alt="${p.name}" loading="lazy" />
      </div>
      <div class="product-cat">${p.category}</div>
      <div class="product-title" onclick="openDetail(${p.id})">${p.name}</div>
      <div class="product-meta">
        <span class="rating">&#9733; ${p.rating}</span>
        <span class="stock ${p.stock_qty < 5 ? 'low' : ''}">In Stock: ${p.stock_qty}</span>
      </div>
      <div class="price">${formatINR(p.price)}</div>
      <div class="card-actions">
        <button class="btn btn-yellow" onclick="openDetail(${p.id})">View Details</button>
        <button class="btn btn-orange" onclick="placeOrder(${p.id}, 1)">Buy Now</button>
      </div>
    </article>
  `).join("");
}

async function openDetail(productId) {
  const res = await fetch(`/api/products/${productId}`);
  const p = await res.json();
  document.getElementById("productDetailCard").innerHTML = `
    <div class="detail-img-box">
      <img src="${p.image_url}" alt="${p.name}" />
      <div class="presigned-note">${p.image_source}</div>
    </div>
    <div>
      <div class="product-cat">${p.category}</div>
      <h2 style="margin:6px 0 8px;">${p.name}</h2>
      <div class="rating" style="margin-bottom:12px;">&#9733; ${p.rating} / 5.0</div>
      <div class="price" style="font-size:26px;">${formatINR(p.price)}</div>
      <div class="stock" style="margin-bottom:14px;">In Stock (${p.stock_qty} left) — Live from RDS</div>
      <p style="line-height:1.6;color:#334155;">${p.description}</p>
    </div>
    <div class="buy-box">
      <div class="price" style="margin-bottom:0;">${formatINR(p.price)}</div>
      <label for="detailQty" style="font-size:13px;font-weight:600;">Quantity</label>
      <select id="detailQty">
        ${[1,2,3,4,5].map(n => `<option value="${n}">Qty: ${n}</option>`).join("")}
      </select>
      <button class="btn btn-orange" onclick="placeOrder(${p.id}, Number(document.getElementById('detailQty').value))">Buy Now</button>
      <p style="font-size:12px;color:#64748b;">Orders are saved immediately in Amazon RDS PostgreSQL.</p>
    </div>
  `;
  showView("detail");
}

async function placeOrder(productId, quantity) {
  const res = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId, quantity })
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.detail || "Could not place order");
    return;
  }
  showToast(`Order ${data.order_code} placed for ${data.product_name}!`);
  await loadProducts(document.getElementById("searchInput").value);
  await updateOrderCount();
}

async function updateOrderCount() {
  const res = await fetch("/api/orders");
  const orders = await res.json();
  document.getElementById("orderBadge").textContent = orders.length;
}

function filterOrders(status, btn) {
  currentOrderFilter = status;
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  btn.classList.add("active");
  loadOrders(status);
}

async function loadOrders(status = "All") {
  const url = status === "All" ? "/api/orders" : `/api/orders?status=${encodeURIComponent(status)}`;
  const res = await fetch(url);
  const orders = await res.json();
  document.getElementById("orderBadge").textContent = orders.length;
  const list = document.getElementById("ordersList");
  if (!orders.length) {
    list.innerHTML = `<div class="order-card" style="padding:24px;text-align:center;color:#64748b;">No orders yet. Click <strong>Buy Now</strong> on any product to create one in RDS!</div>`;
    return;
  }
  list.innerHTML = orders.map(o => `
    <div class="order-card">
      <div class="order-top">
        <div><strong>ORDER PLACED:</strong> ${new Date(o.created_at).toLocaleString()}</div>
        <div><strong>TOTAL:</strong> ${formatINR(o.total_price)}</div>
        <div><span class="status-badge status-${o.status}">${o.status}</span></div>
        <div><strong>ORDER # ${o.order_code}</strong></div>
      </div>
      <div class="order-body">
        <img src="${o.image_url}" alt="${o.product_name}" />
        <div class="order-info">
          <div style="font-weight:700;font-size:15px;margin-bottom:4px;">${o.product_name}</div>
          <div style="font-size:13px;color:#475569;">Quantity: ${o.quantity}</div>
        </div>
        <div class="order-actions">
          <button class="btn btn-yellow" onclick="placeOrder(${o.product_id}, 1)">Buy again</button>
          ${o.status !== "Cancelled" ? `<button class="btn btn-outline" onclick="cancelOrder(${o.id})">Cancel Order</button>` : ""}
        </div>
      </div>
    </div>
  `).join("");
}

async function cancelOrder(orderId) {
  const res = await fetch(`/api/orders/${orderId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: "Cancelled" })
  });
  if (res.ok) {
    showToast("Order cancelled and stock restored in RDS.");
    loadOrders(currentOrderFilter);
  }
}

document.getElementById("searchBtn").addEventListener("click", () => {
  showView("store");
  loadProducts(document.getElementById("searchInput").value);
});
document.getElementById("searchInput").addEventListener("keydown", e => {
  if (e.key === "Enter") {
    showView("store");
    loadProducts(e.target.value);
  }
});

loadRuntimeInfo();
loadProducts();
updateOrderCount();
