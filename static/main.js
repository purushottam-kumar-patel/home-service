/* ─── GLOBAL STATE ─────────────────────────────────────────────────────── */
let currentRole = 'user';
let currentRating = 0;

/* ─── MODAL HELPERS ────────────────────────────────────────────────────── */
function openModal(id) { document.getElementById(id).style.display = 'flex'; }
function closeModal(id) { document.getElementById(id).style.display = 'none'; }
function switchModal(close, open) { closeModal(close); openModal(open); }
window.addEventListener('click', e => {
    if (e.target.classList.contains('modal-overlay')) e.target.style.display = 'none';
});

/* ─── AUTH STATE ───────────────────────────────────────────────────────── */
function saveUser(data, role) {
    localStorage.setItem('user_id',   data.user_id || '');
    localStorage.setItem('user_name', data.name    || '');
    localStorage.setItem('user_role', role);
}

function getLoggedUser() {
    return {
        id:   parseInt(localStorage.getItem('user_id')),
        name: localStorage.getItem('user_name'),
        role: localStorage.getItem('user_role'),
    };
}

function updateNavForUser() {
    const u = getLoggedUser();
    const actions = document.getElementById('nav-actions');
    if (!actions) return;
    if (u.id) {
        const dashUrl = u.role === 'provider' ? '/provider-dashboard' : (u.role === 'admin' ? '/admin' : '/dashboard');
        actions.innerHTML = `
            <a href="${dashUrl}" class="btn-outline small">Dashboard</a>
            <button class="btn-outline small" onclick="doLogout()">Logout</button>
        `;
    }
}

async function doLogout() {
    await fetch('/api/logout', { method: 'POST' });
    localStorage.clear();
    window.location.href = '/';
}

/* ─── REGISTER ─────────────────────────────────────────────────────────── */
function setRole(role) {
    currentRole = role;
    document.getElementById('tab-user').classList.toggle('active', role === 'user');
    document.getElementById('tab-provider').classList.toggle('active', role === 'provider');
    document.getElementById('provider-fields').style.display = role === 'provider' ? 'block' : 'none';
}

async function submitRegister(e) {
    e.preventDefault();
    const btn = document.getElementById('reg-btn');
    const msg = document.getElementById('reg-msg');
    btn.textContent = 'Creating...'; btn.disabled = true;
    const payload = {
        name:        document.getElementById('r-name').value,
        email:       document.getElementById('r-email').value,
        phone:       document.getElementById('r-phone').value,
        password:    document.getElementById('r-pass').value,
        location:    document.getElementById('r-location').value,
        role:        currentRole,
        category:    document.getElementById('r-category')?.value || '',
        hourly_rate: document.getElementById('r-rate')?.value || 0,
        bio:         document.getElementById('r-bio')?.value || '',
    };
    const res  = await fetch('/api/register', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const data = await res.json();
    showFeedback(msg, data.status === 'success', data.message);
    if (data.status === 'success') {
        localStorage.setItem('user_id',   data.user_id);
        localStorage.setItem('user_name', data.name);
        localStorage.setItem('user_role', data.role);
        localStorage.setItem('user_email', payload.email);
        setTimeout(() => {
            closeModal('register-modal');
            window.location.href = data.role === 'provider' ? '/provider-dashboard' : '/dashboard';
        }, 1200);
    } else { btn.textContent = 'Create Account'; btn.disabled = false; }
}

/* ─── LOGIN ─────────────────────────────────────────────────────────────── */
async function submitLogin(e) {
    e.preventDefault();
    const btn = document.getElementById('login-btn');
    const msg = document.getElementById('login-msg');
    btn.textContent = 'Logging in...'; btn.disabled = true;
    const payload = {
        email:    document.getElementById('l-email').value,
        password: document.getElementById('l-pass').value,
    };
    const res  = await fetch('/api/login', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const data = await res.json();
    showFeedback(msg, data.status === 'success', data.message);
    if (data.status === 'success') {
        localStorage.setItem('user_id',    data.user_id);
        localStorage.setItem('user_name',  data.name);
        localStorage.setItem('user_role',  data.role);
        localStorage.setItem('user_email', data.email);
        setTimeout(() => {
            closeModal('login-modal');
            window.location.href = data.role === 'provider' ? '/provider-dashboard' : (data.role === 'admin' ? '/admin' : '/dashboard');
        }, 800);
    } else { btn.textContent = 'Login'; btn.disabled = false; }
}

/* ─── LOAD SERVICES ─────────────────────────────────────────────────────── */
async function loadServices() {
    const grid = document.getElementById('service-grid');
    if (!grid) return;
    const res  = await fetch('/api/services');
    const data = await res.json();
    grid.innerHTML = data.services.map(s => `
        <div class="service-card" onclick="browseCategory('${s.name}')">
            <div class="service-icon">${s.icon}</div>
            <h3>${s.name}</h3>
            <p>${s.desc}</p>
            <div class="service-price">From ₹${s.base_price}</div>
        </div>
    `).join('');
    // Populate dropdowns
    populateServiceDropdowns(data.services);
}

function populateServiceDropdowns(services) {
    ['hero-service','filter-category','r-category','est-service'].forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        services.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.name; opt.textContent = s.name;
            el.appendChild(opt);
        });
    });
}

