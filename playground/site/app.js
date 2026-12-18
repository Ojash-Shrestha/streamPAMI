'use strict';
const $ = id => document.getElementById(id);
const colors = ['#f1cc88','#f2f0ec','#89afad','#b38b6c','#9098aa'];
const descriptions = {
  DSTree: ['Exact', 'Counts every frequent pattern in the sliding window.'],
  MineSW: ['Lower bound', 'Prunes candidates (r = 0.75). Counts can be low and frequent patterns can disappear.'],
  FPStream: ['Approximate', 'Summarizes the full history in tilted time frames (ε = 0.1).'],
  LossyCounting: ['Approximate', 'Prunes infrequent candidates across the full history (ε = 0.1).'],
  Moment: ['Closed', 'Keeps closed patterns. Its minimum count uses the full window capacity even before it fills.'],
  CFIStream: ['Closed', 'Keeps closed patterns using the actual number of baskets in the window.'],
  DSTreeMaximal: ['Maximal', 'Keeps patterns with no larger frequent pattern containing them.']
};
const names = Object.keys(descriptions);
const historyMiners = ['FPStream','LossyCounting'];
const selected = new Set(['DSTree','MineSW','FPStream','Moment']);
const stream = () => REPLAYS.streams[$('scenario').value];
const pad = n => String(n).padStart(2,'0');
let step = 6, timer = null, percent = false;

for (const name of Object.keys(REPLAYS.streams)) $('scenario').add(new Option(name,name));
names.forEach((name,i) => {
  const button = document.createElement('button');
  button.style.setProperty('--color','var(--gold)');
  button.title = descriptions[name][1];
  button.setAttribute('aria-label',name);
  button.onclick = () => {
    if (selected.has(name)) {
      if (selected.size === 3) return;
      selected.delete(name);
    } else {
      if (selected.size === 6) return;
      selected.add(name);
    }
    render();
  };
  $('choices').append(button);
});

function draw() {
  const w = $('chart').clientWidth;
  const x = i => 25 + (w-40)*i/9;
  const y = n => 15 + (10-n)*14;
  const left = Math.max(0,step-Number($('width').value));
  let svg = '<svg role="img" aria-label="Item counts across ten batches. Shading marks the sliding window.">';
  svg += `<rect x="${x(left)-10}" y="10" width="${x(step-1)-x(left)+20}" height="145" fill="#efc983" opacity=".07"/>`;
  for (let n=0;n<=10;n+=2) {
    svg += `<path d="M25 ${y(n)} H${w-15}" stroke="#343537"/><text x="0" y="${y(n)+4}" fill="#aca9a2" font-size="11">${n}</text>`;
  }
  stream().batches.forEach((_,i) => {
    svg += `<text x="${x(i)}" y="178" text-anchor="middle" fill="${i===step-1?colors[0]:'#aca9a2'}" font-size="12">${pad(i+1)}</text>`;
  });
  svg += `<path d="M${x(step-1)} 10 V155" stroke="#efc983" stroke-dasharray="3 4"/>`;
  $('legend').innerHTML = REPLAYS.items.map((item,j) => {
    const values = stream().batches.map(batch => batch.filter(row => row.includes(item)).length);
    const points = values.map((v,i) => x(i)+','+y(v));
    svg += `<g stroke="${colors[j]}" stroke-width="2.5" fill="none" stroke-linejoin="round">
      <polyline points="${points.slice(0,step).join(' ')}"/>
      <polyline points="${points.slice(step-1).join(' ')}" opacity=".38" stroke-dasharray="5 5"/>
      <circle cx="${x(step-1)}" cy="${y(values[step-1])}" r="4" fill="#191a1d"/></g>`;
    return `<div><i style="--color:${colors[j]}"></i>${item}<b>${values[step-1]}</b></div>`;
  }).join('');
  $('chart').innerHTML = svg+'</svg>';
}

