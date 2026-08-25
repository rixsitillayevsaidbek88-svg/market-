/**
 * AccessoryShop - Main JavaScript
 * Cart, Favorites, Search, Toast, UI interactions
 */

'use strict';

// =============================================
// CSRF TOKEN
// =============================================
function getCsrfToken() {
  const el = document.querySelector('[name=csrfmiddlewaretoken]');
  if (el) return el.value;
  const cookie = document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='));
  return cookie ? cookie.split('=')[1] : '';
}

async function fetchPost(url, data = {}) {
  const formData = new FormData();
  for (const [k, v] of Object.entries(data)) formData.append(k, v);
  formData.append('csrfmiddlewaretoken', getCsrfToken());
  const resp = await fetch(url, { method: 'POST', body: formData });
  return resp.json();
}

// =============================================
// TOAST NOTIFICATIONS
// =============================================
const ToastManager = {
  container: null,

  init() {
    this.container = document.getElementById('toast-container');
    if (!this.container) {
      this.container = document.createElement('div');
      this.container.id = 'toast-container';
      this.container.className = 'toast-container-custom';
      document.body.appendChild(this.container);
    }
    // Show Django messages as toasts
    document.querySelectorAll('.django-message').forEach(el => {
      this.show(el.dataset.message, el.dataset.type || 'info');
      el.remove();
    });
  },

  show(message, type = 'info', duration = 4000) {
    const icons = { success: 'fa-check-circle', error: 'fa-times-circle', warning: 'fa-exclamation-triangle', info: 'fa-info-circle' };
    const icon = icons[type] || icons.info;
    const toast = document.createElement('div');
    toast.className = `toast-custom toast-${type}`;
    toast.innerHTML = `
      <i class="fas ${icon} toast-icon"></i>
      <span class="toast-message">${message}</span>
      <button class="toast-close" onclick="this.parentElement.remove()"><i class="fas fa-times"></i></button>
    `;
    this.container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(60px)'; toast.style.transition = '0.3s'; setTimeout(() => toast.remove(), 300); }, duration);
  }
};

