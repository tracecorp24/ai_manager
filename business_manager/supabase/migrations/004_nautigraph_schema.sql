-- ============================================================================
-- NautiGraph TR — 004: Tam NautiGraph Şeması (PostgreSQL / Supabase)
-- ============================================================================
-- LOOP2-07 (ARCHITECT kartı): SQLite omurgası (business_manager/schema.sql)
-- ile Supabase tek gerçekliğe kavuşturuluyor. 001_initial.sql eski "AI Manager"
-- uygulamasının şemasıydı; NautiGraph tabloları burada tanımlanır.
--
-- REVIEWER hukuki gate'i Postgres tarafında da zorunludur:
--   contacts tablosuna source_evidence izi olmayan şirket için KAYIT EKLENEMEZ
--   (trg_contact_evidence_guard tetikleyicisi).

-- ----------------------------------------------------------------------------
-- 1. ANA ŞİRKET KİMLİK GRAFİĞİ (COMPANIES)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS companies (
    id TEXT PRIMARY KEY,
    vkn TEXT UNIQUE,
    mersis_no TEXT UNIQUE,
    legal_name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    domain TEXT UNIQUE,
    nace_code TEXT NOT NULL,
    nace_desc TEXT,
    country TEXT NOT NULL DEFAULT 'Türkiye',
    industry_sector TEXT DEFAULT 'Gemi İnşa & Yat Tasarım',
    province TEXT NOT NULL,
    district TEXT,
    employee_band TEXT,
    employee_est TEXT,
    trust_score REAL DEFAULT 0,
    icp_score REAL DEFAULT 0,
    score_icp REAL DEFAULT 0,
    score_freshness REAL DEFAULT 0,
    score_contact REAL DEFAULT 0,
    score_intent REAL DEFAULT 0,
    score_reachability REAL DEFAULT 0,
    icp_reason TEXT,
    tech_stack_json TEXT,
    status TEXT DEFAULT 'active',
    merged_into TEXT REFERENCES companies(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_verified_at TIMESTAMPTZ DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 2. DOĞRULANMIŞ İLETİŞİM KANALLARI (CONTACTS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS contacts (
    id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    type TEXT CHECK (type IN ('email', 'phone', 'mobile', 'address', 'linkedin', 'social')),
    value TEXT NOT NULL,
    role_title TEXT,
    is_verified INTEGER DEFAULT 0,
    verification_method TEXT,
    legal_basis TEXT DEFAULT 'KVKK_md5_2f_Tacir',
    consent_status TEXT DEFAULT 'pending',
    confidence REAL DEFAULT 0.90,
    last_checked_at TIMESTAMPTZ DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 3. KAYNAK İZİ & KANIT ARŞİVİ (SOURCE_EVIDENCE)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS source_evidence (
    id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    source_name TEXT NOT NULL,
    source_class TEXT CHECK (source_class IN ('A', 'B', 'C')),
    resolution_rule TEXT,
    raw_hash TEXT NOT NULL,
    raw_url TEXT,
    trust_weight REAL DEFAULT 80,
    fetched_at TIMESTAMPTZ DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 4. SATIN ALMA NİYETİ SİNYALLERİ (INTENT_SIGNALS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS intent_signals (
    id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    signal_type TEXT NOT NULL,
    label TEXT NOT NULL,
    detail TEXT,
    occurred_at TEXT NOT NULL,
    decay_weight REAL DEFAULT 1.0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 5. LİSTELER & ÜYELİKLER (SAVED_LISTS / LIST_MEMBERSHIPS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS saved_lists (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'Statik Liste',
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS list_memberships (
    list_id TEXT NOT NULL REFERENCES saved_lists(id) ON DELETE CASCADE,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (list_id, company_id)
);

-- ----------------------------------------------------------------------------
-- 6. MANUEL TEKİLLEŞTİRME KUYRUĞU (DEDUP_QUEUE)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dedup_queue (
    id TEXT PRIMARY KEY,
    similarity REAL NOT NULL,
    reason TEXT NOT NULL,
    left_name TEXT NOT NULL,
    left_source TEXT NOT NULL,
    left_address TEXT,
    left_company_id TEXT REFERENCES companies(id),
    right_name TEXT NOT NULL,
    right_source TEXT NOT NULL,
    right_address TEXT,
    right_company_id TEXT REFERENCES companies(id),
    status TEXT DEFAULT 'pending',
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 7. E-POSTA KAMPANYALARI & SEKANS MOTORU
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS email_campaigns (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    target_list_id TEXT REFERENCES saved_lists(id),
    status TEXT DEFAULT 'running',
    from_name TEXT NOT NULL DEFAULT 'NautiGraph Denizcilik',
    from_email TEXT NOT NULL DEFAULT 'outreach@nautigraph.marine',
    reply_to TEXT DEFAULT 'iletisim@nautigraph.marine',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sequence_steps (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL REFERENCES email_campaigns(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    delay_days INTEGER DEFAULT 0,
    subject_template TEXT NOT NULL,
    body_template TEXT NOT NULL
);

-- ----------------------------------------------------------------------------
-- 8. GÖNDERİM LOGLARI (EMAIL_LOGS — İYS & ROKS uyumlu)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS email_logs (
    id TEXT PRIMARY KEY,
    campaign_id TEXT REFERENCES email_campaigns(id),
    step_id TEXT REFERENCES sequence_steps(id),
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    contact_id TEXT REFERENCES contacts(id),
    recipient_email TEXT NOT NULL,
    recipient_name TEXT,
    rendered_subject TEXT NOT NULL,
    rendered_body TEXT NOT NULL,
    status TEXT DEFAULT 'sent',
    smtp_response TEXT DEFAULT 'SMTP 250 OK: Message accepted for delivery',
    sent_at TIMESTAMPTZ DEFAULT NOW(),
    opened_at TIMESTAMPTZ,
    replied_at TIMESTAMPTZ,
    opt_out_at TIMESTAMPTZ,
    error_message TEXT
);

-- ----------------------------------------------------------------------------
-- 9. CRM SATIŞ BORU HATTI (CRM_DEALS / INTERACTIONS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crm_deals (
    id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'Yeni',
    value_amount REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'EUR',
    assigned_to TEXT DEFAULT 'Emin A.',
    proposal_scope TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interactions (
    id BIGSERIAL PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    note TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 10. SİSTEM AYARLARI (SYSTEM_SETTINGS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS system_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- ----------------------------------------------------------------------------
-- 11. TOPLAYICI KUYRUK (CRAWLER_JOBS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crawler_jobs (
    id TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    city TEXT DEFAULT 'Genel',
    industry TEXT NOT NULL,
    sources_json TEXT NOT NULL,
    status TEXT DEFAULT 'completed',
    target_count INTEGER DEFAULT 20,
    crawled_count INTEGER DEFAULT 0,
    new_count INTEGER DEFAULT 0,
    updated_count INTEGER DEFAULT 0,
    unchanged_count INTEGER DEFAULT 0,
    source_breakdown_json TEXT DEFAULT '{}',
    message TEXT,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- ----------------------------------------------------------------------------
-- İNDEKSLER
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_comp_vkn ON companies(vkn);
CREATE INDEX IF NOT EXISTS idx_comp_domain ON companies(domain);
CREATE INDEX IF NOT EXISTS idx_comp_icp ON companies(icp_score);
CREATE INDEX IF NOT EXISTS idx_comp_country ON companies(country);
CREATE INDEX IF NOT EXISTS idx_comp_province ON companies(province);
CREATE INDEX IF NOT EXISTS idx_comp_nace ON companies(nace_code);
CREATE INDEX IF NOT EXISTS idx_contacts_comp ON contacts(company_id);
CREATE INDEX IF NOT EXISTS idx_evidence_comp ON source_evidence(company_id);
CREATE INDEX IF NOT EXISTS idx_signals_comp ON intent_signals(company_id);
CREATE INDEX IF NOT EXISTS idx_deals_comp ON crm_deals(company_id);
CREATE INDEX IF NOT EXISTS idx_deals_stage ON crm_deals(stage);
CREATE INDEX IF NOT EXISTS idx_email_logs_status ON email_logs(status);
CREATE INDEX IF NOT EXISTS idx_email_logs_comp ON email_logs(company_id);
CREATE INDEX IF NOT EXISTS idx_crawler_status ON crawler_jobs(status);

-- ----------------------------------------------------------------------------
-- UPDATED_AT TETİKLEYİCİLERİ
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_companies_updated_at ON companies;
CREATE TRIGGER trg_companies_updated_at
    BEFORE UPDATE ON companies
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS trg_crm_deals_updated_at ON crm_deals;
CREATE TRIGGER trg_crm_deals_updated_at
    BEFORE UPDATE ON crm_deals
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ----------------------------------------------------------------------------
-- REVIEWER HUKUKİ GATE: CONTACTS ← SOURCE_EVIDENCE ZORUNLULUĞU
-- KVKK denetlenebilirliği: her kontak kaydının arkasında bir kanıt izi olmalı.
-- Not: canlı SQLite tarafında bu kural uygulama seviyesinde (save_crawled_record
-- ValueError guard) zorunludur; burada da veritabanı seviyesinde garantilenir.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION enforce_contact_has_evidence()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM source_evidence WHERE company_id = NEW.company_id
    ) THEN
        RAISE EXCEPTION
            'KVKK gate: source_evidence izi olmayan sirkete contact eklenemez (company_id=%)',
            NEW.company_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_contact_evidence_guard ON contacts;
CREATE TRIGGER trg_contact_evidence_guard
    BEFORE INSERT ON contacts
    FOR EACH ROW
    EXECUTE FUNCTION enforce_contact_has_evidence();

-- ----------------------------------------------------------------------------
-- ROW LEVEL SECURITY ( authenticated rolleri tam erişim; 001 desenine uyumlu )
-- ----------------------------------------------------------------------------
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE source_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE intent_signals ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_lists ENABLE ROW LEVEL SECURITY;
ALTER TABLE list_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE dedup_queue ENABLE ROW LEVEL SECURITY;
ALTER TABLE email_campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE sequence_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE email_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_deals ENABLE ROW LEVEL SECURITY;
ALTER TABLE interactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE crawler_jobs ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE
    t TEXT;
    tables TEXT[] := ARRAY[
        'companies', 'contacts', 'source_evidence', 'intent_signals',
        'saved_lists', 'list_memberships', 'dedup_queue', 'email_campaigns',
        'sequence_steps', 'email_logs', 'crm_deals', 'interactions',
        'system_settings', 'crawler_jobs'
    ];
BEGIN
    FOREACH t IN ARRAY tables LOOP
        EXECUTE format(
            'CREATE POLICY auth_all_%I ON %I FOR ALL TO authenticated USING (true) WITH CHECK (true)',
            t, t
        );
    END LOOP;
END;
$$;