function browseCategory(cat) {
    document.getElementById('filter-category').value = cat;
    loadProviders();
    document.getElementById('providers').scrollIntoView({ behavior: 'smooth' });
}

function heroSearch() {
    const cat = document.getElementById('hero-service').value;
    const loc = document.getElementById('hero-location').value;
    if (cat) document.getElementById('filter-category').value = cat;
    if (loc) document.getElementById('filter-location').value = loc;
    loadProviders();
    document.getElementById('providers').scrollIntoView({ behavior: 'smooth' });
}

/* ─── LOAD PROVIDERS ────────────────────────────────────────────────────── */
async function loadProviders() {
    const grid = document.getElementById('provider-grid');
    if (!grid) return;
    const cat = document.getElementById('filter-category')?.value || '';
    const loc = document.getElementById('filter-location')?.value || '';
    const res  = await fetch(`/api/providers?category=${encodeURIComponent(cat)}&location=${encodeURIComponent(loc)}`);
    const data = await res.json();
    if (!data.providers.length) {
        grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;color:var(--muted);padding:3rem">No providers found. Try a different filter.</div>';
        return;
    }
    grid.innerHTML = data.providers.map(p => `
        <div class="provider-card">
            <div class="prov-head">
                <div class="prov-avatar">${p.name.charAt(0)}</div>
                <div>
                    <div class="prov-name">${p.name}</div>
                    <div class="prov-cat">${p.category}</div>
                    <div class="prov-rating">${'⭐'.repeat(Math.round(p.avg_rating||0))} ${p.avg_rating||'New'} (${p.total_reviews} reviews)</div>
                </div>
            </div>
            ${p.verified ? '<span class="verified-tag">✅ Verified</span>' : ''}
            <p class="prov-bio">${p.bio||'Experienced professional ready to help.'}</p>
            <div class="prov-meta">
                <span>📍 ${p.location}</span>
                <span class="prov-rate">₹${p.hourly_rate}/hr</span>
            </div>
            <button class="btn-primary" style="width:100%" onclick="openBookingModal(${p.id},'${p.name}','${p.category}',${p.hourly_rate})">Book Now</button>
        </div>
    `).join('');
}

/* ─── BOOKING MODAL ─────────────────────────────────────────────────────── */
function openBookingModal(pid, name, category, rate) {
    const u = getLoggedUser();
    if (!u.id) { closeModal('booking-modal'); openModal('login-modal'); return; }
    document.getElementById('bm-provider-id').value = pid;
    document.getElementById('bm-provider-name').textContent = name;
    document.getElementById('bm-service').value = category;
    document.getElementById('bm-service-info').textContent = `₹${rate}/hr · ${name}`;
    document.getElementById('bm-price-preview').textContent = `Estimated cost from ₹${rate} (1 hr)`;
    // Set min date to today
    document.getElementById('bm-date').min = new Date().toISOString().split('T')[0];
    openModal('booking-modal');
}