function rank(active, width) {
  const key = parseInt($('support').value,10)+'-'+width;
  const run = METRICS.streams[$('scenario').value][key];
  const rows = active.map(name => ({
    name, ns:run[name][0][step-1], bytes:run[name][1][step-1]
  })).sort((a,b)=>a.ns-b.ns);
  const best = rows[0];
  const least = Math.min(...rows.map(r=>r.bytes));
  const most = Math.max(...rows.map(r=>r.bytes));
  const slowest = rows[rows.length-1].ns;
  const time = n => n<1e6 ? (n/1e3).toFixed(1)+' µs' : (n/1e6).toFixed(3)+' ms';
  const memory = n => (n/1024).toFixed(1)+' KiB';
  const winners = rows.filter(r=>r.ns===best.ns).map(r=>r.name).join(' & ');
  $('leader').innerHTML = `<small>FASTEST THROUGH ${10*step} BASKETS</small>
    <div class="row"><h2>${winners}</h2><b>${time(best.ns)}</b></div>`;
  const metric = (label,fraction) => `<div>${label}<span><em style="width:${100*fraction}%"></em></span></div>`;
  $('ranking').innerHTML = '<div class="entry labels"><div>Miner</div><div>Time</div><div>Peak memory</div></div>'+
    rows.map(({name,ns,bytes})=>`<div class="entry">
      <div><small>${pad(1+rows.findIndex(row=>row.ns===ns))}</small>${name}</div>
      ${metric(time(ns),ns/slowest)}
      ${metric(memory(bytes),bytes/most)}
    </div>`).join('');
  $('limits').textContent = 'Lowest peak · '+rows.filter(r=>r.bytes===least).map(r=>r.name).join(' & ')+
    ' ('+memory(least)+'). Median time includes queries. Peaks cover Python allocations. Miners differ in output and history.';
}

function render() {
  const width = Number($('width').value);
  const frame = stream().runs[parseInt($('support').value,10)+'-'+width][step-1];
  $('seek').value = step;
  $('prev').disabled = step===1;
  $('next').disabled = step===10;
  $('counter').textContent = pad(step)+' / 10';
  $('batch').textContent = 'Batch '+pad(step);
  $('play').textContent = timer ? 'Ⅱ Pause' : step===10 ? '↻ Replay' : '▶ Play';
  $('limit').textContent = selected.size+' selected · Choose 3–6';
  draw();
  const active = names.filter(n=>selected.has(n));
  Array.from($('choices').children).forEach((button,i) => {
    const on = selected.has(names[i]);
    button.setAttribute('aria-pressed',on);
    button.setAttribute('aria-disabled',on ? selected.size===3 : selected.size===6);
    button.textContent = (on?'✓ ':'+ ')+names[i];
  });
  rank(active, width);
  const patterns = [...new Set(active.flatMap(n=>Object.keys(frame[n])))].sort();
  const capacity = n => 10*(historyMiners.includes(n)?step:Math.min(step,width));
  const style = () => 'style="--color:var(--gold)"';
  const heads = active.map(n => `<th scope="col" ${style(n)}>${n}
    <small>${descriptions[n][0]} · ${Object.keys(frame[n]).length} found</small>
    <small>${historyMiners.includes(n)?'All':'Latest'} ${capacity(n)} baskets</small></th>`).join('');
  const rows = patterns.map(p => {
    const cells = active.map(n => {
      const count = frame[n][p];
      if (count===undefined) return '<td aria-label="Not reported">—</td>';
      const ratio = count*100/capacity(n);
      return `<td ${style(n)}>${percent?Number(ratio.toFixed(1))+'%':count}
        <span><em style="width:${ratio}%"></em></span></td>`;
    }).join('');
    return `<tr><th scope="row">${p}</th>${cells}</tr>`;
  }).join('');
  $('results').innerHTML = `<thead><tr><th scope="col">Itemset<small>${patterns.length} distinct</small></th>${heads}</tr></thead><tbody>${rows}</tbody>`;
  $('note').textContent = 'A dash means the miner omitted the pattern. Bars show support as a share of each column’s baskets.'+
    (active.some(n=>historyMiners.includes(n))?' The sliding window only affects recent-basket miners.':'')+
    (active.includes('Moment') && step<width?' Moment already requires '+Math.ceil(parseInt($('support').value,10)/100*(10*width))+' baskets for a match.':'');
}

