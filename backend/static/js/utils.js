/* utils.js — shared helpers for every page */

// ── API wrapper ──────────────────────────────────────────────────
const API = {
  async _req(method, path, body = null) {
    const token = localStorage.getItem('aether_token');
    const opts  = { method, headers: { 'Content-Type': 'application/json' } };
    if (token) opts.headers['Authorization'] = `Bearer ${token}`;
    if (body)  opts.body = JSON.stringify(body);
    const res = await fetch('/api' + path, opts);
    if (res.status === 401) {
      Auth.clear();
      window.location.href = '/pages/login.html';
      return null;
    }
    return res;
  },
  get:    (path)       => API._req('GET',    path),
  post:   (path, body) => API._req('POST',   path, body),
  put:    (path, body) => API._req('PUT',    path, body),
  patch:  (path, body) => API._req('PATCH',  path, body),
  delete: (path)       => API._req('DELETE', path),
};

// ── Auth helpers ─────────────────────────────────────────────────
const Auth = {
  getToken: ()       => localStorage.getItem('aether_token'),
  getUser:  ()       => JSON.parse(localStorage.getItem('aether_user') || 'null'),
  setSession(tok, u) { localStorage.setItem('aether_token', tok); localStorage.setItem('aether_user', JSON.stringify(u)); },
  clear()            { localStorage.removeItem('aether_token'); localStorage.removeItem('aether_user'); },
  requireAuth()      { if (!this.getToken()) { window.location.href = '/pages/login.html'; return false; } return true; },
  redirectIfLogged() { if (this.getToken()) window.location.href = '/'; },
};

// ── DOM helpers ──────────────────────────────────────────────────
const el      = id   => document.getElementById(id);
const show    = id   => { const e = el(id); if (e) e.style.display = ''; };
const hide    = id   => { const e = el(id); if (e) e.style.display = 'none'; };
const setHTML = (id, html)  => { const e = el(id); if (e) e.innerHTML = html; };
const setText = (id, text)  => { const e = el(id); if (e) e.textContent = text; };

function showMsg(id, msg, type = 'error') {
  const e = el(id);
  if (!e) return;
  e.className = `alert-box alert-${type}`;
  e.textContent = msg;
  e.style.display = 'block';
}
function hideMsg(id) { const e = el(id); if (e) e.style.display = 'none'; }

// ── Navbar ───────────────────────────────────────────────────────
function initNav() {
  const user   = Auth.getUser();
  const userEl = document.querySelector('.nav-user');
  if (userEl && user) userEl.textContent = `👤 ${user.username}`;
  const logoutBtn = el('btn-logout');
  if (logoutBtn) logoutBtn.onclick = () => { Auth.clear(); window.location.href = '/pages/login.html'; };
}

// ── Clock ────────────────────────────────────────────────────────
function startClock(dateId) {
  function tick() {
    const now = new Date();
    if (dateId) setText(dateId, now.toLocaleDateString('en-US', { weekday:'long', month:'long', day:'numeric', year:'numeric' }));
  }
  tick(); setInterval(tick, 60000);
}

// ── Weather helpers ──────────────────────────────────────────────
function weatherEmoji(code, isDay = true) {
  if (code >= 200 && code < 300) return '⛈️';
  if (code >= 300 && code < 400) return '🌦️';
  if (code >= 500 && code < 600) return code >= 502 ? '🌧️' : '🌦️';
  if (code >= 600 && code < 700) return '❄️';
  if (code >= 700 && code < 800) return code === 781 ? '🌪️' : '🌫️';
  if (code === 800) return isDay ? '☀️' : '🌙';
  if (code === 801) return isDay ? '🌤️' : '🌙';
  if (code === 802) return '⛅';
  if (code >= 803)  return '☁️';
  return '🌈';
}
const toUnit    = (c, f) => f ? Math.round(c * 9/5 + 32) : Math.round(c);
const unitLabel = f      => f ? '°F' : '°C';
const windDir   = deg    => ['N','NE','E','SE','S','SW','W','NW'][Math.round(deg/45)%8];

function fmtTime(ts, offset) {
  const d = new Date((ts + offset) * 1000);
  let h = d.getUTCHours(), m = d.getUTCMinutes();
  const ap = h >= 12 ? 'PM' : 'AM';
  h = h % 12 || 12;
  return `${h}:${m.toString().padStart(2,'0')} ${ap}`;
}
function condDesc(code) {
  if (code >= 200 && code < 300) return 'Thunderstorm';
  if (code >= 300 && code < 400) return 'Drizzle';
  if (code >= 500 && code < 600) return 'Rain';
  if (code >= 600 && code < 700) return 'Snow';
  if (code >= 700 && code < 800) return 'Fog';
  if (code === 800) return 'Clear';
  if (code <= 802)  return 'Partly Cloudy';
  return 'Overcast';
}
function sevColor(s) {
  return {extreme:'#ff5252',severe:'#ef9a9a',moderate:'#ffb74d',low:'#a5d6a7'}[s] || '#7986cb';
}

// ── Build daily buckets from 3-hour OWM list ─────────────────────
function buildDailyForecast(list) {
  const map = {};
  list.forEach(item => {
    const d   = new Date(item.dt * 1000);
    const key = d.toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric'});
    if (!map[key]) map[key] = { temps:[], codes:[], rain:0, date:d };
    map[key].temps.push(item.main.temp);
    map[key].codes.push(item.weather[0].id);
    map[key].rain += (item.rain?.['3h'] || 0);
  });
  return Object.entries(map).slice(0, 6);
}

// ── Fake past-5-days based on current temp ───────────────────────
function fakePastDays(baseTemp) {
  return Array.from({length:5}, (_, i) => {
    const d = new Date(); d.setDate(d.getDate() - (5 - i));
    const v = (Math.random() - 0.5) * 8;
    return {
      label: d.toLocaleDateString('en-US', {weekday:'short'}),
      date:  d.toLocaleDateString('en-US', {month:'short', day:'numeric'}),
      hi: baseTemp + Math.abs(v) + 2,
      lo: baseTemp - Math.abs(v) - 2,
      code: [800,801,500,802,804,200][Math.floor(Math.random()*6)],
      rain: Math.random() > 0.6 ? (Math.random()*10).toFixed(1) : 0,
    };
  });
}
