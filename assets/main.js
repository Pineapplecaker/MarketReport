(() => {
  'use strict';
  const $ = (selector, root = document) => root.querySelector(selector);
  const root = document.documentElement;
  const themeButton = $('#theme-toggle');
  const themeSymbol = $('#theme-symbol');
  const media = matchMedia('(prefers-color-scheme: dark)');
  function darkMode() {
    return root.dataset.theme ? root.dataset.theme === 'dark' : media.matches;
  }
  function syncTheme() {
    if (themeSymbol) themeSymbol.textContent = darkMode() ? '☀' : '◐';
    if (themeButton) {
      const label = darkMode() ? '切換淺色模式' : '切換深色模式';
      themeButton.setAttribute('aria-label', label);
      themeButton.title = label;
    }
    drawChart();
  }
  if (themeButton) themeButton.addEventListener('click', () => {
    root.dataset.theme = darkMode() ? 'light' : 'dark';
    try { localStorage.setItem('mr-theme', root.dataset.theme); } catch (_) {}
    syncTheme();
  });
  if (media.addEventListener) media.addEventListener('change', syncTheme);

  const search = $('#search'), dateFilter = $('#date'), results = $('#results');
  if (search && dateFilter && results) {
    const status = $('#status'), sort = $('#sort'), reset = $('#reset'), more = $('#load-more'), empty = $('#empty');
    const rows = [...results.querySelectorAll('.archive-row')];
    const pageSize = Number(results.dataset.pageSize) || 10;
    let visibleLimit = pageSize, index = new Map(), fullText = false, loading = true;
    function filter() {
      const words = search.value.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
      const date = dateFilter.value;
      const ordered = rows.slice().sort((a,b) => (sort.value === 'oldest' ? 1 : -1)*a.dataset.date.localeCompare(b.dataset.date));
      let total = 0;
      for (const el of ordered) {
        const text = (index.get(el.dataset.date) || el.textContent).toLocaleLowerCase();
        const matches = (!date || el.dataset.date === date) && words.every(word => text.includes(word));
        if (matches) total++;
        el.hidden = !matches || total > visibleLimit;
        results.append(el);
      }
      status.textContent = total + ' 份報表' + (total > visibleLimit ? ' · 顯示 ' + visibleLimit + ' 份' : '') + (words.length && !fullText ? (loading ? '（準備全文索引）' : '（僅標題與摘要搜尋）') : '');
      empty.hidden = total !== 0;
      more.hidden = total <= visibleLimit;
    }
    function changed() { visibleLimit = pageSize; filter(); }
    search.addEventListener('input',changed);
    dateFilter.addEventListener('change',changed);
    sort.addEventListener('change',changed);
    reset.addEventListener('click', () => { search.value = ''; dateFilter.value = ''; sort.value = 'newest'; changed(); search.focus(); });
    more.addEventListener('click', () => { visibleLimit += pageSize; filter(); });
    filter();
    fetch('search-index.json').then(r => {
      if (!r.ok) throw new Error('Index unavailable');
      return r.json();
    }).then(items => {
      if (!Array.isArray(items)) throw new Error('Invalid index');
      index = new Map(items.map(item => [item.date, [item.date,item.title,item.text].join(' ')]));
      fullText = true;
    }).catch(() => {}).finally(() => { loading = false; filter(); });
  }

  const canvas = $('#trend-chart');
  let points = [];
  if (canvas) {
    try { points = JSON.parse(canvas.dataset.points || '[]').filter(p => Number.isFinite(p.value)); } catch (_) {}
  }
  // The chart uses only dated closing observations generated at build time. No extrapolation.
  function drawChart() {
    if (!canvas || points.length < 2) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    const width = rect.width, height = Math.max(178,rect.height);
    if (!width || !ctx) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width*dpr); canvas.height = Math.round(height*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const css = getComputedStyle(root);
    const muted = css.getPropertyValue('--muted').trim();
    const line = css.getPropertyValue('--line').trim();
    const accent = css.getPropertyValue('--accent').trim();
    const paper = css.getPropertyValue('--paper').trim();
    const low = Math.min(...points.map(x=>x.value)), high = Math.max(...points.map(x=>x.value));
    const span = high-low || 100;
    const step = span > 4000 ? 2000 : span > 2000 ? 1000 : span > 800 ? 500 : span > 200 ? 100 : 50;
    const min = Math.floor((low-span*.08)/step)*step, max = Math.ceil((high+span*.08)/step)*step;
    const left=48, right=12, top=12, bottom=28, plotW=width-left-right, plotH=height-top-bottom;
    if (plotW <= 0 || plotH <= 0) return;
    const times=points.map(p=>Date.parse(p.date+'T00:00:00Z'));
    const px = i=>left+(times[i]-times[0])*plotW/(times[times.length-1]-times[0] || 1);
    const py = v=>top+(max-v)*plotH/(max-min);
    ctx.clearRect(0,0,width,height); ctx.font='10px system-ui,sans-serif'; ctx.textBaseline='middle';
    const tickCount = Math.round((max-min)/step), stride = Math.max(1,Math.ceil(tickCount/5));
    for(let i=0;i<=tickCount;i+=stride){
      const v=min+i*step,y=py(v);
      ctx.strokeStyle=line;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(width-right,y);ctx.stroke();
      ctx.fillStyle=muted;ctx.textAlign='right';ctx.fillText(Math.round(v).toLocaleString('en-US'),left-7,y);
    }
    ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(px(i),py(p.value)):ctx.moveTo(px(i),py(p.value)));
    ctx.lineTo(px(points.length-1),height-bottom);ctx.lineTo(left,height-bottom);ctx.closePath();
    const fill=ctx.createLinearGradient(0,top,0,height-bottom);
    fill.addColorStop(0,darkMode()?'rgba(96,177,240,.22)':'rgba(23,104,176,.15)');fill.addColorStop(1,'rgba(46,125,195,0)');
    ctx.fillStyle=fill;ctx.fill();
    ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(px(i),py(p.value)):ctx.moveTo(px(i),py(p.value)));
    ctx.lineWidth=2.2;ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle=accent;ctx.stroke();
    points.forEach((p,i)=>{ctx.beginPath();ctx.arc(px(i),py(p.value),i===points.length-1?3.8:2.8,0,2*Math.PI);ctx.fillStyle=accent;ctx.fill();ctx.strokeStyle=paper;ctx.lineWidth=1.2;ctx.stroke();});
    let lastX=-100;
    ctx.fillStyle=muted;ctx.textAlign='center';
    points.forEach((p,i)=>{
      const x=px(i);
      if (i!==0 && i!==points.length-1 && (x-lastX<47 || px(points.length-1)-x<47)) return;
      const drawX=Math.max(left,Math.min(width-17,x));
      ctx.fillText(p.date.slice(5).replace('-','/'),drawX,height-12);lastX=x;
    });
  }
  if (canvas) {
    if ('ResizeObserver' in window) {
      let frame=0;
      const observer=new ResizeObserver(()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(drawChart);});
      observer.observe(canvas.parentElement);
    } else window.addEventListener('resize',drawChart,{passive:true});
  }

  const report = $('#report-content');
  if (report) {
    for (const table of report.querySelectorAll('table')) {
      const wrap=document.createElement('div');wrap.className='table-scroll';wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label','報表表格，可水平捲動');
      table.before(wrap);wrap.append(table);table.classList.add('js-wrapped');
    }
    const re=/([+＋−－-]\s*\d[\d,]*(?:\.\d+)?\s*(?:%|％|點數|點|bps))/gi;
    const walker=document.createTreeWalker(report,NodeFilter.SHOW_TEXT);
    const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
    for(const node of nodes){
      if(node.parentElement.closest('code,pre,a,h1,h2,h3'))continue;
      const text=node.textContent;
      let last=0;const frag=document.createDocumentFragment();
      for(const match of text.matchAll(re)){
        frag.append(document.createTextNode(text.slice(last,match.index)));
        const span=document.createElement('span');span.className=/^[+＋]/.test(match[0])?'market-up':'market-down';span.textContent=match[0];frag.append(span);last=match.index+match[0].length;
      }
      if(last){frag.append(document.createTextNode(text.slice(last)));node.replaceWith(frag);}
    }
    // Only the explicitly directional "漲跌幅" table row gets unsigned positive coloring.
    for(const row of report.querySelectorAll('tr')){
      const cells=row.querySelectorAll('td');if(cells.length!==2||cells[0].textContent.trim()!=='漲跌幅')continue;
      if(/^\d+(?:\.\d+)?%$/.test(cells[1].textContent.trim()) && parseFloat(cells[1].textContent)>0) cells[1].classList.add('market-up');
    }
    const links=[...document.querySelectorAll('#report-toc a')];
    const sections=links.map(a=>document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
    const bar=$('#reading-bar');
    function updateReading(){
      const max=document.documentElement.scrollHeight-innerHeight;
      if(bar)bar.style.width=(max>0?Math.max(0,Math.min(100,scrollY/max*100)):100)+'%';
      let active=sections[0];
      for(const heading of sections){if(heading.getBoundingClientRect().top<=130)active=heading;else break;}
      for(const a of links){const isActive=active && decodeURIComponent(a.hash.slice(1))===active.id;a.classList.toggle('active',!!isActive);if(isActive)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');}
    }
    let pending=false;
    window.addEventListener('scroll',()=>{if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;updateReading();})}},{passive:true});
    window.addEventListener('resize',updateReading,{passive:true});updateReading();
    $('#print-report')?.addEventListener('click',()=>window.print());
    for(const a of report.querySelectorAll('a[href]')){
      try{const url=new URL(a.getAttribute('href'),location.href);if(!['http:','https:','file:'].includes(url.protocol)){a.removeAttribute('href');continue;}if(url.origin!==location.origin&&url.protocol!=='file:'){a.target='_blank';a.rel='noopener noreferrer';}}catch(_){a.removeAttribute('href');}
    }
  }
  syncTheme();
})();