// =============================================
// CART
// =============================================
const Cart = {
  updateBadge(count) {
    document.querySelectorAll('.cart-badge').forEach(el => {
      el.textContent = count;
      el.style.display = count > 0 ? 'flex' : 'none';
    });
  },

  async add(productId, quantity = 1, btn = null) {
    if (btn) { btn.disabled = true; btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>'; }
    try {
      const data = await fetchPost(`/products/cart/add/${productId}/`, { quantity });
      if (data.status === 'ok') {
        this.updateBadge(data.cart_count);
        ToastManager.show(data.message, 'success');
        if (btn) btn.innerHTML = '<i class="fas fa-check"></i> Qo\'shildi';
        setTimeout(() => { if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-shopping-cart"></i> Savatchaga'; } }, 2000);
      } else {
        ToastManager.show(data.message || 'Xato yuz berdi', 'error');
        if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-shopping-cart"></i> Savatchaga'; }
      }
    } catch (e) {
      ToastManager.show('Xato yuz berdi', 'error');
      if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-shopping-cart"></i> Savatchaga'; }
    }
  },

  async update(itemId, quantity) {
    const data = await fetchPost(`/products/cart/update/${itemId}/`, { quantity });
    if (data.status === 'ok') {
      this.updateBadge(data.cart_count);
      const totalEl = document.getElementById('cart-total');
      if (totalEl) totalEl.textContent = formatMoney(data.cart_total);
      const subtotalEl = document.getElementById(`subtotal-${itemId}`);
      if (subtotalEl) subtotalEl.textContent = formatMoney(data.subtotal);
    } else if (data.status === 'removed') {
      location.reload();
    }
  },

  async remove(itemId) {
    const data = await fetchPost(`/products/cart/remove/${itemId}/`);
    if (data.status === 'ok') {
      const row = document.getElementById(`cart-item-${itemId}`);
      if (row) { row.style.opacity = '0'; row.style.transform = 'translateX(20px)'; row.style.transition = '0.3s'; setTimeout(() => { row.remove(); this.updateBadge(data.cart_count); const totalEl = document.getElementById('cart-total'); if (totalEl) totalEl.textContent = formatMoney(data.cart_total); }, 300); }
    }
  }
};

// =============================================
// FAVORITES
// =============================================
const Favorites = {
  updateBadge(count) {
    document.querySelectorAll('.fav-badge').forEach(el => {
      el.textContent = count;
      el.style.display = count > 0 ? 'flex' : 'none';
    });
  },

  async toggle(productId, btn) {
    try {
      const data = await fetchPost(`/products/${productId}/favorite/`);
      if (data.status === 'added') {
        btn.classList.add('active');
        btn.title = 'Sevimlilardan olib tashlash';
        ToastManager.show('Sevimlilarga qo\'shildi', 'success');
      } else if (data.status === 'removed') {
        btn.classList.remove('active');
        btn.title = 'Sevimlilarga qo\'shish';
        ToastManager.show('Sevimlilardan olib tashlandi', 'info');
      } else if (data.status === 'login_required') {
        ToastManager.show('Sevimlilar uchun tizimga kiring', 'warning');
        setTimeout(() => window.location.href = '/users/login/', 1500);
      }
      if (data.count !== undefined) this.updateBadge(data.count);
    } catch (e) {
      ToastManager.show('Xato yuz berdi', 'error');
    }
  }
};

// =============================================
// SEARCH AUTOCOMPLETE
// =============================================
const Search = {
  timeout: null,
  suggestionsEl: null,

  init() {
    const input = document.getElementById('search-input');
    this.suggestionsEl = document.getElementById('search-suggestions');
    if (!input || !this.suggestionsEl) return;

    input.addEventListener('input', () => {
      clearTimeout(this.timeout);
      const q = input.value.trim();
      if (q.length < 2) { this.suggestionsEl.classList.remove('show'); return; }
      this.timeout = setTimeout(() => this.suggest(q), 300);
    });

    document.addEventListener('click', (e) => {
      if (!e.target.closest('.search-form')) this.suggestionsEl.classList.remove('show');
    });
  },

  async suggest(q) {
    try {
      const resp = await fetch(`/products/search/suggest/?q=${encodeURIComponent(q)}`);
      const data = await resp.json();
      if (!data.results.length) { this.suggestionsEl.classList.remove('show'); return; }
      this.suggestionsEl.innerHTML = data.results.map(r => `
        <a href="${r.url}" class="suggestion-item">
          <img src="${r.image}" alt="${r.name}" onerror="this.src='/static/images/no-image.svg'">
          <div>
            <div class="s-name">${r.name}</div>
            <div class="s-price">${r.price}</div>
          </div>
        </a>
      `).join('');
      this.suggestionsEl.classList.add('show');
    } catch (e) {}
  }
};

// =============================================
// PHONE INPUT FORMAT
// =============================================
function initPhoneInput() {
  document.querySelectorAll('#phone-input, #checkout-phone').forEach(input => {
    if (!input) return;
    // Ensure +998 prefix
    if (!input.value.startsWith('+998')) {
      input.value = '+998';
    }
    input.addEventListener('input', function () {
      let val = this.value.replace(/[^\d+]/g, '');
      if (!val.startsWith('+998')) val = '+998' + val.replace(/\+998/g, '');
      // Limit total digits
      const digits = val.slice(4).replace(/\D/g, '').slice(0, 9);
      this.value = '+998' + digits;
    });
    input.addEventListener('keydown', function (e) {
      // Prevent deleting +998
      if ((e.key === 'Backspace' || e.key === 'Delete') && this.selectionStart <= 4) {
        e.preventDefault();
      }
    });
    input.addEventListener('focus', function () {
      if (this.value.length <= 4) this.setSelectionRange(4, 4);
    });
  });
}

// =============================================
// CART QUANTITY CONTROLS
// =============================================
function initCartControls() {
  document.querySelectorAll('.qty-btn').forEach(btn => {
    btn.addEventListener('click', function () {
      const itemId = this.dataset.item;
      const action = this.dataset.action;
      const input = document.querySelector(`.qty-input[data-item="${itemId}"]`);
      if (!input) return;
      let val = parseInt(input.value) || 1;
      if (action === 'plus') val++;
      else if (action === 'minus') val = Math.max(0, val - 1);
      input.value = val;
      Cart.update(itemId, val);
    });
  });

  document.querySelectorAll('.qty-input').forEach(input => {
    input.addEventListener('change', function () {
      const itemId = this.dataset.item;
      const val = Math.max(0, parseInt(this.value) || 0);
      this.value = val;
      Cart.update(itemId, val);
    });
  });
}

// =============================================
// PRODUCT IMAGE GALLERY
// =============================================
function initImageGallery() {
  const mainImg = document.getElementById('main-product-img');
  if (!mainImg) return;
  document.querySelectorAll('.img-thumb').forEach(thumb => {
    thumb.addEventListener('click', function () {
      document.querySelectorAll('.img-thumb').forEach(t => t.classList.remove('active'));
      this.classList.add('active');
      mainImg.src = this.dataset.src;
      mainImg.style.opacity = '0';
      mainImg.style.transform = 'scale(0.95)';
      requestAnimationFrame(() => {
        mainImg.style.transition = '0.3s';
        mainImg.style.opacity = '1';
        mainImg.style.transform = 'scale(1)';
      });
    });
  });
}

// =============================================
// ADMIN NOTIFICATIONS POLL
// =============================================
function initAdminNotifications() {
  const badge = document.getElementById('notif-badge');
  const list = document.getElementById('notif-list');
  if (!badge || !list) return;

  async function poll() {
    try {
      const resp = await fetch('/admin-panel/notifications/');
      const data = await resp.json();
      badge.textContent = data.count;
      badge.style.display = data.count > 0 ? 'flex' : 'none';
      if (data.count > 0) {
        list.innerHTML = data.notifications.map(n => `
          <a href="${n.link || '#'}" class="dropdown-item py-2 px-3">
            <div class="d-flex gap-2">
              <div class="flex-grow-1">
                <div class="fw-600 small">${n.title}</div>
                <div class="text-muted" style="font-size:0.78rem">${n.created_at}</div>
              </div>
            </div>
          </a>
        `).join('');
      } else {
        list.innerHTML = '<div class="text-center text-muted py-3 small">Bildirishnoma yo\'q</div>';
      }
    } catch (e) {}
  }

  poll();
  setInterval(poll, 30000);

  // Mark as read on open
  document.getElementById('notif-toggle')?.addEventListener('click', async () => {
    await fetchPost('/admin-panel/notifications/mark-read/');
    badge.style.display = 'none';
  });
}

// =============================================
// PAGE LOADER
// =============================================
function initLoader() {
  const loader = document.getElementById('page-loader');
  if (loader) {
    window.addEventListener('load', () => {
      setTimeout(() => loader.classList.add('hidden'), 300);
    });
  }
}

// =============================================
// MOBILE SIDEBAR TOGGLE (Admin)
// =============================================
function initAdminSidebar() {
  const toggle = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('admin-sidebar');
  if (!toggle || !sidebar) return;
  toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#admin-sidebar') && !e.target.closest('#sidebar-toggle')) {
      sidebar.classList.remove('open');
    }
  });
}

