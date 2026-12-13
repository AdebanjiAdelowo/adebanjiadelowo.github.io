// Enhances roadmaps.html: shows one roadmap at a time, draws the map and keeps progress in this browser.
(() => {
const $ = s => document.querySelector(s);
const KEY = 'proof-roadmaps-v1';
let saved = {};
try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch {} };
const sections = [...document.querySelectorAll('.roadmap')];
let current = null;
const months = () => [...current.querySelectorAll('.month')];
const boxes = m => [...m.querySelectorAll('[type=checkbox]')];
const done = m => boxes(m).every(b => b.checked);

// Map geometry: start point, then six controls, and the label offset for each.
const P=[[85,405],[190,300],[335,375],[440,235],[305,130],[500,85],[600,215]],LP=[null,[0,48],[0,48],[0,50],[0,-36],[0,-36],[0,48]];
const ring=(cx,cy,r,s)=>{let d='';for(let i=0;i<=60;i++){const a=i/60*2*Math.PI,q=r*(1+.13*Math.sin(3*a+s)+.08*Math.sin(5*a-s*2));d+=(i?'L':'M')+(cx+q*1.35*Math.cos(a)).toFixed(1)+' '+(cy+q*Math.sin(a)).toFixed(1)}return d+'Z'};
const hills=[[215,190,9,1],[520,330,9,2.4],[120,470,5,4],[620,40,5,.4]].map(([x,y,n,s])=>Array.from({length:n},(_,i)=>`<path d="${ring(x,y,16+i*19,s+i*.07)}" stroke-width="${i%4==3?2.6:1.2}"/>`).join('')).join('');

function drawMap() {
  let legs = '';
  for (let i = 0; i < 6; i++) {
    const [a, b] = P[i], [c, d] = P[i + 1], l = Math.hypot(c - a, d - b), x = (c - a) / l * 29, y = (d - b) / l * 29;
    legs += `<path d="M${a + x} ${b + y}L${c - x} ${d - y}"/>`;
  }
  const controls = months().map((m, i) => {
    const [x, y] = P[i + 1], [a, b] = LP[i + 1], last = i === 5;
    return `<a href="#${m.id}" aria-label="${i + 1} ${m.dataset.label}: ${m.querySelector('h3').textContent}" class="${done(m) ? 'done' : ''}"><circle class="ring" cx="${x}" cy="${y}" r="26"/>${last ? `<circle cx="${x}" cy="${y}" r="34" fill="none" stroke="var(--course)" stroke-width="4"/>` : ''}<text class="n" x="${x}" y="${y + 8}">${i + 1}</text> <text x="${x + a}" y="${y + b + (last ? 10 : 0)}" text-anchor="middle">${m.dataset.label}</text></a>`;
  }).join('');
  $('#map').innerHTML = `<g fill="none" stroke="var(--contour)" opacity=".75">${hills}</g><path d="M-10 60C70 70 60 130 20 170S-10 230-10 230Z" fill="var(--water)"/><g stroke="var(--course)" stroke-width="5">${legs}</g><path d="M85 378l25 42H60Z" fill="var(--land)" stroke="var(--course)" stroke-width="5"/><text x="85" y="450" text-anchor="middle">Start</text>${controls}`;
}
const say = text => { current.querySelector('[role=status]').textContent = text; };
function refresh() {
  months().forEach(m => m.classList.toggle('done', done(m)));
  drawMap();
  say(`${months().filter(done).length} of 6 months passed`);
}
function show(id) {
  current = sections.find(s => s.id === id) || sections[0];
  sections.forEach(s => s.classList.toggle('on', s === current));
  document.querySelectorAll('.tabs a').forEach(a => a.hash === '#' + current.id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  refresh();
}
function route() {
  const id = location.hash.slice(1), section = id.split('-')[0];
  if (!sections.some(s => s.id === section)) { if (!current) show(); return; }
  show(section);
  document.getElementById(id)?.scrollIntoView();
}

document.documentElement.classList.add('js');
document.querySelectorAll('.save').forEach(e => { e.hidden = false; });
document.querySelectorAll('.month input').forEach(e => {
  if (e.type === 'checkbox') e.checked = !!saved[e.id]; else e.value = saved[e.id] || '';
});
$('.tabs').addEventListener('click', event => {
  const tab = event.target.closest('a');
  if (!tab) return;
  // Switch in place so the map stays in view.
  event.preventDefault();
  show(tab.hash.slice(1));
  history.replaceState(null, '', tab.hash);
});
document.addEventListener('input', event => {
  const e = event.target;
  if (!e.closest('.month')) return;
  saved[e.id] = e.type === 'checkbox' ? e.checked : e.value.trim();
  save();
  if (e.type === 'checkbox') refresh();
});
document.addEventListener('click', async event => {
  if (!event.target.matches('.act')) return;
  const text = current.querySelector('h2').textContent + ': my evidence\n\n' + months().map((m, i) =>
    `Month ${i + 1}. ${m.querySelector('h3').textContent}\n${boxes(m).filter(b => b.checked).length} of 3 checks passed\nProof: ${m.querySelector('[type=url]').value.trim() || 'not added yet'}`).join('\n\n');
  try { await navigator.clipboard.writeText(text); say('Evidence list copied'); }
  catch { say('Copying was blocked. Allow clipboard access and try again.'); }
});
addEventListener('hashchange', route);
route();
})();
