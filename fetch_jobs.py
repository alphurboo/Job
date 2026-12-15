<!DOCTYPE html>
<html lang="zh-HK">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <title>GTA Job Radar</title>
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <meta name="apple-mobile-web-app-title" content="JobRadar" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {
      background-color: #0b0f17;
      color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      padding-top: env(safe-area-inset-top, 12px);
      padding-bottom: calc(env(safe-area-inset-bottom, 20px) + 24px);
      -webkit-tap-highlight-color: transparent;
    }
    .card { background-color: #151d2a; border: 1px solid #243044; }
    .inner-box { background-color: #0b0f17; border: 1px solid #243044; }
    .no-scrollbar::-webkit-scrollbar { display: none; }
    .hl-badge {
      background: linear-gradient(135deg, rgba(250, 204, 21, 0.28), rgba(245, 158, 11, 0.35));
      color: #fde047;
      border: 1px solid rgba(250, 204, 21, 0.5);
      padding: 0 4px;
      border-radius: 4px;
      font-weight: 900;
    }
  </style>
</head>
<body class="px-3 max-w-2xl mx-auto">

  <!-- 頂部標題與備份/設定 -->
  <header class="flex justify-between items-center py-3 mb-2 border-b border-slate-800">
    <div>
      <h1 class="text-lg font-extrabold tracking-tight text-white flex items-center gap-2">
        🎯 GTA Job Radar <span class="text-[10px] bg-sky-500/20 text-sky-400 border border-sky-500/30 px-1.5 py-0.5 rounded font-mono">50km</span>
      </h1>
      <p id="lastUpdated" class="text-[11px] text-slate-400 font-mono mt-0.5">載入中...</p>
    </div>
    <div class="flex gap-1.5">
      <button onclick="toggleKeywordPanel()" class="px-2.5 py-1.5 text-xs bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 rounded-lg border border-amber-500/40 font-bold">
        ⚙️ 關鍵字
      </button>
      <button onclick="exportTrackingJSON()" class="px-2.5 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg border border-slate-700 font-semibold">
        📥 備份
      </button>
      <label class="px-2.5 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg border border-slate-700 font-semibold cursor-pointer">
        📤 匯入
        <input type="file" accept=".json" class="hidden" onchange="importTrackingJSON(event)" />
      </label>
    </div>
  </header>

  <!-- ⚙️ 可折疊：加減搜尋關鍵字 & GitHub 同步設定面板 -->
  <section id="keywordManagerPanel" class="hidden card rounded-2xl p-3.5 mb-3 border-amber-500/40">
    <div class="flex justify-between items-center mb-2">
      <span class="text-xs font-extrabold text-amber-300">🔍 監控關鍵字設定 (加減詞彙)</span>
      <button onclick="toggleKeywordPanel()" class="text-slate-400 hover:text-white text-sm px-1">✕</button>
    </div>

    <!-- 新增關鍵字輸入框 -->
    <div class="flex gap-1.5 mb-2.5">
      <input type="text" id="newKeywordInput" placeholder="輸入新 Keyword (例: Medical Device Sales)..."
             onkeydown="if(event.key==='Enter') addKeyword()"
             class="flex-1 px-2.5 py-1.5 inner-box rounded-lg text-xs text-white outline-none focus:border-amber-400" />
      <button onclick="addKeyword()" class="px-3 py-1.5 bg-amber-400 hover:bg-amber-300 text-black rounded-lg text-xs font-extrabold whitespace-nowrap">
        ＋ 新增
      </button>
    </div>

    <!-- 目前關鍵字標籤列表 -->
    <div id="manageKeywordTags" class="flex flex-wrap gap-1.5 mb-3"></div>

    <!-- GitHub 自動同步設定 (選填) -->
    <div class="pt-2.5 border-t border-slate-800 flex flex-col gap-2">
      <div class="flex justify-between items-center">
        <span class="text-[11px] text-slate-400">同步至 GitHub `keywords.json` (供自動爬蟲使用)：</span>
        <button onclick="copyKeywordsJSON()" class="text-[11px] text-sky-400 hover:underline font-bold">
          📋 複製 JSON
        </button>
      </div>
      <div class="flex gap-1.5">
        <input type="password" id="ghTokenInput" placeholder="貼上 GitHub Token (ghp_...) 可一鍵直接更新 Repo"
               class="flex-1 px-2.5 py-1.5 inner-box rounded-lg text-[11px] text-slate-200 outline-none" />
        <button onclick="syncKeywordsToGitHub()" class="px-3 py-1.5 bg-sky-500 hover:bg-sky-400 text-black rounded-lg text-xs font-extrabold whitespace-nowrap">
          ☁️ 同步更新
        </button>
      </div>
    </div>
  </section>

  <!-- 主導航 Tabs -->
  <nav class="grid grid-cols-2 gap-1.5 bg-slate-900 p-1 rounded-xl border border-slate-800 mb-3 text-xs font-bold">
    <button id="navInbox" onclick="switchView('inbox')" class="py-2 rounded-lg bg-sky-500 text-black transition">
      🆕 待處理新工 (<span id="inboxCount">0</span>)
    </button>
    <button id="navTracking" onclick="switchView('tracking')" class="py-2 rounded-lg text-slate-400 hover:text-white transition">
      📌 已報追蹤 (<span id="trackingCount">0</span>)
    </button>
  </nav>

  <!-- ================= VIEW 1: 待處理新工池 ================= -->
  <section id="viewInbox">
    <!-- 篩選列：優先精選 / 全部 / 各關鍵字 -->
    <div class="flex gap-1.5 overflow-x-auto no-scrollbar pb-2 mb-2" id="keywordFilterBar"></div>

    <div class="flex justify-between items-center mb-2.5 px-1 text-[11px] text-slate-400">
      <span>未處理保留 14 日 · 命中目標詞自動高亮</span>
      <label class="flex items-center gap-1.5 cursor-pointer select-none">
        <input type="checkbox" id="toggleIgnored" onchange="renderInbox()" class="rounded bg-slate-800 border-slate-600" />
        <span>顯示已放棄 (<span id="ignoredCount">0</span>)</span>
      </label>
    </div>

    <div id="inboxList" class="space-y-3"></div>
  </section>

  <!-- ================= VIEW 2: 已報追蹤總表 ================= -->
  <section id="viewTracking" class="hidden">
    <div class="grid grid-cols-4 gap-1.5 mb-2.5 text-center text-[11px] font-bold">
      <button onclick="setTrackFilter('ALL')" id="tf-ALL" class="p-2 rounded-xl bg-sky-500/20 border border-sky-500 text-sky-400">全部</button>
      <button onclick="setTrackFilter('Applied')" id="tf-Applied" class="p-2 rounded-xl card text-slate-300">已報 Applied</button>
      <button onclick="setTrackFilter('Interview')" id="tf-Interview" class="p-2 rounded-xl card text-amber-400">面試 Interview</button>
      <button onclick="setTrackFilter('Rejected')" id="tf-Rejected" class="p-2 rounded-xl card text-rose-400">落選 Rejected</button>
    </div>

    <div class="flex justify-between items-center mb-3 px-1">
      <span class="text-[11px] text-slate-400">永久保存，不受 14 日清理影響</span>
      <button onclick="batchClearTracking()" class="px-2.5 py-1 bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 rounded-lg text-[11px] font-bold">
        🗑️ 批次清除全部追蹤
      </button>
    </div>

    <div id="trackingList" class="space-y-3"></div>
  </section>

  <!-- 職位詳情 Modal -->
  <div id="jdModal" class="hidden fixed inset-0 bg-black/85 z-50 flex items-center justify-center p-4">
    <div class="card w-full max-w-lg rounded-2xl p-4 max-h-[85vh] flex flex-col">
      <div class="flex justify-between items-start gap-2 pb-3 border-b border-slate-800">
        <div>
          <h3 id="modalTitle" class="text-base font-extrabold text-white leading-snug"></h3>
          <p id="modalSub" class="text-xs text-sky-400 font-semibold mt-0.5"></p>
        </div>
        <button onclick="closeJDModal()" class="text-slate-400 hover:text-white text-xl px-1">✕</button>
      </div>
      <div id="modalBody" class="py-3 overflow-y-auto text-xs text-slate-300 leading-relaxed whitespace-pre-wrap font-sans flex-1"></div>
      <div class="pt-3 border-t border-slate-800 flex gap-2">
        <a id="modalLink" href="#" target="_blank" class="flex-1 py-2.5 bg-sky-500 text-black text-center rounded-xl text-xs font-extrabold">
          前往原招聘網站 ↗
        </a>
        <button onclick="closeJDModal()" class="px-4 py-2.5 bg-slate-800 text-slate-300 rounded-xl text-xs font-bold">
          關閉
        </button>
      </div>
    </div>
  </div>

  <!-- Toast 提示 -->
  <div id="toast" class="fixed bottom-6 left-1/2 -translate-x-1/2 bg-emerald-500 text-black font-extrabold text-xs px-4 py-2 rounded-full shadow-lg opacity-0 pointer-events-none transition-opacity duration-200 z-50 whitespace-nowrap"></div>

<script>
  const STORAGE_TRACKED_KEY = 'GTA_JOB_TRACKED_V1';
  const STORAGE_IGNORED_KEY = 'GTA_JOB_IGNORED_V1';
  const STORAGE_KEYWORDS_KEY = 'GTA_JOB_KEYWORDS_V1';
  const STORAGE_GH_TOKEN_KEY = 'GTA_JOB_GH_TOKEN_V1';

  const DEFAULT_KEYWORDS = [
    "Sales Manager",
    "HVAC Sales",
    "E-Commerce Operations",
    "Shopify Manager",
    "Pharmaceutical Sales Representative",
    "Medical Sales Representative",
    "Territory Manager Healthcare",
    "Bilingual Sales Mandarin Cantonese",
    "Key Account Manager"
  ];

  // 目標高亮正則表達式：涵蓋 HVAC / Sales Manager / E-Commerce / Pharm Rep / Mandarin / Cantonese
  const HIGHLIGHT_REGEX = /(hvac|sales\s*manager|e-?commerce|shopify|pharm(?:aceutical)?\s*(?:sales\s*)?rep(?:resentative)?|medical\s*(?:sales\s*)?rep(?:resentative)?|mandarin|cantonese|bilingual)/gi;

  let remoteJobs = [];
  let trackedJobs = JSON.parse(localStorage.getItem(STORAGE_TRACKED_KEY) || '{}');
  let ignoredIds = JSON.parse(localStorage.getItem(STORAGE_IGNORED_KEY) || '[]');
  let customKeywords = JSON.parse(localStorage.getItem(STORAGE_KEYWORDS_KEY) || 'null') || [...DEFAULT_KEYWORDS];

  let currentView = 'inbox';
  let selectedKeyword = 'ALL';
  let selectedTrackStatus = 'ALL';

  // 載入儲存的 GitHub Token
  const savedToken = localStorage.getItem(STORAGE_GH_TOKEN_KEY);
  if (savedToken) document.getElementById('ghTokenInput').value = savedToken;

  function showToast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg;
    t.classList.remove('opacity-0');
    setTimeout(() => t.classList.add('opacity-0'), 1800);
  }

  function saveLocalState() {
    localStorage.setItem(STORAGE_TRACKED_KEY, JSON.stringify(trackedJobs));
    localStorage.setItem(STORAGE_IGNORED_KEY, JSON.stringify(ignoredIds));
    updateCounts();
  }

  // --- Title 高亮與智能 CV 匹配提示 ---
  function escapeHtml(str) {
    return (str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function highlightTitle(title) {
    const safe = escapeHtml(title);
    return safe.replace(HIGHLIGHT_REGEX, '<span class="hl-badge">$1</span>');
  }

  function isPriorityMatch(job) {
    const text = `${job.title || ''} ${job.description || ''}`;
    HIGHLIGHT_REGEX.lastIndex = 0;
    return HIGHLIGHT_REGEX.test(text);
  }

  function suggestCVBadge(job) {
    const t = `${job.title || ''} ${job.keyword || ''}`.toLowerCase();
    if (/(pharm|medical|clinic|healthcare|biomedical|territory)/i.test(t)) {
      return { label: '📄 用 Pharm CV', cls: 'bg-purple-500/20 text-purple-300 border-purple-500/40' };
    }
    if (/(e-?commerce|shopify|marketplace|digital|merchandising|listing)/i.test(t)) {
      return { label: '📄 用 E-Com CV', cls: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40' };
    }
    if (/(hvac|sales\s*manager|account|bilingual|mandarin|cantonese|business\s*development)/i.test(t)) {
      return { label: '📄 用 Sales/雙語 CV', cls: 'bg-amber-500/20 text-amber-300 border-amber-500/40' };
    }
    return null;
  }

  // --- 關鍵字增刪管理面板 ---
  function toggleKeywordPanel() {
    const panel = document.getElementById('keywordManagerPanel');
    panel.classList.toggle('hidden');
    if (!panel.classList.contains('hidden')) renderManageKeywordTags();
  }

  function renderManageKeywordTags() {
    const container = document.getElementById('manageKeywordTags');
    container.innerHTML = customKeywords.map(kw => `
      <span class="inline-flex items-center bg-slate-800 border border-slate-700 rounded-lg overflow-hidden text-xs">
        <span class="px-2.5 py-1 text-slate-200 font-semibold">${escapeHtml(kw)}</span>
        <button onclick="removeKeyword('${kw.replace(/'/g, "\\'")}')" class="px-2 py-1 text-slate-400 hover:text-rose-400 hover:bg-slate-700 border-l border-slate-700 font-bold">
          ×
        </button>
      </span>
    `).join('');
  }

  function addKeyword() {
    const input = document.getElementById('newKeywordInput');
    const val = input.value.trim();
    if (!val) return;
    if (!customKeywords.some(k => k.toLowerCase() === val.toLowerCase())) {
      customKeywords.push(val);
      localStorage.setItem(STORAGE_KEYWORDS_KEY, JSON.stringify(customKeywords));
      renderManageKeywordTags();
      renderKeywordFilters();
      showToast(`✅ 已新增關鍵字：${val}`);
    } else {
      showToast('⚠️ 關鍵字已存在');
    }
    input.value = '';
  }

  function removeKeyword(kw) {
    customKeywords = customKeywords.filter(k => k !== kw);
    localStorage.setItem(STORAGE_KEYWORDS_KEY, JSON.stringify(customKeywords));
    renderManageKeywordTags();
    renderKeywordFilters();
    showToast(`🗑️ 已移除：${kw}`);
  }

  function buildKeywordsPayload() {
    return JSON.stringify({
      location: "Toronto, ON",
      radius_km: 50,
      hours_old: 24,
      results_per_keyword: 25,
      keywords: customKeywords
    }, null, 2);
  }

  function copyKeywordsJSON() {
    navigator.clipboard.writeText(buildKeywordsPayload()).then(() => {
      showToast('📋 已複製 keywords.json 內容');
    });
  }

  // 直接透過 GitHub API 更新 Repo 內的 keywords.json
  async function syncKeywordsToGitHub() {
    const token = document.getElementById('ghTokenInput').value.trim();
    if (!token) {
      copyKeywordsJSON();
      alert('未輸入 GitHub Token，已為你自動複製 JSON 內容，可直接貼上 GitHub 的 keywords.json 檔案。');
      return;
    }
    localStorage.setItem(STORAGE_GH_TOKEN_KEY, token);

    // 自動從當前 GitHub Pages 網址推斷 owner 與 repo 名稱
    const hostParts = window.location.hostname.split('.');
    const pathParts = window.location.pathname.split('/').filter(Boolean);
    const owner = hostParts[0];
    const repo = pathParts[0] || 'job-radar';
    const apiUrl = `https://api.github.com/repos/${owner}/${repo}/contents/keywords.json`;

    try {
      showToast('⏳ 正在同步至 GitHub...');
      // 1. 取得現有檔案 SHA
      const getRes = await fetch(apiUrl, {
        headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json' }
      });
      let sha = null;
      if (getRes.ok) {
        const fileInfo = await getRes.json();
        sha = fileInfo.sha;
      }

      // 2. PUT 更新 keywords.json
      const contentBase64 = btoa(unescape(encodeURIComponent(buildKeywordsPayload())));
      const putBody = {
        message: 'Update search keywords from Job Radar mobile UI',
        content: contentBase64
      };
      if (sha) putBody.sha = sha;

      const putRes = await fetch(apiUrl, {
        method: 'PUT',
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: 'application/vnd.github+json',
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(putBody)
      });

      if (putRes.ok) {
        showToast('🎉 已成功同步更新 GitHub keywords.json！');
      } else {
        const errData = await putRes.json();
        alert(`同步失敗 (${putRes.status}): ${errData.message || '請檢查 Token 權限 (需具備 repo 寫入權限)'}`);
      }
    } catch (e) {
      alert('網路錯誤，無法連線至 GitHub API');
    }
  }

  // --- 頁面視圖切換 ---
  function switchView(view) {
    currentView = view;
    document.getElementById('viewInbox').classList.toggle('hidden', view !== 'inbox');
    document.getElementById('viewTracking').classList.toggle('hidden', view !== 'tracking');

    const navInbox = document.getElementById('navInbox');
    const navTracking = document.getElementById('navTracking');
    if (view === 'inbox') {
      navInbox.className = 'py-2 rounded-lg bg-sky-500 text-black transition';
      navTracking.className = 'py-2 rounded-lg text-slate-400 hover:text-white transition';
      renderInbox();
    } else {
      navTracking.className = 'py-2 rounded-lg bg-sky-500 text-black transition';
      navInbox.className = 'py-2 rounded-lg text-slate-400 hover:text-white transition';
      renderTracking();
    }
  }

  function calcDaysLeft(fetchedAtStr) {
    if (!fetchedAtStr) return 14;
    const fetched = new Date(fetchedAtStr);
    const expire = new Date(fetched.getTime() + 14 * 24 * 60 * 60 * 1000);
    const diff = Math.ceil((expire - new Date()) / (1000 * 60 * 60 * 24));
    return Math.max(1, diff);
  }

  async function loadJobs() {
    try {
      const res = await fetch(`jobs.json?v=${Date.now()}`, { cache: 'no-store' });
      if (!res.ok) throw new Error('尚未有 jobs.json');
      const data = await res.json();
      remoteJobs = data.jobs || [];
      if (Array.isArray(data.keywords_used) && !localStorage.getItem(STORAGE_KEYWORDS_KEY)) {
        customKeywords = data.keywords_used;
      }
      document.getElementById('lastUpdated').textContent = `更新: ${data.updated_at || '--'} (新增 ${data.new_added || 0})`;
    } catch (e) {
      document.getElementById('lastUpdated').textContent = '等待 GitHub Action 首次抓取...';
      remoteJobs = [];
    }
    updateCounts();
    renderKeywordFilters();
    renderInbox();
    renderTracking();
  }

  function updateCounts() {
    const inboxJobs = remoteJobs.filter(j => !trackedJobs[j.id] && !ignoredIds.includes(j.id));
    document.getElementById('inboxCount').textContent = inboxJobs.length;
    document.getElementById('ignoredCount').textContent = remoteJobs.filter(j => ignoredIds.includes(j.id)).length;
    document.getElementById('trackingCount').textContent = Object.keys(trackedJobs).length;
  }

  function renderKeywordFilters() {
    const bar = document.getElementById('keywordFilterBar');
    const fetchedKws = remoteJobs.map(j => j.keyword).filter(Boolean);
    const allFilters = ['ALL', 'PRIORITY', ...new Set([...customKeywords, ...fetchedKws])];

    bar.innerHTML = allFilters.map(k => {
      const active = selectedKeyword === k;
      let label = k;
      if (k === 'ALL') label = '全部新工';
      if (k === 'PRIORITY') label = '⭐ 重點高亮職位';

      return `<button onclick="setKeywordFilter('${k.replace(/'/g, "\\'")}')" class="px-2.5 py-1 rounded-lg text-[11px] font-bold whitespace-nowrap border transition ${
        active ? 'bg-sky-500/20 border-sky-500 text-sky-400' : 'card text-slate-400'
      }">${escapeHtml(label)}</button>`;
    }).join('');
  }

  function setKeywordFilter(kw) {
    selectedKeyword = kw;
    renderKeywordFilters();
    renderInbox();
  }

  function markAsApplied(jobId) {
    const job = remoteJobs.find(j => j.id === jobId);
    if (!job) return;

    const todayStr = new Date().toISOString().split('T')[0];
    trackedJobs[jobId] = {
      ...JSON.parse(JSON.stringify(job)),
      status: 'Applied',
      applied_date: todayStr,
      note: ''
    };
    ignoredIds = ignoredIds.filter(id => id !== jobId);
    saveLocalState();
    renderInbox();
    showToast('✅ 已加入「已報追蹤」並永久保存');
  }

  function markAsIgnored(jobId) {
    if (!ignoredIds.includes(jobId)) ignoredIds.push(jobId);
    saveLocalState();
    renderInbox();
    showToast('✕ 已放棄此職位');
  }

  function restoreIgnored(jobId) {
    ignoredIds = ignoredIds.filter(id => id !== jobId);
    saveLocalState();
    renderInbox();
    showToast('↩️ 已還原至待處理');
  }

  function renderInbox() {
    const listEl = document.getElementById('inboxList');
    const showIgnored = document.getElementById('toggleIgnored').checked;

    let filtered = remoteJobs.filter(j => {
      if (trackedJobs[j.id]) return false;
      const isIgn = ignoredIds.includes(j.id);
      if (isIgn && !showIgnored) return false;
      if (selectedKeyword === 'PRIORITY') return isPriorityMatch(j);
      if (selectedKeyword !== 'ALL' && j.keyword !== selectedKeyword) return false;
      return true;
    });

    // 將 Title 命中目標詞的職位自動排在最上方
    filtered.sort((a, b) => {
      const aHit = HIGHLIGHT_REGEX.test(a.title || '') ? 1 : 0;
      HIGHLIGHT_REGEX.lastIndex = 0;
      const bHit = HIGHLIGHT_REGEX.test(b.title || '') ? 1 : 0;
      HIGHLIGHT_REGEX.lastIndex = 0;
      return bHit - aHit;
    });

    if (filtered.length === 0) {
      listEl.innerHTML = `<div class="card rounded-2xl p-8 text-center text-slate-500 text-xs">暫無符合條件的待處理新工</div>`;
      return;
    }

    listEl.innerHTML = filtered.map(job => {
      const isIgn = ignoredIds.includes(job.id);
      const daysLeft = calcDaysLeft(job.fetched_at);
      const siteBadge = job.site === 'LinkedIn'
        ? 'bg-blue-500/20 text-blue-300 border-blue-500/30'
        : 'bg-indigo-500/20 text-indigo-300 border-indigo-500/30';

      const cvBadge = suggestCVBadge(job);
      const highlightedTitleHtml = highlightTitle(job.title);
      HIGHLIGHT_REGEX.lastIndex = 0;
      const hasTitleHit = HIGHLIGHT_REGEX.test(job.title || '');
      HIGHLIGHT_REGEX.lastIndex = 0;

      return `
        <div class="card rounded-2xl p-3.5 ${isIgn ? 'opacity-50' : ''} ${hasTitleHit ? 'border-amber-500/50 shadow-lg shadow-amber-500/5' : ''}">
          <div class="flex justify-between items-start gap-2 mb-1.5">
            <div class="flex items-center gap-1.5 flex-wrap">
              <span class="text-[10px] px-1.5 py-0.5 rounded border font-bold ${siteBadge}">${job.site}</span>
              ${cvBadge ? `<span class="text-[10px] px-1.5 py-0.5 rounded border font-bold ${cvBadge.cls}">${cvBadge.label}</span>` : ''}
              <span class="text-[10px] text-slate-400 font-mono">剩 ${daysLeft} 日</span>
            </div>
            <span class="text-[10px] text-slate-400 font-mono whitespace-nowrap">${job.date_posted}</span>
          </div>

          <h2 onclick="openJDModal('${job.id}', 'remote')" class="text-sm font-extrabold text-white hover:text-sky-400 cursor-pointer leading-snug">
            ${highlightedTitleHtml}
          </h2>
          <p class="text-xs text-slate-300 font-semibold mt-0.5">${escapeHtml(job.company)} <span class="text-slate-500 font-normal">· ${escapeHtml(job.location)}</span></p>
          ${job.salary ? `<p class="text-xs text-emerald-400 font-mono font-bold mt-1">💰 ${escapeHtml(job.salary)}</p>` : ''}

          <div class="flex items-center gap-2 mt-3 pt-2.5 border-t border-slate-800/80">
            <a href="${job.url}" target="_blank" class="px-2.5 py-2 inner-box hover:border-sky-500 text-sky-400 rounded-xl text-xs font-bold whitespace-nowrap">
              🔗 睇工
            </a>
            <button onclick="openJDModal('${job.id}', 'remote')" class="px-2.5 py-2 inner-box text-slate-300 rounded-xl text-xs font-bold whitespace-nowrap">
              📄 JD
            </button>
            ${isIgn ? `
              <button onclick="restoreIgnored('${job.id}')" class="flex-1 py-2 bg-slate-700 text-white rounded-xl text-xs font-bold">
                ↩️ 還原為 New
              </button>
            ` : `
              <button onclick="markAsIgnored('${job.id}')" class="flex-1 py-2 bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 rounded-xl text-xs font-extrabold">
                ✕ 放棄
              </button>
              <button onclick="markAsApplied('${job.id}')" class="flex-1 py-2 bg-emerald-500 hover:bg-emerald-400 text-black rounded-xl text-xs font-extrabold shadow">
                ✅ 已報
              </button>
            `}
          </div>
        </div>
      `;
    }).join('');
  }

  // --- Tracking 頁面邏輯 ---
  function setTrackFilter(status) {
    selectedTrackStatus = status;
    ['ALL', 'Applied', 'Interview', 'Rejected'].forEach(s => {
      const btn = document.getElementById(`tf-${s}`);
      if (btn) {
        btn.className = (s === status)
          ? 'p-2 rounded-xl bg-sky-500/20 border border-sky-500 text-sky-400'
          : 'p-2 rounded-xl card text-slate-300';
      }
    });
    renderTracking();
  }

  function updateTrackedStatus(jobId, newStatus) {
    if (!trackedJobs[jobId]) return;
    if (newStatus === 'Ignored') {
      if (!confirm('確定將此已報職位移出追蹤並標記為放棄？')) {
        renderTracking();
        return;
      }
      delete trackedJobs[jobId];
      if (!ignoredIds.includes(jobId)) ignoredIds.push(jobId);
      saveLocalState();
      renderTracking();
      showToast('已移至放棄清單');
      return;
    }
    trackedJobs[jobId].status = newStatus;
    saveLocalState();
    renderTracking();
    showToast(`狀態已更新為 ${newStatus}`);
  }

  function updateTrackedNote(jobId, noteText) {
    if (!trackedJobs[jobId]) return;
    trackedJobs[jobId].note = noteText;
    saveLocalState();
  }

  function removeTrackedJob(jobId) {
    if (!confirm('確定刪除此筆追蹤紀錄？')) return;
    delete trackedJobs[jobId];
    saveLocalState();
    renderTracking();
    showToast('🗑️ 已刪除追蹤紀錄');
  }

  function batchClearTracking() {
    const count = Object.keys(trackedJobs).length;
    if (count === 0) {
      showToast('目前無任何追蹤紀錄');
      return;
    }
    if (!confirm(`恭喜搵到工！確定要一次過清除全部 ${count} 筆已報追蹤紀錄嗎？\n(建議清除前可先按右上角「備份」留底)`)) {
      return;
    }
    trackedJobs = {};
    saveLocalState();
    renderTracking();
    showToast('🎉 已清空全部追蹤紀錄！');
  }

  function renderTracking() {
    const listEl = document.getElementById('trackingList');
    let list = Object.values(trackedJobs).sort((a, b) => (b.applied_date || '').localeCompare(a.applied_date || ''));

    if (selectedTrackStatus !== 'ALL') {
      list = list.filter(j => j.status === selectedTrackStatus);
    }

    if (list.length === 0) {
      listEl.innerHTML = `<div class="card rounded-2xl p-8 text-center text-slate-500 text-xs">暫無此狀態的已報職位</div>`;
      return;
    }

    const statusColors = {
      'Applied': 'bg-sky-500/20 text-sky-300 border-sky-500/40',
      'Interview': 'bg-amber-500/20 text-amber-300 border-amber-500/40',
      'Rejected': 'bg-rose-500/20 text-rose-300 border-rose-500/40'
    };

    listEl.innerHTML = list.map(job => {
      const highlightedTitleHtml = highlightTitle(job.title);
      HIGHLIGHT_REGEX.lastIndex = 0;

      return `
        <div class="card rounded-2xl p-3.5">
          <div class="flex justify-between items-start gap-2 mb-1">
            <span class="text-[10px] text-slate-400 font-mono">申請日期: ${job.applied_date || '--'} · ${job.site}</span>
            <select onchange="updateTrackedStatus('${job.id}', this.value)"
                    class="text-xs font-extrabold px-2 py-1 rounded-lg border outline-none ${statusColors[job.status] || 'bg-slate-800 text-white'}">
              <option value="Applied" ${job.status === 'Applied' ? 'selected' : ''}>Applied (已報)</option>
              <option value="Interview" ${job.status === 'Interview' ? 'selected' : ''}>Interview (面試)</option>
              <option value="Rejected" ${job.status === 'Rejected' ? 'selected' : ''}>Rejected (落選)</option>
              <option value="Ignored">Ignored (移出放棄)</option>
            </select>
          </div>

          <h3 onclick="openJDModal('${job.id}', 'tracked')" class="text-sm font-extrabold text-white hover:text-sky-400 cursor-pointer">
            ${highlightedTitleHtml}
          </h3>
          <p class="text-xs text-slate-300 font-semibold mt-0.5">${escapeHtml(job.company)} <span class="text-slate-500 font-normal">· ${escapeHtml(job.location)}</span></p>
          ${job.salary ? `<p class="text-xs text-emerald-400 font-mono font-bold mt-1">💰 ${escapeHtml(job.salary)}</p>` : ''}

          <input type="text" value="${escapeHtml(job.note || '')}"
                 onchange="updateTrackedNote('${job.id}', this.value)"
                 placeholder="備忘 (例如: HR 聯絡人 / 面試時間 / 叫價)..."
                 class="w-full mt-2.5 px-2.5 py-1.5 inner-box rounded-lg text-xs text-slate-200 outline-none focus:border-sky-500" />

          <div class="flex items-center justify-between gap-2 mt-2.5 pt-2 border-t border-slate-800/80 text-xs">
            <div class="flex gap-2">
              <a href="${job.url}" target="_blank" class="text-sky-400 font-bold hover:underline">🔗 原招聘連結 ↗</a>
              <button onclick="openJDModal('${job.id}', 'tracked')" class="text-slate-300 font-bold hover:text-white">📄 查閱已存 JD</button>
            </div>
            <button onclick="removeTrackedJob('${job.id}')" class="text-slate-500 hover:text-rose-400 text-[11px]">刪除</button>
          </div>
        </div>
      `;
    }).join('');
  }

  // --- JD 詳情彈窗 ---
  function openJDModal(jobId, source) {
    const job = source === 'tracked' ? trackedJobs[jobId] : remoteJobs.find(j => j.id === jobId);
    if (!job) return;
    document.getElementById('modalTitle').textContent = job.title;
    document.getElementById('modalSub').textContent = `${job.company} · ${job.location} ${job.salary ? '· ' + job.salary : ''}`;
    document.getElementById('modalBody').textContent = job.description || '（此職位未提供詳細文字描述，請點擊下方按鈕前往原網站查看）';
    document.getElementById('modalLink').href = job.url;
    document.getElementById('jdModal').classList.remove('hidden');
  }

  function closeJDModal() {
    document.getElementById('jdModal').classList.add('hidden');
  }

  // --- 本地備份 / 匯入 ---
  async function exportTrackingJSON() {
    const today = new Date().toISOString().split('T')[0];
    const fileName = `job_tracking_backup_${today}.json`;
    const payload = {
      exportedAt: new Date().toISOString(),
      trackedJobs,
      ignoredIds,
      customKeywords
    };
    const jsonStr = JSON.stringify(payload, null, 2);

    if (navigator.share) {
      try {
        const file = new File([jsonStr], fileName, { type: 'application/json' });
        if (navigator.canShare && navigator.canShare({ files: [file] })) {
          await navigator.share({ files: [file] });
          showToast('✅ 備份已儲存');
          return;
        }
      } catch (err) {
        if (err.name === 'AbortError') return;
      }
    }

    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { document.body.removeChild(a); URL.revokeObjectURL(url); }, 150);
    showToast('📥 備份已下載');
  }

  function importTrackingJSON(e) {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function(evt) {
      try {
        const parsed = JSON.parse(evt.target.result);
        if (parsed.trackedJobs) trackedJobs = { ...trackedJobs, ...parsed.trackedJobs };
        if (Array.isArray(parsed.ignoredIds)) {
          ignoredIds = [...new Set([...ignoredIds, ...parsed.ignoredIds])];
        }
        if (Array.isArray(parsed.customKeywords)) {
          customKeywords = parsed.customKeywords;
          localStorage.setItem(STORAGE_KEYWORDS_KEY, JSON.stringify(customKeywords));
        }
        saveLocalState();
        renderKeywordFilters();
        renderInbox();
        renderTracking();
        showToast('✅ 追蹤紀錄匯入成功！');
      } catch (err) {
        showToast('⚠️ JSON 格式錯誤');
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  }

  loadJobs();
</script>
</body>
</html>