// =============================================
// WEBSITE AI ASSISTANT
// =============================================
function initAIAssistant() {
  const toggle = document.getElementById('ai-assistant-toggle');
  const panel = document.getElementById('ai-assistant-panel');
  const close = document.getElementById('ai-assistant-close');
  const form = document.getElementById('ai-assistant-form');
  const input = document.getElementById('ai-assistant-input');
  const messages = document.getElementById('ai-assistant-messages');
  if (!toggle || !panel || !form || !input || !messages) return;

  const addMessage = (text, type) => {
    const message = document.createElement('div');
    message.className = `ai-message ai-message-${type}`;
    message.textContent = text;
    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;
    return message;
  };

  const setOpen = (isOpen) => {
    panel.hidden = !isOpen;
    toggle.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) input.focus();
  };
  toggle.addEventListener('click', () => setOpen(panel.hidden));
  close?.addEventListener('click', () => setOpen(false));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    addMessage(message, 'user');
    input.value = '';
    const pending = addMessage('Yozmoqda...', 'bot');
    const body = new FormData(form);
    body.set('message', message);
    try {
      const response = await fetch('/products/ai/chat/', { method: 'POST', body });
      const data = await response.json();
      pending.textContent = data.answer || data.error || 'Javob olishda xatolik yuz berdi.';
    } catch (error) {
      pending.textContent = 'AI bilan bog\'lanishda xatolik yuz berdi.';
    }
    messages.scrollTop = messages.scrollHeight;
  });
}

// =============================================
// PRICE RANGE SLIDER
// =============================================
function initPriceRange() {
  const minInput = document.getElementById('price-min');
  const maxInput = document.getElementById('price-max');
  const minDisplay = document.getElementById('price-min-display');
  const maxDisplay = document.getElementById('price-max-display');
  if (!minInput || !maxInput) return;

  function update() {
    if (minDisplay) minDisplay.textContent = formatMoney(minInput.value);
    if (maxDisplay) maxDisplay.textContent = formatMoney(maxInput.value);
  }

  minInput.addEventListener('input', update);
  maxInput.addEventListener('input', update);
  update();
}

// =============================================
// UTILITIES
// =============================================
function formatMoney(amount) {
  return Number(amount).toLocaleString('uz-UZ') + " so'm";
}

// Debounce helper
function debounce(fn, delay) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), delay); };
}

// =============================================
// INIT ALL
// =============================================
document.addEventListener('DOMContentLoaded', () => {
  ToastManager.init();
  Search.init();
  initPhoneInput();
  initCartControls();
  initImageGallery();
  initAdminNotifications();
  initLoader();
  initAdminSidebar();
  initAIAssistant();
  initPriceRange();

  // Add to cart buttons (event delegation)
  document.addEventListener('click', e => {
    const btn = e.target.closest('.btn-add-cart[data-product]');
    if (btn) {
      e.preventDefault();
      Cart.add(btn.dataset.product, parseInt(btn.dataset.qty || 1), btn);
    }
    // Favorite buttons
    const favBtn = e.target.closest('.fav-btn[data-product]');
    if (favBtn) {
      e.preventDefault();
      Favorites.toggle(favBtn.dataset.product, favBtn);
    }
    // Remove from cart
    const removeBtn = e.target.closest('.btn-remove-cart[data-item]');
    if (removeBtn) {
      e.preventDefault();
      if (confirm('Mahsulotni savatchadan olib tashlamoqchimisiz?')) Cart.remove(removeBtn.dataset.item);
    }
  });

  // Bootstrap tooltips
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
    new bootstrap.Tooltip(el);
  });
});
