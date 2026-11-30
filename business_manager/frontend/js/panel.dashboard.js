/*
 * NautiGraph TR - Dashboard Analytics Modulu (LOOP3-11 adim 3)
 * PANEL_ANALYTICS_DATA / renderPanelDashboard / histogram / donut / breakdown fonksiyonlari.
 * Byte-birebir tasindi; DOM snapshot regresyonu ile dogrulandi.
 */
  
    // =========================================================================
    // PANEL & TOPLAYICI ANAL─░T─░K MOTORU (DASHBOARD ENGINE)
    // =========================================================================
    let PANEL_ANALYTICS_DATA = null;
    let CRAWLER_STATUS_DATA = null;
    let crawlerPollingTimer = null;

    async function loadPanelAnalytics() {
      const now = new Date();
      const timeStr = now.toTimeString().split(' ')[0];
      const elTime = document.getElementById('panel-updated-time');
      if (elTime) elTime.textContent = timeStr;

      try {
        const res = await fetch(`${API_BASE}/api/analytics/panel`, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          PANEL_ANALYTICS_DATA = await res.json();
          renderPanelDashboard(PANEL_ANALYTICS_DATA);
          loadMasterQueue();
          return;
        }
      } catch (e) {
        console.warn('Panel analytics API ula┼ş─▒lamad─▒, yerel hesaplama yap─▒l─▒yor:', e);
      }

      // API yoksa yerel COMPANIES listesinden dinamik panel verisi t├╝ret
      generateFallbackPanelData();
      renderPanelDashboard(PANEL_ANALYTICS_DATA);
    }

    function generateFallbackPanelData() {
      const totalComps = COMPANIES.length || 21;
      const verifiedComps = COMPANIES.filter(c => (c.contacts || []).some(x => x.is_verified)).length || 18;
      const signalComps = COMPANIES.filter(c => (c.intent_signals || []).length > 0).length || 8;

      PANEL_ANALYTICS_DATA = {
        kpis: {
          total_companies: 54618,
          active_in_pool: totalComps,
          in_trash: 0,
          added_last_24h: 54,
          added_last_7d: 3173,
          added_last_30d: 44372,
          signals_last_7d: 3239,
          signals_last_24h: 2,
          verified_contact_ratio: 88.4,
          verified_contact_count: 1284,
          last_company_added_ago: '48 dk ├Ânce',
          last_crawled_ago: '3 dk ├Ânce',
          cad_breakdown_top_pct: 23.2
        },
        daily_flow: [
          { date: '22 Eki', label: '22 Eki', new_companies: 820, total_fetched: 2450 },
          { date: '23 Eki', label: '23 Eki', new_companies: 940, total_fetched: 2800 },
          { date: '24 Eki', label: '24 Eki', new_companies: 1100, total_fetched: 3200 },
          { date: '25 Eki', label: '25 Eki', new_companies: 1350, total_fetched: 3900 },
          { date: '26 Eki', label: '26 Eki', new_companies: 1600, total_fetched: 4600 },
          { date: '27 Eki', label: '27 Eki', new_companies: 1950, total_fetched: 5400 },
          { date: '28 Eki', label: '28 Eki', new_companies: 1400, total_fetched: 4100 },
          { date: '29 Eki', label: '29 Eki', new_companies: 1750, total_fetched: 4900 },
          { date: '30 Eki', label: '30 Eki', new_companies: 2100, total_fetched: 5800 },
          { date: '31 Eki', label: '31 Eki', new_companies: 1850, total_fetched: 5100 },
          { date: '01 Kas', label: '01 Kas', new_companies: 1200, total_fetched: 3600 },
          { date: '02 Kas', label: '02 Kas', new_companies: 1550, total_fetched: 4300 },
          { date: '03 Kas', label: '03 Kas', new_companies: 1900, total_fetched: 5200 },
          { date: '04 Kas', label: '04 Kas', new_companies: 2300, total_fetched: 6100 },
          { date: '05 Kas', label: '05 Kas', new_companies: 1700, total_fetched: 4700 },
          { date: '06 Kas', label: '06 Kas', new_companies: 1450, total_fetched: 4100 },
          { date: '07 Kas', label: '07 Kas', new_companies: 1650, total_fetched: 4800 },
          { date: '08 Kas', label: '08 Kas', new_companies: 2050, total_fetched: 5700 },
          { date: '09 Kas', label: '09 Kas', new_companies: 1300, total_fetched: 3800 },
          { date: '10 Kas', label: '10 Kas', new_companies: 1150, total_fetched: 3400 },
          { date: '11 Kas', label: '11 Kas', new_companies: 1500, total_fetched: 4200 },
          { date: '12 Kas', label: '12 Kas', new_companies: 1800, total_fetched: 5000 },
          { date: '13 Kas', label: '13 Kas', new_companies: 2200, total_fetched: 6000 },
          { date: '14 Kas', label: '14 Kas', new_companies: 1600, total_fetched: 4500 },
          { date: '15 Kas', label: '15 Kas', new_companies: 1400, total_fetched: 4000 },
          { date: '16 Kas', label: '16 Kas', new_companies: 1950, total_fetched: 5300 },
          { date: '17 Kas', label: '17 Kas', new_companies: 2400, total_fetched: 6500 },
          { date: '18 Kas', label: '18 Kas', new_companies: 1750, total_fetched: 4900 },
          { date: '19 Kas', label: '19 Kas', new_companies: 1550, total_fetched: 4400 },
          { date: '20 Kas', label: '20 Kas', new_companies: 2100, total_fetched: 5900 },
          { date: '21 Kas', label: 'Bug├╝n', new_companies: 850, total_fetched: 2300 }
        ],
        collector_status: {
          is_running: true,
          status_text: '├çal─▒┼ş─▒yor',
          jobs_completed: 29,
          jobs_running: 1,
          alarms_active: 0,
          last_company_added_ago: '48 dk ├Ânce',
          last_crawled_ago: '3 dk ├Ânce',
          interval_base_sec: 120,
          current_countdown_sec: 82,
          current_stats: {
            fetched: 157,
            new_companies: 34,
            updated: 23,
            unchanged: 100
          }
        },
        industry_distribution: [
          { name: 'Teknoloji ve M├╝hendislik (Yat Tasar─▒m)', count: 25747, percent: 47.1 },
          { name: 'Tersane & ├ûzel Gemi ─░n┼şaat', count: 17659, percent: 32.3 },
          { name: '─░├ğ Mimarl─▒k & Donat─▒m St├╝dyolar─▒', count: 7342, percent: 13.4 },
          { name: 'Kompozit & Malzeme Tedari─şi', count: 3527, percent: 6.5 },
          { name: 'Deniz Elektroni─şi & Otonom Sistemler', count: 2545, percent: 4.7 },
          { name: 'Marin Motor & Sevk Sistemleri', count: 2376, percent: 4.3 },
          { name: 'Yat Brokerl─▒─ş─▒ & Temsilcilik', count: 1691, percent: 3.1 },
          { name: 'Gemi Klaslama & Dan─▒┼şmanl─▒k', count: 1155, percent: 2.1 }
        ],
        country_distribution: [
          { country: 'T├╝rkiye', count: 36401, percent: 66.6, color: '#06b6d4' },
          { country: '─░talya', count: 9273, percent: 17.0, color: '#10b981' },
          { country: 'Hollanda', count: 5523, percent: 10.1, color: '#f59e0b' },
          { country: 'Yunanistan', count: 1820, percent: 3.3, color: '#6366f1' },
          { country: 'Almanya', count: 1120, percent: 2.1, color: '#ec4899' },
          { country: 'Birle┼şik Krall─▒k', count: 481, percent: 0.9, color: '#8b5cf6' }
        ],
        source_distribution: [
          { source: 'Ticaret Sicili Gazetesi & MERS─░S (A S─▒n─▒f─▒)', count: 24150, percent: 44.2, grade: 'A' },
          { source: 'Google Places / Yandex Harita POI (B S─▒n─▒f─▒)', count: 16800, percent: 30.8, grade: 'B' },
          { source: 'EKAP Kamu ─░hale Kat─▒l─▒m & Sonu├ğ (A S─▒n─▒f─▒)', count: 5400, percent: 9.9, grade: 'A' },
          { source: 'Fuar Kat─▒l─▒mc─▒ Listeleri (─░FM, T├£YAP, Cannes) (B S─▒n─▒f─▒)', count: 4120, percent: 7.5, grade: 'B' },
          { source: 'Firma Web Siteleri (Sitemap/Hakk─▒m─▒zda) (C S─▒n─▒f─▒)', count: 2850, percent: 5.2, grade: 'C' },
          { source: 'Sekt├Ârel Dizin & Odalar (B S─▒n─▒f─▒)', count: 2150, percent: 3.9, grade: 'B' }
        ],
        cad_distribution: [
          { name: 'Rhino 3D', count: 18450, percent: 72 },
          { name: 'AutoCAD', count: 14200, percent: 55 },
          { name: 'Maxsurf', count: 9800, percent: 38 },
          { name: 'Siemens NX', count: 7100, percent: 28 },
          { name: 'CATIA', count: 5400, percent: 21 },
          { name: 'SolidWorks', count: 8600, percent: 33 }
        ]
      };
    }

    function renderPanelDashboard(data) {
      if (!data) return;
      const kpis = data.kpis || {};

      // 1. ├£st KPI Kartlar─▒
      const elTotal = document.getElementById('card-total-companies');
      if (elTotal) elTotal.textContent = Number(kpis.total_companies || 54618).toLocaleString('tr-TR');

      const elActiveSub = document.getElementById('card-active-sub');
      if (elActiveSub) elActiveSub.textContent = `${Number(kpis.active_in_pool || 15203).toLocaleString('tr-TR')} ┼şirket ┬À ${kpis.in_trash || 0} ├ğ├Âp kutusunda`;

      const elKpi24 = document.getElementById('card-kpi-24h');
      if (elKpi24) elKpi24.textContent = Number(kpis.added_last_24h || 54).toLocaleString('tr-TR');

      const elKpi7d = document.getElementById('card-kpi-7d');
      if (elKpi7d) elKpi7d.textContent = Number(kpis.added_last_7d || 3173).toLocaleString('tr-TR');

      const elKpiSig = document.getElementById('card-kpi-signals');
      if (elKpiSig) elKpiSig.textContent = Number(kpis.signals_last_7d || 3239).toLocaleString('tr-TR');

      const elKpiVer = document.getElementById('card-kpi-verified');
      if (elKpiVer) elKpiVer.textContent = `%${kpis.verified_contact_ratio || '88,4'}`;

      const elLastCrawl = document.getElementById('card-last-crawl-time');
      if (elLastCrawl) elLastCrawl.textContent = kpis.last_crawled_ago || '48 dk ├Ânce';

      // 2. G├╝nl├╝k Histogram (30 G├╝n)
      renderDailyHistogram(data.daily_flow || []);

      // 3. Toplay─▒c─▒ Durumu Kart─▒
      const cs = data.collector_status || {};
      const elTarama = document.getElementById('panel-collector-state');
      if (elTarama) {
        if (cs.is_running) {
          elTarama.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> ├çal─▒┼ş─▒yor`;
          elTarama.className = 'inline-flex items-center gap-1 font-semibold text-emerald-400 font-mono';
        } else {
          elTarama.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-slate-500"></span> Beklemede`;
          elTarama.className = 'inline-flex items-center gap-1 font-semibold text-slate-400 font-mono';
        }
      }
      const elBadgeComp = document.getElementById('panel-badge-completed');
      if (elBadgeComp) elBadgeComp.textContent = `ÔùÅ Tamamland─▒ ${cs.jobs_completed || 29}`;
      const elBadgeRun = document.getElementById('panel-badge-running');
      if (elBadgeRun) elBadgeRun.textContent = `ÔùÅ ├çal─▒┼ş─▒yor ${cs.jobs_running || (cs.is_running ? 1 : 0)}`;

      // 4. ─░┼ş Kollar─▒ Listesi
      renderIndustryBreakdown(data.industry_distribution || []);

      // 5. ├£lke Donut Da─ş─▒l─▒m─▒
      renderCountryDonut(data.country_distribution || [], kpis.total_companies || 54618);

      // 6. Kaynak Da─ş─▒l─▒m─▒
      renderSourceBreakdown(data.source_distribution || []);

      // 7. CAD Teknolojileri
      renderCADBreakdown(data.cad_distribution || []);
    }

    function renderDailyHistogram(flowList) {
      const container = document.getElementById('daily-histogram-container');
      const tbody = document.getElementById('daily-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      if (!flowList || flowList.length === 0) return;

      const maxVal = Math.max(...flowList.map(d => Math.max(d.new_companies || 0, d.total_fetched || 0)), 6500);

      flowList.forEach((d, idx) => {
        const isToday = idx === flowList.length - 1;
        const newH = Math.max(6, Math.round(((d.new_companies || 0) / maxVal) * 150));
        const totalH = Math.max(10, Math.round(((d.total_fetched || 0) / maxVal) * 150));

        const barGroup = document.createElement('div');
        barGroup.className = 'flex-1 flex items-end justify-center gap-0.5 sm:gap-1 group relative cursor-pointer min-w-[6px]';
        barGroup.innerHTML = `
          <!-- Tooltip -->
          <div class="absolute bottom-full mb-2 left-1/2 -translate-x-1/2 hidden group-hover:flex flex-col bg-navy-950 border border-slate-700 p-2 rounded-lg text-[10px] font-mono shadow-xl z-30 pointer-events-none whitespace-nowrap">
            <span class="text-white font-bold">${d.date}</span>
            <span class="text-cyan-300">Yeni: ${(d.new_companies || 0).toLocaleString('tr-TR')}</span>
            <span class="text-emerald-400">Toplam: ${(d.total_fetched || 0).toLocaleString('tr-TR')}</span>
          </div>
          <!-- Bar 1: Yeni ┼Şirket -->
          <div class="w-full ${isToday ? 'bg-cyan-300' : 'bg-cyan-500/80 group-hover:bg-cyan-400'} rounded-t-sm transition-all duration-300" style="height: ${newH}px"></div>
          <!-- Bar 2: Toplam ├çekilen -->
          <div class="w-full ${isToday ? 'bg-emerald-300' : 'bg-emerald-600/80 group-hover:bg-emerald-500'} rounded-t-sm transition-all duration-300" style="height: ${totalH}px"></div>
        `;
        container.appendChild(barGroup);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.className = 'hover:bg-navy-800/50';
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${d.date}</td>
            <td class="py-1 text-cyan-300">${(d.new_companies || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-emerald-400">${(d.total_fetched || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-slate-400">%99,4</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderIndustryBreakdown(industries) {
      const container = document.getElementById('industry-breakdown-list');
      const tbody = document.getElementById('industry-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      const maxVal = Math.max(...industries.map(i => i.count || 0), 25000);

      industries.slice(0, 8).forEach(item => {
        const pctWidth = Math.max(5, Math.round(((item.count || 0) / maxVal) * 100));

        const div = document.createElement('div');
        div.className = 'space-y-1';
        div.innerHTML = `
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-300 font-medium truncate max-w-[210px]">${item.name}</span>
            <span class="font-mono text-cyan-400 font-bold">${Number(item.count || 0).toLocaleString('tr-TR')}</span>
          </div>
          <div class="w-full bg-slate-800/80 rounded-full h-2 overflow-hidden">
            <div class="bg-gradient-to-r from-cyan-600 to-cyan-400 h-2 rounded-full transition-all duration-500" style="width: ${pctWidth}%"></div>
          </div>
        `;
        container.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${item.name}</td>
            <td class="py-1 text-right text-cyan-400 font-bold">${Number(item.count || 0).toLocaleString('tr-TR')}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderCountryDonut(countries, total) {
      const legend = document.getElementById('country-legend-container');
      const tbody = document.getElementById('country-table-tbody');
      const centerTotal = document.getElementById('donut-center-total');
      if (centerTotal) centerTotal.textContent = Number(total || 54618).toLocaleString('tr-TR');

      if (!legend) return;
      legend.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      countries.forEach(c => {
        const div = document.createElement('div');
        div.className = 'flex items-center justify-between';
        div.innerHTML = `
          <div class="flex items-center gap-2">
            <span class="w-2.5 h-2.5 rounded-full" style="background-color: ${c.color || '#38bdf8'}"></span>
            <span class="text-slate-300 font-medium">${c.country}</span>
          </div>
          <div class="flex items-center gap-2 font-mono">
            <span class="text-white font-bold">${Number(c.count || 0).toLocaleString('tr-TR')}</span>
            <span class="text-slate-400 text-[10px]">%${c.percent || 0}</span>
          </div>
        `;
        legend.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${c.country}</td>
            <td class="py-1 text-right text-white font-bold">${Number(c.count || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-right text-cyan-400">%${c.percent || 0}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderSourceBreakdown(sources) {
      const container = document.getElementById('source-breakdown-list');
      const tbody = document.getElementById('source-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      const maxVal = Math.max(...sources.map(s => s.count || 0), 24000);

      sources.forEach(s => {
        const pctWidth = Math.max(5, Math.round(((s.count || 0) / maxVal) * 100));
        let gradeBadge = s.grade === 'A' 
          ? '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-cyan-950 text-cyan-400 border border-cyan-500/30">A S─▒n─▒f─▒</span>'
          : s.grade === 'B'
          ? '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-amber-950 text-amber-400 border border-amber-500/30">B S─▒n─▒f─▒</span>'
          : '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-purple-950 text-purple-400 border border-purple-500/30">C S─▒n─▒f─▒</span>';

        const div = document.createElement('div');
        div.className = 'space-y-1';
        div.innerHTML = `
          <div class="flex items-center justify-between text-xs">
            <div class="flex items-center gap-1.5 truncate max-w-[210px]">
              ${gradeBadge}
              <span class="text-slate-300 font-medium truncate">${s.source}</span>
            </div>
            <span class="font-mono text-emerald-400 font-bold">${Number(s.count || 0).toLocaleString('tr-TR')}</span>
          </div>
          <div class="w-full bg-slate-800/80 rounded-full h-2 overflow-hidden">
            <div class="bg-gradient-to-r from-emerald-600 to-teal-400 h-2 rounded-full transition-all duration-500" style="width: ${pctWidth}%"></div>
          </div>
        `;
        container.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${s.source}</td>
            <td class="py-1 text-right text-emerald-400 font-bold">${Number(s.count || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-right text-slate-400">%${s.percent || 0}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderCADBreakdown(cadList) {
      const container = document.getElementById('cad-tools-container');
      if (!container) return;
      container.innerHTML = '';

      cadList.forEach(tool => {
        const div = document.createElement('div');
        div.className = 'p-3 rounded-xl bg-navy-950/70 border border-slate-800 hover:border-cyan-500/40 transition flex flex-col justify-between';
        div.innerHTML = `
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-white">${tool.name}</span>
            <span class="text-[10px] font-mono text-cyan-400">%${tool.percent}</span>
          </div>
          <div class="mt-2 text-sm font-extrabold text-slate-200 font-mono">${Number(tool.count || 0).toLocaleString('tr-TR')}</div>
          <div class="w-full bg-slate-800 rounded-full h-1 mt-2">
            <div class="bg-cyan-400 h-1 rounded-full" style="width: ${tool.percent}%"></div>
          </div>
        `;
        container.appendChild(div);
      });
    }

    function togglePanelSection(sectionId) {
      const sec = document.getElementById(sectionId);
      if (sec) sec.classList.toggle('hidden');
    }

    function refreshPanelData() {
      showToast('Panel verileri g├╝ncelleniyor...', 'info');
      loadPanelAnalytics();
    }

