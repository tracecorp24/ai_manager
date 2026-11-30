    // =========================================================================
    // GLOBAL DURUM (STATE)
    // =========================================================================
    let COMPANIES = [];
    let SAVED_LISTS = [];
    let DEDUP_QUEUE = [];
    let EMAIL_LOGS = [];
    let CRM_DEALS = [];
    let selectedCompanyIds = new Set();
    let currentFilteredCompanies = [];
    let activeTab = 'panel';
    let isConnectedToBackend = false;

    // API adresi (LOOP5-16 düzeltmesi): panel HERHANGİ bir http origin'den
    // servis edilse bile kendi origin'ini kullanır (Cloudflare Pages uyumu).
    // Yalnızca file:// ile açılırsa (masaüstü önizleme) yerel sunucuya düşer.
    // DAVRANIŞ NOTU: canlı panel (127.0.0.1:8765) için sonuç değişmez — zaten same-origin'di.
    const API_BASE = window.location.protocol.startsWith('http')
      ? window.location.origin
      : 'http://127.0.0.1:8765';

    // =========================================================================
    // BA┼ŞLANGI├ç Y├£KLEMES─░ (HYBRID: REST API + LOCAL FALLBACK)
    // =========================================================================
    window.addEventListener('DOMContentLoaded', async () => {
      await loadAllData();
      switchTab('panel');
      applyFilters();
      renderLists();
      renderCRMDeals();
      renderDedupQueue();
      renderEmailLogs();
      loadSMTPSettings();
      loadMasterQueue();
    });

    async function loadAllData() {
      try {
        const dashRes = await fetch(`${API_BASE}/api/dashboard`, { signal: AbortSignal.timeout(2000) });
        if (dashRes.ok) {
          isConnectedToBackend = true;
          document.getElementById('backend-status-badge').classList.remove('hidden');

          const [compsRes, listsRes, dealsRes, queueRes, logsRes] = await Promise.all([
            fetch(`${API_BASE}/api/companies`),
            fetch(`${API_BASE}/api/lists`),
            fetch(`${API_BASE}/api/crm/deals`),
            fetch(`${API_BASE}/api/health/dedup-queue`),
            fetch(`${API_BASE}/api/email-logs`)
          ]);

          COMPANIES = await compsRes.json();
          SAVED_LISTS = await listsRes.json();
          CRM_DEALS = await dealsRes.json();
          DEDUP_QUEUE = await queueRes.json();
          EMAIL_LOGS = await logsRes.json();
          return;
        }
      } catch (e) {
        console.warn('Backend API ba─şlant─▒s─▒ sa─şlanamad─▒, yerel tohum verisi kullan─▒l─▒yor:', e);
      }

      // Fallback: Yerel demo verisi
      loadLocalSeedFallback();
    }