async function submitBooking(e) {
    e.preventDefault();
    const u = getLoggedUser();
    const msg = document.getElementById('booking-msg');
    const payload = {
        user_id:     u.id,
        provider_id: parseInt(document.getElementById('bm-provider-id').value),
        service:     document.getElementById('bm-service').value,
        address:     document.getElementById('bm-address').value,
        date:        document.getElementById('bm-date').value,
        time:        document.getElementById('bm-time').value,
        notes:       document.getElementById('bm-notes').value,
        price:       0,
    };
    const res  = await fetch('/api/book', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const data = await res.json();
    showFeedback(msg, data.status === 'success', data.message);
    if (data.status === 'success') {
        setTimeout(() => { closeModal('booking-modal'); window.location.href='/dashboard'; }, 1500);
    }
}

/* ─── PRICE ESTIMATOR ───────────────────────────────────────────────────── */
async function getEstimate() {
    const service = document.getElementById('est-service').value;
    const hours   = document.getElementById('est-hours').value;
    if (!service) return alert('Please select a service.');
    const res  = await fetch('/api/estimate', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({service, hours}) });
    const data = await res.json();
    const box  = document.getElementById('estimate-result');
    box.style.display = 'block';
    box.innerHTML = data.status === 'success'
        ? `<div class="est-price">₹${data.estimated_price}</div><p style="color:var(--muted);margin-top:0.5rem">${data.service} · ${data.hours} hr(s) · ${data.note}</p>`
        : `<p style="color:var(--danger)">${data.message}</p>`;
}

/* ─── CONTACT FORM ──────────────────────────────────────────────────────── */
async function submitContact(e) {
    e.preventDefault();
    const msg = document.getElementById('contact-msg');
    const payload = {
        name:    document.getElementById('cn').value,
        email:   document.getElementById('ce').value,
        message: document.getElementById('cm').value,
    };
    const res  = await fetch('/api/contact', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const data = await res.json();
    showFeedback(msg, data.status === 'success', data.message);
    if (data.status === 'success') e.target.reset();
}

/* ─── REVIEW FORM ────────────────────────────────────────────────────────── */
function setRating(val) {
    currentRating = val;
    document.getElementById('rv-rating').value = val;
    document.querySelectorAll('#star-rating span').forEach((s,i) => s.classList.toggle('active', i < val));
}

async function submitReview(e) {
    e.preventDefault();
    const u = getLoggedUser();
    const msg = document.getElementById('review-msg');
    const payload = {
        booking_id:  parseInt(document.getElementById('rv-booking').value),
        provider_id: parseInt(document.getElementById('rv-provider').value),
        user_id:     u.id,
        rating:      currentRating,
        comment:     document.getElementById('rv-comment').value,
    };
    if (!payload.rating) { showFeedback(msg, false, 'Please select a star rating.'); return; }
    const res  = await fetch('/api/review', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const data = await res.json();
    showFeedback(msg, data.status === 'success', data.message);
    if (data.status === 'success') e.target.reset(), setRating(0);
}

/* ─── UTILITY ────────────────────────────────────────────────────────────── */
function showFeedback(el, success, text) {
    el.textContent = text;
    el.className = 'form-feedback ' + (success ? 'success' : 'error');
}

/* ─── INIT ───────────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
    loadServices();
    loadProviders();
    updateNavForUser();

    // Navbar scroll effect
    window.addEventListener('scroll', () => {
        document.getElementById('navbar')?.classList.toggle('scrolled', window.scrollY > 50);
    });

    // Scroll reveal
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible'); });
    }, { threshold: 0.1 });
    document.querySelectorAll('.section, .service-card, .step-card, .provider-card, .testimonial-card').forEach(el => {
        el.style.opacity = '0'; el.style.transform = 'translateY(30px)';
        el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(el);
    });
    const style = document.createElement('style');
    style.innerHTML = '.visible { opacity: 1 !important; transform: translateY(0) !important; }';
    document.head.appendChild(style);
});
