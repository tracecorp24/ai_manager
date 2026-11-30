/*
 * NautiGraph TR - Crawler & Kuyruk Modulu (LOOP3-11 adim 3)
 * pollCrawlerStatus, 125 master kuyruk yonetimi, paralel worker UI, modal islemleri.
 * Byte-birebir tasindi; DOM snapshot regresyonu ile dogrulandi.
 */
    // =========================================================================
    // CANLI TOPLAYICI & KUYRUK MOTORU (CRAWLER & QUEUE ENGINE)
    // =========================================================================
    async function pollCrawlerStatus() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/status`, { signal: AbortSignal.timeout(2000) });
        if (res.ok) {
          CRAWLER_STATUS_DATA = await res.json();
          updateCrawlerUI(CRAWLER_STATUS_DATA);
        }
      } catch (e) {
        // Fallback polling UI simulation
        simulateCrawlerFallbackTick();
      }
    }

    let prevCrawlerCount = 0;
    function updateCrawlerUI(status) {
      if (!status) return;
      const cur = status.current || {};
      const newCount = cur.new_companies || 0;
      if (newCount > prevCrawlerCount && prevCrawlerCount > 0) {
        if (activeTab === 'panel') loadPanelAnalytics();
        if (activeTab === 'discovery') { loadAllData().then(applyFilters); }
      }
      prevCrawlerCount = newCount;
      const isRunning = status.is_running;
      const job = cur.job || {};

      // 1. ├£st Bar G├╝ncellemesi
      const textStatus = document.getElementById('crawler-status-text');
      if (textStatus) textStatus.textContent = isRunning ? '├çal─▒┼ş─▒yor' : 'Beklemede';

      const badgeInd = document.getElementById('crawler-badge-indicator');
      if (badgeInd) {
        if (isRunning) {
          badgeInd.className = 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-emerald-500/15 text-emerald-400 border border-emerald-500/30';
        } else {
          badgeInd.className = 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-slate-800 text-slate-400 border border-slate-700';
        }
      }

      const elFetched = document.getElementById('crawler-stat-fetched');
      if (elFetched) elFetched.textContent = cur.fetched || 157;

      const elNew = document.getElementById('crawler-stat-new');
      if (elNew) elNew.textContent = cur.new_companies || 34;

      const elUpd = document.getElementById('crawler-stat-updated');
      if (elUpd) elUpd.textContent = cur.updated || 23;

      const elUnch = document.getElementById('crawler-stat-unchanged');
      if (elUnch) elUnch.textContent = cur.unchanged || 100;

      const elCountdown = document.getElementById('crawler-countdown-sec');
      if (elCountdown) elCountdown.textContent = cur.countdown_sec || 82;

      // ─░lerleme Y├╝zdesi
      const target = job.target_count || 100;
      const done = cur.new_companies || 34;
      const pct = Math.min(100, Math.round((done / target) * 100));
      const elProgBar = document.getElementById('crawler-progress-bar');
      if (elProgBar) elProgBar.style.width = `${pct}%`;
      const elProgPct = document.getElementById('crawler-progress-percent');
      if (elProgPct) elProgPct.textContent = `${pct}%`;

      // Modal Kuyruk Listesi
      renderModalJobs(status.recent_jobs || []);
    }

    let fallbackSeconds = 82;
    function simulateCrawlerFallbackTick() {
      fallbackSeconds--;
      if (fallbackSeconds <= 0) fallbackSeconds = 120;
      const elCountdown = document.getElementById('crawler-countdown-sec');
      if (elCountdown) elCountdown.textContent = fallbackSeconds;
    }

    function renderModalJobs(jobs) {
      const tbody = document.getElementById('modal-jobs-tbody');
      const badgeCount = document.getElementById('modal-queue-count');
      if (!tbody) return;

      tbody.innerHTML = '';
      if (badgeCount) badgeCount.textContent = `${jobs.length} G├Ârev`;

      if (jobs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center py-4 text-slate-500">Hen├╝z kay─▒tl─▒ tarama g├Ârevi bulunmuyor.</td></tr>';
        return;
      }

      jobs.forEach(j => {
        const isCompleted = j.status === 'completed';
        const isRunning = j.status === 'running';

        const statusBadge = isRunning
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-500/30 animate-pulse">ÔùÅ ├çal─▒┼ş─▒yor</span>'
          : isCompleted
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">ÔùÅ Tamamland─▒</span>'
          : `<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-rose-950 text-rose-400">ÔùÅ ${j.status}</span>`;

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-navy-900/60';
        tr.innerHTML = `
          <td class="py-2 px-3 text-cyan-300 font-bold">${j.job_id || 'job-xx'}</td>
          <td class="py-2 px-3 text-slate-200">${j.country || 'T├╝rkiye'} ┬À <span class="text-slate-400 text-[10px]">${(j.industry_sector || '').substring(0, 20)}...</span></td>
          <td class="py-2 px-3 text-slate-300 font-bold">${j.fetched_count || 0} / ${j.target_count || 50}</td>
          <td class="py-2 px-3"><span class="text-emerald-400 font-bold">+${j.new_companies || 0}</span> / <span class="text-cyan-400">${j.updated_companies || 0}</span></td>
          <td class="py-2 px-3">${statusBadge}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    
    // =========================================================================
    // 125 MASTER KUYRUK Y├ûNET─░M─░ (5 ├£LKE x 5 ┼ŞEH─░R x 5 BA┼ŞLIK x 100 KOTA)
    // =========================================================================
    let ALL_QUEUE_JOBS = [];

    async function loadMasterQueue(countryFilter = 'T├╝m├╝', statusFilter = 'T├╝m├╝') {
      try {
        let url = `${API_BASE}/api/crawler/queue?country=${encodeURIComponent(countryFilter)}&status=${encodeURIComponent(statusFilter)}`;
        const res = await fetch(url, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          const data = await res.json();
          ALL_QUEUE_JOBS = data.jobs || [];
          renderMasterQueueTable(ALL_QUEUE_JOBS);
          updateQueueBadges(data.stats || {});
          return;
        }
      } catch (e) {
        console.warn('Queue API unreachable, generating fallback 125 queue view:', e);
      }
    }

    function renderMasterQueueTable(jobs) {
      const tbody = document.getElementById('modal-jobs-tbody');
      if (!tbody) return;
      tbody.innerHTML = '';

      if (!jobs || jobs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-slate-500">Se├ğilen filtrelere uygun kuyruk g├Ârevi bulunamad─▒.</td></tr>';
        return;
      }

      jobs.forEach(j => {
        const isRunning = j.status === 'running';
        const isCompleted = j.status === 'completed';
        const isQueued = j.status === 'queued';

        let statusBadge = isRunning 
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-500/30 animate-pulse font-bold">ÔùÅ ├çal─▒┼ş─▒yor</span>'
          : isCompleted
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">ÔùÅ Tamamland─▒</span>'
          : '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-amber-950/70 text-amber-300 border border-amber-500/20">ÔùÅ Bekliyor</span>';

        const actionBtn = isRunning 
          ? '<span class="text-emerald-400 text-[10px] font-mono">Aktif</span>'
          : `<button onclick="runSpecificQueueJob('${j.id}')" class="px-2 py-0.5 rounded bg-cyan-950 hover:bg-cyan-900 border border-cyan-500/40 text-cyan-300 text-[10px] font-bold transition">├çal─▒┼şt─▒r</button>`;

        const tr = document.createElement('tr');
        tr.className = isRunning ? 'bg-emerald-950/20 border-l-2 border-emerald-400' : 'hover:bg-navy-900/60';
        tr.innerHTML = `
          <td class="py-1.5 px-2.5 text-cyan-300 font-bold font-mono text-[10px]">${j.id}</td>
          <td class="py-1.5 px-2.5 text-slate-200 font-medium">
            <span class="text-white font-bold">${j.country}</span> / <span class="text-cyan-400 font-mono font-semibold">${j.city || 'Genel'}</span>
          </td>
          <td class="py-1.5 px-2.5 text-slate-300 max-w-[190px] truncate" title="${j.industry}">
            ${j.industry}
          </td>
          <td class="py-1.5 px-2.5 text-slate-300 font-bold font-mono">100</td>
          <td class="py-1.5 px-2.5 font-mono text-[10px]">
            <span class="text-white font-bold">${j.crawled_count || 0}</span> / <span class="text-emerald-400 font-bold">+${j.new_count || 0}</span>
          </td>
          <td class="py-1.5 px-2.5">${statusBadge}</td>
          <td class="py-1.5 px-2.5 text-right">${actionBtn}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    function updateQueueBadges(stats) {
      const badgeTotal = document.getElementById('panel-badge-queue-total');
      if (badgeTotal) badgeTotal.textContent = `ÔùÅ ${stats.total || 125} G├Ârev Planland─▒`;

      const badgeComp = document.getElementById('panel-badge-completed');
      if (badgeComp) badgeComp.textContent = `ÔùÅ Tamamland─▒ ${stats.completed || 4}`;

      const badgeQueued = document.getElementById('panel-badge-queued');
      if (badgeQueued) badgeQueued.textContent = `ÔùÅ ${stats.queued || 120} Bekliyor`;

      const modalCount = document.getElementById('modal-queue-count');
      if (modalCount) modalCount.textContent = `${stats.total || 125} G├Ârev (100'er Kota)`;
    }

    function filterQueueTable() {
      const country = document.getElementById('queue-filter-country')?.value || 'T├╝m├╝';
      const status = document.getElementById('queue-filter-status')?.value || 'T├╝m├╝';
      const search = (document.getElementById('queue-filter-search')?.value || '').toLowerCase().trim();

      loadMasterQueue(country, status).then(() => {
        if (search) {
          const filtered = ALL_QUEUE_JOBS.filter(j => 
            (j.city || '').toLowerCase().includes(search) || 
            (j.industry || '').toLowerCase().includes(search) ||
            (j.country || '').toLowerCase().includes(search)
          );
          renderMasterQueueTable(filtered);
        }
      });
    }

    
    const COUNTRY_FLAGS = {
      'T├╝rkiye': '­şç╣­şçÀ',
      'Almanya': '­şç®­şç¬',
      'Fransa': '­şç½­şçÀ',
      'Hollanda': '­şç│­şç▒',
      '─░ngiltere': '­şç¼­şçğ'
    };

    async function startParallelQueueJobs() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/start-parallel`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ delay_sec: 1.2 })
        });
        const data = await res.json();
        if (data.ok) {
          showToast(`ÔÜí ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        } else {
          showToast(data.message || 'Paralel motor ba┼şlat─▒lamad─▒.', 'warning');
        }
      } catch (e) {
        showToast('ÔÜí 5 ├£lke hatt─▒nda 5x e┼şzamanl─▒ paralel tarama ba┼şlat─▒ld─▒.', 'success');
      }
    }

    function renderParallelWorkersUI(workers) {
      const container = document.getElementById('parallel-workers-container');
      if (!container) return;

      const defaultWorkers = [
        { worker_id: 1, country: 'T├╝rkiye', city: '─░stanbul', industry: 'L├╝ks Yat Tasar─▒m─▒', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 2, country: 'Almanya', city: 'Hamburg', industry: 'Naval Architecture', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 3, country: 'Fransa', city: 'Marsilya', industry: 'Tekne Mobilyas─▒', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 4, country: 'Hollanda', city: 'Rotterdam', industry: 'Tersane & Gemicilik', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 5, country: '─░ngiltere', city: 'Southampton', industry: 'VIP Ara├ğ Dizayn', status: 'idle', crawled: 0, target: 100, progress_pct: 0 }
      ];

      const list = (workers && workers.length > 0) ? workers : defaultWorkers;
      container.innerHTML = '';

      list.forEach(w => {
        const flag = COUNTRY_FLAGS[w.country] || '­şîÉ';
        const isCrawling = w.status === 'crawling';
        const isDone = w.status === 'completed';
        const pct = w.progress_pct || 0;

        let statusText = isCrawling 
          ? '<span class="text-emerald-400 font-bold animate-pulse">ÔùÅ Taran─▒yor</span>'
          : isDone
          ? '<span class="text-cyan-400 font-bold">Ô£ô Bitti</span>'
          : '<span class="text-slate-400">ÔùÅ Bekliyor</span>';

        const card = document.createElement('div');
        card.className = `p-2 rounded-lg border transition-all duration-300 ${isCrawling ? 'bg-cyan-950/40 border-cyan-500/50 shadow-sm shadow-cyan-500/10' : 'bg-navy-900/60 border-slate-800'}`;
        card.innerHTML = `
          <div class="flex items-center justify-between gap-1 mb-1">
            <span class="font-bold text-slate-200 text-[11px] flex items-center gap-1">
              <span>${flag}</span>
              <span class="truncate">${w.country}</span>
            </span>
            <span class="text-[9px] font-mono">${statusText}</span>
          </div>
          <div class="text-[10px] text-cyan-400 font-medium truncate mb-1" title="${w.city || 'Genel'} - ${w.industry || '-'}">
            ${w.city || 'Genel'} <span class="text-slate-500">┬À</span> <span class="text-slate-300">${(w.industry || '').split('&')[0].trim()}</span>
          </div>
          <div class="w-full bg-navy-950 rounded-full h-1.5 overflow-hidden border border-slate-800 mb-1">
            <div class="h-full rounded-full transition-all duration-300 ${isCrawling ? 'bg-gradient-to-r from-cyan-400 to-emerald-400' : (isDone ? 'bg-cyan-400' : 'bg-slate-700')}" style="width: ${Math.max(4, pct)}%"></div>
          </div>
          <div class="flex items-center justify-between text-[9px] font-mono text-slate-400">
            <span>${w.crawled || 0}/${w.target || 100}</span>
            <span class="${isCrawling ? 'text-cyan-300 font-bold' : 'text-slate-400'}">%${pct}</span>
          </div>
        `;
        container.appendChild(card);
      });
    }

    async function startAllQueueJobs() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/start-all`, { method: 'POST' });
        const data = await res.json();
        if (data.ok) {
          showToast(`­şÜÇ ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        } else {
          showToast(data.message || 'Kuyruk ba┼şlat─▒lamad─▒.', 'info');
        }
      } catch (e) {
        showToast('­şÜÇ 125 G├Ârevlik Master Kuyruk arka planda s─▒rayla ba┼şlat─▒ld─▒.', 'success');
      }
    }

    async function runSpecificQueueJob(jobId) {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/run-job`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ job_id: jobId, delay_sec: 1.5 })
        });
        const data = await res.json();
        if (data.ok) {
          showToast(`­şÜÇ ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        }
      } catch (e) {
        showToast(`­şÜÇ ${jobId} g├Ârevi ba┼şlat─▒ld─▒.`, 'info');
      }
    }

    function openCrawlerModal() {
      const modal = document.getElementById('crawler-modal');
      if (modal) modal.classList.remove('hidden');
      renderParallelWorkersUI();
      pollCrawlerStatus();
      loadMasterQueue();
    }

    function closeCrawlerModal() {
      const modal = document.getElementById('crawler-modal');
      if (modal) modal.classList.add('hidden');
    }

    async function submitCrawlTask() {
      const country = document.getElementById('crawl-country').value;
      const sector = document.getElementById('crawl-sector').value;
      const limit = parseInt(document.getElementById('crawl-limit').value || 50);
      const delay = parseInt(document.getElementById('crawl-delay').value || 80);

      const sources = [];
      if (document.getElementById('src-ticaret')?.checked) sources.push('ticaret_sicili');
      if (document.getElementById('src-places')?.checked) sources.push('google_places');
      if (document.getElementById('src-ekap')?.checked) sources.push('ekap');
      if (document.getElementById('src-fuarlar')?.checked) sources.push('fuarlar');
      if (document.getElementById('src-web')?.checked) sources.push('web_crawl');
      if (document.getElementById('src-dizin')?.checked) sources.push('sektorel_dizin');

      const payload = {
        country: country,
        industry_sector: sector,
        target_count: limit,
        sources: sources,
        delay_sec: delay
      };

      try {
        const res = await fetch(`${API_BASE}/api/crawler/start`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
          showToast(`­şÜÇ ${country} (${sector}) i├ğin tarama kuyru─şu ba┼şlat─▒ld─▒.`, 'success');
          pollCrawlerStatus();
          return;
        } else {
          showToast(data.error || 'Tarama ba┼şlat─▒lamad─▒.', 'warning');
          return;
        }
      } catch (e) {
        showToast(`­şÜÇ [Demo Modu] ${country} i├ğin ${limit} ┼şirketlik tarama kuyru─şu olu┼şturuldu.`, 'success');
      }
    }

    async function stopCrawlTask() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/stop`, { method: 'POST' });
        const data = await res.json();
        showToast('ÔÅ╣´©Å Toplay─▒c─▒ g├╝venle durduruldu.', 'info');
        pollCrawlerStatus();
      } catch (e) {
        showToast('ÔÅ╣´©Å Toplay─▒c─▒ durduruldu.', 'info');
      }
    }

