const sensors = document.getElementById('sensors');
const statusEl = document.getElementById('status');
const select = document.getElementById('sensorSelect');
const csv = document.getElementById('csv');
const canvas = document.getElementById('chart');
const ctx = canvas.getContext('2d');
let selected = null;

function renderCurrent(current) {
  sensors.innerHTML = '';
  const keys = Object.keys(current).sort();
  select.innerHTML = keys.map(k => `<option value="${k}">${current[k].name || k}</option>`).join('');
  if (!selected && keys.length) selected = keys[0];
  select.value = selected;
  for (const k of keys) {
    const r = current[k];
    sensors.insertAdjacentHTML('beforeend', `<div class="sensor"><strong>${r.name || k}</strong><div class="value">${r.value ?? '—'} ${r.unit || ''}</div><small>${k} · ${r.timestamp}</small></div>`);
  }
}

async function drawHistory() {
  if (!selected) return;
  csv.href = `/api/export.csv?key=${encodeURIComponent(selected)}`;
  const rows = await fetch(`/api/readings/history?key=${encodeURIComponent(selected)}&limit=80`).then(r => r.json());
  ctx.clearRect(0,0,canvas.width,canvas.height);
  const values = rows.map(r => Number(r.value)).filter(Number.isFinite);
  if (values.length < 2) return;
  const min = Math.min(...values), max = Math.max(...values), range = max-min || 1;
  ctx.strokeStyle = '#0077b6'; ctx.lineWidth = 3; ctx.beginPath();
  values.forEach((v,i)=>{ const x=i*(canvas.width/(values.length-1)); const y=canvas.height-20-((v-min)/range)*(canvas.height-40); i?ctx.lineTo(x,y):ctx.moveTo(x,y); });
  ctx.stroke(); ctx.fillStyle='#333'; ctx.fillText(`${selected}: ${min.toFixed(1)} .. ${max.toFixed(1)}`, 12, 18);
}

select.addEventListener('change', () => { selected = select.value; drawHistory(); });
new EventSource('/api/events').onmessage = ev => { const data = JSON.parse(ev.data); renderCurrent(data.current); statusEl.textContent = JSON.stringify(data.status, null, 2); drawHistory(); };