function stop() { clearInterval(timer); timer=null; }
function jump(n) { stop(); step=Math.max(1,Math.min(10,n)); render(); }
function start() {
  stop();
  if (step===10) step=1;
  timer = setInterval(() => {
    step++;
    if (step===10) stop();
    render();
  }, Number($('speed').value));
  render();
}
$('play').onclick = () => timer ? jump(step) : start();
$('prev').onclick = () => jump(step-1);
$('next').onclick = () => jump(step+1);
$('seek').oninput = e => jump(Number(e.target.value));
$('chart').onclick = e => {
  const rect = $('chart').getBoundingClientRect();
  jump(1+Math.round(9*(e.clientX-rect.left-25)/(rect.width-40)));
};
$('speed').onchange = () => { if (timer) start(); };
for (const id of ['scenario','support','width']) $(id).onchange = () => jump(step);
$('units').onclick = () => {
  percent=!percent;
  $('units').setAttribute('aria-pressed',percent);
  $('units').textContent = percent?'Show counts':'Show %';
  render();
};
function show(html) {
  jump(step);
  $('info').innerHTML = html;
  document.querySelector('dialog').showModal();
}
$('method').onclick = () => show(`<h2>How we measure</h2>
<p>Each miner processes the same batches in order. Rank 01 is the lowest median elapsed time from batch 1 through the current batch. Shorter bars mean less time or memory. Each column scales to its largest value.</p>
<p><b>Time</b> · After a warm-up, we timed batch processing and one pattern query per batch in ${METRICS.trials} runs with shuffled miner order. Setup and playback are excluded.</p>
<p><b>Peak memory</b> · The median of ${METRICS.memoryTrials} separate runs measures peak allocations traced by Python from miner construction onward. This excludes preloaded baskets, interpreter startup and untracked native memory. One KiB is 1,024 bytes.</p>
<p><b>Context</b> · Python ${METRICS.python} on a shared Intel Xeon Platinum 8573C host. These tiny samples illustrate trade-offs. Close finishes can change on another run. Closed, maximal and approximate miners perform different tasks.</p>
<a href="https://github.com/Ojash-Shrestha/streamPAMI/tree/main/playground">Reproduce the measurements ↗</a>`);
$('inspect').onclick = () => show(`<h2>Batch ${pad(step)}</h2><ol>${stream().batches[step-1].map(row=>'<li>'+row.join(', ')+'</li>').join('')}</ol>`);
$('guide').onclick = () => show(`<h2>How it works</h2>
<p>Each stream has 100 synthetic shopping baskets. Press Play or click a batch on the chart. Dashed lines preview future baskets. Shading marks the sliding window.</p>
<p>Each line counts baskets containing one item. Each table row counts baskets containing <b>all</b> items in that row. At 35% support, a pattern needs at least 11 of 30 baskets to qualify in an exact, full three-batch window.</p>
<p>Compare the same time spans and pattern types. Approximate miners may report candidates below the threshold. A closed pattern has no larger pattern with the same count.</p>
${names.map(n=>'<p><b>'+n+'</b> · '+descriptions[n][1]+'</p>').join('')}
<p>The page replays Python outputs after each batch. Playback speed controls the animation only.</p>
<a href="https://github.com/Ojash-Shrestha/streamPAMI#algorithms">Read the algorithm docs ↗</a>`);
window.addEventListener('resize',draw);
render();
