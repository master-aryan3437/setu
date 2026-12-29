'use strict';

(function () {
  const DATA = window.SETU_DATA || { stats: {}, districts: [], sampleCases: [] };
  const STORAGE_KEY = 'saarthi.setu.submissions.v1';
  const AUTH_KEY = 'saarthi.setu.session.v1';

  const I18N = {
    en: {
      brandSub: 'Smart Assistance and AI-based<br />Rescue, Tracking &amp; Human Identification',
      navHome: 'Home',
      navMissing: 'Report Missing Person',
      navSighting: 'Report a Sighting',
      navEmergency: 'Emergency Help',
      navTrack: 'Track Report',
      navHow: 'How It Works',
      navAbout: 'About Us',
      authNav: 'Login / Register',
      authDropdownTitle: 'Access Portal',
      citizenLogin: 'Citizen Login',
      investigatorLogin: 'Investigator Login',
      newUser: 'New User?',
      createAccount: 'Create Account →',
      pmName: 'Narendra Modi',
      pmRole: "Hon'ble Prime Minister of India",
      cmName: 'Devendra Fadnavis',
      cmRole: "Hon'ble Chief Minister<br />Maharashtra",
      tagLine1: 'Every Sighting Matters.',
      tagLine2: 'Every Life Counts.',
      heroSubtitle: 'Help us by sharing information about missing persons<br class="hide-sm" /> or suspicious sightings, for authorized review.',
      ctaMissing: 'Report a<br />Missing Person',
      ctaSighting: 'Report a<br />Sighting',
      emergencyTitle: 'Emergency Assistance',
      emergencySub: 'Report urgent cases that need immediate attention.',
      trustSecure: 'Secure<br />&amp; Trusted',
      trustAI: 'AI-Powered<br />Analysis',
      trustPrivacy: 'Privacy<br />First',
      trustLang: 'Multilingual<br />Support',
      heroFooter: 'TOGETHER FOR A SAFER, MORE CARING INDIA',
      protoChip: 'SETU Prototype · Authorized Adult Review',
      trackKicker: 'Citizen & Reviewer Lookup',
      trackTitle: 'Track a Report & Browse Case Register',
      newReportBtn: '+ New Report',
      openDeskBtn: 'Open Full SETU Desk →',
      howKicker: 'Digital Technical Initiative',
      howTitle: 'How SETU Works',
      aboutKicker: 'SEVA Innovation Challenge · Release v1.0.0',
      aboutTitle: 'Explore the Complete SETU Workspace',
      modalMissingTitle: 'Report a Missing Person',
      modalSightingTitle: 'Report a Sighting',
      modalEmergencyTitle: 'Emergency Assistance',
    },
    hi: {
      brandSub: 'स्मार्ट सहायता एवं एआई आधारित<br />बचाव, ट्रैकिंग और मानव पहचान',
      navHome: 'होम',
      navMissing: 'लापता व्यक्ति की रिपोर्ट',
      navSighting: 'देखे जाने की सूचना',
      navEmergency: 'आपातकालीन सहायता',
      navTrack: 'रिपोर्ट ट्रैक करें',
      navHow: 'यह कैसे काम करता है',
      navAbout: 'हमारे बारे में',
      authNav: 'लॉगिन / पंजीकरण',
      authDropdownTitle: 'पोर्टल प्रवेश',
      citizenLogin: 'नागरिक लॉगिन',
      investigatorLogin: 'अन्वेषक लॉगिन',
      newUser: 'नए उपयोगकर्ता?',
      createAccount: 'खाता बनाएं →',
      pmName: 'नरेंद्र मोदी',
      pmRole: 'माननीय प्रधानमंत्री, भारत',
      cmName: 'देवेंद्र फडणवीस',
      cmRole: 'माननीय मुख्यमंत्री<br />महाराष्ट्र',
      tagLine1: 'हर सूचना महत्वपूर्ण है।',
      tagLine2: 'हर जीवन अमूल्य है।',
      heroSubtitle: 'अधिकृत समीक्षा के लिए लापता व्यक्तियों या<br class="hide-sm" /> संदिग्ध दृश्यों की जानकारी साझा करें।',
      ctaMissing: 'लापता व्यक्ति की<br />रिपोर्ट करें',
      ctaSighting: 'देखे जाने की<br />सूचना दें',
      emergencyTitle: 'आपातकालीन सहायता',
      emergencySub: 'तत्काल ध्यान देने योग्य मामलों की सूचना दें।',
      trustSecure: 'सुरक्षित और<br />विश्वसनीय',
      trustAI: 'एआई-आधारित<br />विश्लेषण',
      trustPrivacy: 'गोपनीयता<br />सर्वप्रथम',
      trustLang: 'बहुभाषी<br />समर्थन',
      heroFooter: 'सुरक्षित और संवेदनशील भारत के लिए एक साथ',
      protoChip: 'SETU प्रोटोटाइप · अधिकृत वयस्क समीक्षा',
      trackKicker: 'नागरिक व समीक्षक खोज',
      trackTitle: 'रिपोर्ट ट्रैक करें और केस रजिस्टर देखें',
      newReportBtn: '+ नई रिपोर्ट',
      openDeskBtn: 'पूरा SETU डेस्क खोलें →',
      howKicker: 'डिजिटल तकनीकी पहल',
      howTitle: 'सेतु कैसे काम करता है',
      aboutKicker: 'सेवा इनोवेशन चैलेंज · संस्करण v1.0.0',
      aboutTitle: 'संपूर्ण SETU कार्यक्षेत्र देखें',
      modalMissingTitle: 'लापता व्यक्ति की रिपोर्ट करें',
      modalSightingTitle: 'देखे जाने की सूचना दें',
      modalEmergencyTitle: 'आपातकालीन सहायता',
    },
    mr: {
      brandSub: 'स्मार्ट सहाय्य आणि एआय आधारित<br />बचाव, ट्रॅकिंग आणि मानव ओळख',
      navHome: 'मुख्यपृष्ठ',
      navMissing: 'हरवलेल्या व्यक्तीची तक्रार',
      navSighting: 'दिसल्याची माहिती द्या',
      navEmergency: 'आपत्कालीन मदत',
      navTrack: 'तक्रार ट्रॅक करा',
      navHow: 'हे कसे कार्य करते',
      navAbout: 'आमच्याबद्दल',
      authNav: 'लॉगिन / नोंदणी',
      authDropdownTitle: 'पोर्टल प्रवेश',
      citizenLogin: 'नागरिक लॉगिन',
      investigatorLogin: 'तपास अधिकारी लॉगिन',
      newUser: 'नवीन वापरकर्ता?',
      createAccount: 'खाते तयार करा →',
      pmName: 'नरेंद्र मोदी',
      pmRole: 'माननीय पंतप्रधान, भारत',
      cmName: 'देवेंद्र फडणवीस',
      cmRole: 'माननीय मुख्यमंत्री<br />महाराष्ट्र',
      tagLine1: 'प्रत्येक माहिती महत्त्वाची आहे.',
      tagLine2: 'प्रत्येक जीव मौल्यवान आहे.',
      heroSubtitle: 'अधिकृत पुनरावलोकनासाठी हरवलेल्या व्यक्ती किंवा<br class="hide-sm" /> संशयास्पद घडामोडींची माहिती शेअर करा.',
      ctaMissing: 'हरवलेल्या व्यक्तीची<br />तक्रार नोंदवा',
      ctaSighting: 'दिसल्याची माहिती<br />नोंदवा',
      emergencyTitle: 'आपत्कालीन मदत',
      emergencySub: 'तातडीची मदत आवश्यक असलेल्या प्रकरणांची माहिती द्या.',
      trustSecure: 'सुरक्षित आणि<br />विश्वसनीय',
      trustAI: 'एआय-आधारित<br />विश्लेषण',
      trustPrivacy: 'गोपनीयता<br />प्रथम',
      trustLang: 'बहुभाषिक<br />समर्थन',
      heroFooter: 'सुरक्षित आणि संवेदनशील भारतासाठी एकत्र',
      protoChip: 'SETU प्रोटोटाइप · अधिकृत प्रौढ पुनरावलोकन',
      trackKicker: 'नागरिक व पुनरावलोकन शोध',
      trackTitle: 'तक्रार ट्रॅक करा आणि केस रजिस्टर पहा',
      newReportBtn: '+ नवीन तक्रार',
      openDeskBtn: 'संपूर्ण SETU डेस्क उघडा →',
      howKicker: 'डिजिटल तांत्रिक उपक्रम',
      howTitle: 'सेतू कसे कार्य करते',
      aboutKicker: 'सेवा इनोव्हेशन चॅलेंज · आवृत्ती v1.0.0',
      aboutTitle: 'संपूर्ण SETU कार्यक्षेत्र एक्सप्लोर करा',
      modalMissingTitle: 'हरवलेल्या व्यक्तीची तक्रार नोंदवा',
      modalSightingTitle: 'दिसल्याची माहिती नोंदवा',
      modalEmergencyTitle: 'आपत्कालीन मदत',
    },
  };

  let currentLang = 'en';
  let currentAuthTab = 'citizen';

  const $ = (id) => document.getElementById(id);
  const esc = (s) =>
    String(s ?? '—')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');

  function toast(msg) {
    const el = $('toast');
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => {
      el.hidden = true;
    }, 4200);
  }

  // Draw crisp 24-spoke Ashoka Chakra dynamically
  function renderChakra() {
    const svg = $('chakraSvg');
    if (!svg) return;
    const ns = 'http://www.w3.org/2000/svg';
    for (let i = 0; i < 24; i++) {
      const a = (i * 15 * Math.PI) / 180;
      const line = document.createElementNS(ns, 'line');
      line.setAttribute('x1', (50 + Math.cos(a) * 9).toFixed(2));
      line.setAttribute('y1', (50 + Math.sin(a) * 9).toFixed(2));
      line.setAttribute('x2', (50 + Math.cos(a) * 43).toFixed(2));
      line.setAttribute('y2', (50 + Math.sin(a) * 43).toFixed(2));
      line.setAttribute('stroke', '#0c2d6b');
      line.setAttribute('stroke-width', '2');
      svg.appendChild(line);

      const dotA = ((i * 15 + 7.5) * Math.PI) / 180;
      const dot = document.createElementNS(ns, 'circle');
      dot.setAttribute('cx', (50 + Math.cos(dotA) * 42).toFixed(2));
      dot.setAttribute('cy', (50 + Math.sin(dotA) * 42).toFixed(2));
      dot.setAttribute('r', '1.9');
      dot.setAttribute('fill', '#0c2d6b');
      svg.appendChild(dot);
    }
  }

  // Apply language switching
  function setLanguage(lang) {
    if (!I18N[lang]) return;
    currentLang = lang;
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (I18N[lang][key]) el.innerHTML = I18N[lang][key];
    });
    document.querySelectorAll('.lang-pill').forEach((b) => {
      b.classList.toggle('active', b.dataset.lang === lang);
    });
    updateAuthUI();
  }

  // Local submissions storage
  function loadLocalSubmissions() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    } catch {
      return [];
    }
  }
  function saveLocalSubmission(entry) {
    const all = loadLocalSubmissions();
    all.unshift(entry);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
    } catch {
      // Ignore storage quota errors
    }
  }

  // Auth session (demo only)
  function getSession() {
    try {
      return JSON.parse(localStorage.getItem(AUTH_KEY) || 'null');
    } catch {
      return null;
    }
  }
  function setSession(sess) {
    try {
      if (sess) localStorage.setItem(AUTH_KEY, JSON.stringify(sess));
      else localStorage.removeItem(AUTH_KEY);
    } catch {
      // ignore
    }
    updateAuthUI();
  }
  function updateAuthUI() {
    const sess = getSession();
    const label = $('authTriggerLabel');
    const signedPanel = $('authSignedPanel');
    const menuButtons = document.querySelectorAll('#authDropdown > button, #authDropdown .auth-drop-foot');
    if (sess) {
      label.textContent = sess.role === 'investigator' ? 'Investigator (Demo)' : 'Citizen (Demo)';
      signedPanel.hidden = false;
      $('signedRoleLabel').textContent = sess.role === 'investigator' ? 'Investigator · Simulated' : 'Citizen · Simulated';
      $('signedUserName').textContent = sess.name || sess.email;
      menuButtons.forEach((el) => (el.hidden = true));
    } else {
      label.textContent = I18N[currentLang].authNav;
      signedPanel.hidden = true;
      menuButtons.forEach((el) => (el.hidden = false));
    }
  }

  // Render live metrics from SETU-Dashboard/seed.json
  function renderStats() {
    const s = DATA.stats || {};
    const items = [
      { n: s.reports ?? 481, label: 'Registered Reports', accent: false },
      { n: s.districts ?? 16, label: 'Maharashtra Districts', accent: false },
      { n: s.personMatches ?? 124, label: 'Person Match Leads', accent: false },
      { n: s.incidentMatches ?? 415, label: 'Journey Match Leads', accent: true },
      { n: `${s.primaryLinks ?? 17} / ${s.secondaryLinks ?? 4}`, label: 'Primary / Secondary Links', accent: true },
    ];
    $('statsGrid').innerHTML = items
      .map(
        (it) =>
          `<div class="stat-card ${it.accent ? 'accent' : ''}"><strong>${esc(it.n)}</strong><span>${esc(it.label)}</span></div>`
      )
      .join('');
  }

  // Render clickable 16-district directory grid
  function renderDistrictDirectory() {
    const grid = $('districtDirGrid');
    if (!grid) return;
    const active = $('trackDistrict').value;
    grid.innerHTML = DATA.districts
      .map(
        (d) =>
          `<button type="button" class="district-chip ${active === d ? 'active' : ''}" data-pick-district="${esc(d)}">${esc(d)}</button>`
      )
      .join('');
  }

  // Populate district selects
  function populateDistricts() {
    const opts = (first) =>
      `<option value="">${esc(first)}</option>` +
      DATA.districts.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join('');
    $('trackDistrict').innerHTML = opts(`All ${DATA.districts.length} Districts`);
    $('mDistrict').innerHTML = opts('Select district…');
    $('mHome').innerHTML = opts('Unknown');
    $('mOrigin').innerHTML = opts('Unknown');
    $('mDestination').innerHTML = opts('Unknown');
    $('sDistrict').innerHTML = opts('Select district…');
    $('authDistrict').innerHTML = opts('Select district…');
  }

  // Combine local browser submissions + SETU sample cases
  function getAllCases() {
    return [...loadLocalSubmissions(), ...DATA.sampleCases];
  }

  function renderTrackTable() {
    const q = ($('trackSearch').value || '').trim().toLowerCase();
    const dist = $('trackDistrict').value;
    const src = $('trackSource').value;
    const all = getAllCases();

    const filtered = all.filter((c) => {
      if (dist && c.district !== dist) return false;
      if (src === 'local' && !c.local) return false;
      if (src === 'flagged' && (!c.flags || !c.flags.length)) return false;
      if (src === 'check' && c.screen !== 'check wording') return false;
      if (!q) return true;
      return [c.id, c.name, c.district, c.agency, c.statement, c.location, c.origin, c.destination]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
        .includes(q);
    });

    const body = $('trackTableBody');
    if (!filtered.length) {
      body.innerHTML =
        '<tr><td colspan="6" style="padding:24px;text-align:center;color:#5a708a">No matching reports found. Try clearing the filters or submit a demo report.</td></tr>';
      $('trackCount').textContent = '0 matching entries displayed.';
      return;
    }

    body.innerHTML = filtered
      .slice(0, 14)
      .map((c) => {
        const badges = [];
        if (c.local) badges.push(`<span class="badge navy">${esc(c.kind === 'sighting' ? 'Sighting' : 'Local Demo')}</span>`);
        if (c.privacyOnly) badges.push('<span class="badge green">Private Welfare</span>');
        else if (c.screen === 'check wording') badges.push('<span class="badge red">Check wording</span>');
        else if (c.flags && c.flags.length)
          badges.push(`<span class="badge orange">${esc(c.flags[0].replaceAll('_', ' '))}</span>`);
        else badges.push('<span class="badge grey">Human review</span>');

        return `<tr>
          <td><span class="mono">${esc(c.id)}</span></td>
          <td>${esc(c.name || (c.kind === 'sighting' ? 'Unidentified Sighting' : 'Name withheld'))}</td>
          <td>${esc(c.district)}</td>
          <td>${esc(c.date || '—')}</td>
          <td>${badges.join(' ')}</td>
          <td><button type="button" class="btn-chip" data-open-case="${esc(c.id)}">Inspect →</button></td>
        </tr>`;
      })
      .join('');

    $('trackCount').textContent = `Showing ${Math.min(filtered.length, 14)} of ${filtered.length} entries (${loadLocalSubmissions().length} submitted in this browser · ${DATA.sampleCases.length} loaded SETU records shown).`;
  }

  // Case detail modal
  function openCaseDetail(id) {
    const c = getAllCases().find((x) => x.id === id);
    if (!c) return;
    $('caseModalTitle').textContent = `${c.id}`;
    $('caseModalSub').textContent = `${c.district} · ${c.local ? 'Submitted locally in this browser' : 'SETU case register record'}`;
    const flagsHtml =
      c.flags && c.flags.length
        ? c.flags.map((f) => `<span class="badge orange">${esc(f.replaceAll('_', ' '))}</span>`).join(' ')
        : '<span class="badge grey">No lexical cue matched locally</span>';
    $('caseModalBody').innerHTML = `
      <div class="detail-quote">${esc(c.statement)}</div>
      <div class="detail-kv"><strong>Subject / Person</strong><span>${esc(c.name || 'Unidentified / Withheld')}</span></div>
      <div class="detail-kv"><strong>District</strong><span>${esc(c.district)}</span></div>
      <div class="detail-kv"><strong>Route / Location</strong><span>${esc(c.location || [c.origin, c.destination].filter(Boolean).join(' → ') || 'Unknown')}</span></div>
      <div class="detail-kv"><strong>Date</strong><span>${esc(c.date || 'Unknown')}</span></div>
      <div class="detail-kv"><strong>Agency Token</strong><span class="mono">${esc(c.agency || 'None supplied')}</span></div>
      <div class="detail-kv"><strong>Assertion / Status</strong><span>${esc(c.assertion || (c.privacyOnly ? 'PRIVACY WELFARE CHECK' : 'PENDING REVIEW'))}</span></div>
      <div class="detail-kv"><strong>Review Indicators</strong><span>${flagsHtml}</span></div>
      <p style="font-size:12.5px;color:#526984;margin:14px 0 0">Reminder: Scores and indicators are leads for human review only. They do not confirm identity or establish trafficking.</p>
      <div class="form-actions" style="margin-top:14px">
        <a href="desk.html" class="btn-primary">Open Full SETU Investigation Desk →</a>
      </div>`;
    openModal('caseModal');
  }

  // Simple client-side multilingual screening preview (explicitly labelled as preview)
  function quickCueScan(text) {
    const t = (text || '').toLowerCase();
    const negation = /\b(not|no|never|voluntarily|denies|denied)\b|नाही|नाई|नहीं|नको/.test(t);
    const cues = [];
    if (/force|forced|coerce|जबरदस्ती|बळजबरी|दबाव/.test(t)) cues.push('coercion_cue');
    if (/advance|debt|loan|उचल|कर्ज|पैसे/.test(t)) cues.push('debt_cue');
    if (/locked|confined|not allowed to leave|बंद|बाहेर पडू देत नाही/.test(t)) cues.push('restriction_cue');
    if (/traffick|broker|contractor|एजंट|दलाल|ठेकेदार/.test(t)) cues.push('intermediary_cue');
    if (/safe|withhold|privacy|सुरक्षित|पत्ता.*देऊ नका/.test(t)) cues.push('privacy_request');
    return {
      assertion: negation ? 'CHECK_WORDING' : cues.length ? 'REVIEW_SUGGESTED' : 'NO_LEXICAL_CUE',
      flags: cues,
      screen: negation ? 'check wording' : cues.length ? 'review' : 'standard',
    };
  }

  function findClientMatches(entry) {
    return DATA.sampleCases
      .map((s) => {
        let score = 0;
        const reasons = [];
        if (entry.agency && s.agency && entry.agency.toLowerCase() === s.agency.toLowerCase()) {
          score += 5;
          reasons.push('Same agency token');
        }
        if (entry.origin && s.origin && entry.origin === s.origin) {
          score += 2;
          reasons.push('Same origin district');
        }
        if (entry.destination && s.destination && entry.destination === s.destination) {
          score += 2;
          reasons.push('Same destination district');
        }
        if (entry.district && s.district === entry.district) {
          score += 1;
          reasons.push('Same reporting district');
        }
        if (entry.name && s.name && entry.name.toLowerCase() !== 'name withheld') {
          const parts = entry.name.toLowerCase().split(/\s+/);
          if (parts.some((p) => p.length > 2 && s.name.toLowerCase().includes(p))) {
            score += 3;
            reasons.push('Shared name token (verify independently)');
          }
        }
        return { case: s, score, reasons };
      })
      .filter((x) => x.score >= 2)
      .sort((a, b) => b.score - a.score)
      .slice(0, 3);
  }

  // Modal helpers
  function openModal(id) {
    document.querySelectorAll('.modal-backdrop').forEach((m) => (m.hidden = m.id !== id));
    $('authDropdown').hidden = true;
    $('authTrigger').setAttribute('aria-expanded', 'false');
    $('navLinks').classList.remove('open');
  }
  function closeAllModals() {
    document.querySelectorAll('.modal-backdrop').forEach((m) => (m.hidden = true));
  }

  // Fill Missing Person form from SETU example.json / second.json
  function fillExample(ex) {
    const f = $('missingForm');
    if (!ex || !f) return;
    for (const [k, v] of Object.entries(ex)) {
      if (f.elements[k]) f.elements[k].value = v ?? '';
    }
    toast(`Loaded ${ex.district} example from SETU.`);
  }

  function wireEvents() {
    // Language switcher pills
    document.querySelectorAll('.lang-pill').forEach((btn) => {
      btn.addEventListener('click', () => {
        setLanguage(btn.dataset.lang);
        toast(`Language switched to ${btn.textContent}.`);
      });
    });

    // Mobile menu
    $('mobileMenuBtn').addEventListener('click', () => {
      const open = $('navLinks').classList.toggle('open');
      $('mobileMenuBtn').setAttribute('aria-expanded', String(open));
    });

    // Auth dropdown toggle
    $('authTrigger').addEventListener('click', (e) => {
      e.stopPropagation();
      const dd = $('authDropdown');
      dd.hidden = !dd.hidden;
      $('authTrigger').setAttribute('aria-expanded', String(!dd.hidden));
    });
    document.addEventListener('click', (e) => {
      if (!$('authMenuWrap').contains(e.target)) {
        $('authDropdown').hidden = true;
        $('authTrigger').setAttribute('aria-expanded', 'false');
      }
    });

    // Declarative actions
    document.addEventListener('click', (e) => {
      const trigger = e.target.closest('[data-action]');
      if (trigger) {
        e.preventDefault();
        const act = trigger.dataset.action;
        if (act === 'open-missing') openModal('missingModal');
        if (act === 'open-sighting') openModal('sightingModal');
        if (act === 'open-emergency') openModal('emergencyModal');
        if (act === 'open-auth') {
          selectAuthTab(trigger.dataset.tab || 'citizen');
          openModal('authModal');
        }
      }
      if (e.target.closest('[data-close]') || e.target.classList.contains('modal-backdrop')) {
        closeAllModals();
      }
      const openCase = e.target.closest('[data-open-case]');
      if (openCase) openCaseDetail(openCase.dataset.openCase);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeAllModals();
        $('authDropdown').hidden = true;
      }
    });

    // Track filters
    ['trackSearch', 'trackDistrict', 'trackSource'].forEach((id) => {
      $(id).addEventListener('input', renderTrackTable);
      $(id).addEventListener('change', renderTrackTable);
    });
    $('trackReset').addEventListener('click', () => {
      $('trackSearch').value = '';
      $('trackDistrict').value = '';
      $('trackSource').value = '';
      renderTrackTable();
      renderDistrictDirectory();
    });

    // District directory quick-filter clicks
    const dirGrid = $('districtDirGrid');
    if (dirGrid) {
      dirGrid.addEventListener('click', (e) => {
        const chip = e.target.closest('[data-pick-district]');
        if (!chip) return;
        const d = chip.dataset.pickDistrict;
        $('trackDistrict').value = d;
        renderTrackTable();
        renderDistrictDirectory();
        $('track').scrollIntoView({ behavior: 'smooth', block: 'start' });
        toast(`Filtered case register to ${d} district.`);
      });
    }
    const clearDir = $('clearDistrictDir');
    if (clearDir) {
      clearDir.addEventListener('click', () => {
        $('trackDistrict').value = '';
        renderTrackTable();
        renderDistrictDirectory();
      });
    }
    $('trackDistrict').addEventListener('change', renderDistrictDirectory);

    // Announcement ticker pause/resume & GIGW accessibility font scaling
    const tickerToggle = $('tickerToggle');
    const tickerTrack = $('tickerTrack');
    if (tickerToggle && tickerTrack) {
      tickerToggle.addEventListener('click', () => {
        const paused = tickerTrack.classList.toggle('paused');
        tickerToggle.textContent = paused ? '▶' : '⏸';
        tickerToggle.setAttribute('aria-label', paused ? 'Resume announcements' : 'Pause announcements');
      });
    }
    let fontScale = 100;
    const applyFontScale = () => {
      document.documentElement.style.fontSize = fontScale + '%';
    };
    if ($('fontDec')) $('fontDec').addEventListener('click', () => { fontScale = Math.max(88, fontScale - 6); applyFontScale(); });
    if ($('fontReset')) $('fontReset').addEventListener('click', () => { fontScale = 100; applyFontScale(); });
    if ($('fontInc')) $('fontInc').addEventListener('click', () => { fontScale = Math.min(118, fontScale + 6); applyFontScale(); });

    // Example buttons
    $('loadPuneBtn').addEventListener('click', () => fillExample(DATA.examplePune));
    $('loadNandedBtn').addEventListener('click', () => fillExample(DATA.exampleNanded));

    // Photo preview for sighting (local only)
    $('sightingPhoto').addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) {
        $('photoPreviewWrap').hidden = true;
        return;
      }
      const url = URL.createObjectURL(file);
      $('photoPreview').src = url;
      $('photoPreviewWrap').hidden = false;
    });

    // SETU Visual AI Bridge (http://127.0.0.1:8502) for Missing & Sighting modals
    const AI_API = 'http://127.0.0.1:8502';
    async function checkAiBridgeHealth(badgeIds) {
      try {
        const res = await fetch(`${AI_API}/api/health`);
        const info = await res.json();
        const qTxt = info.qwen_ready ? 'Qwen2.5-VL Ready' : 'Qwen2.5-VL Offline';
        badgeIds.forEach((id) => {
          const el = $(id);
          if (!el) return;
          el.classList.remove('offline');
          el.textContent = `SETU Visual AI Online · YOLOv11 + Florence-2 + ${qTxt}`;
        });
        return info;
      } catch (_) {
        badgeIds.forEach((id) => {
          const el = $(id);
          if (!el) return;
          el.classList.add('offline');
          el.textContent = 'SETU Visual AI Bridge Offline (Manual Entry Active)';
        });
        return null;
      }
    }
    checkAiBridgeHealth(['missingAiBridgeBadge', 'sightingAiBridgeBadge']);

    function initVisualAiModal(prefix, statementId, markInputSelector) {
      const manualBtn = $(`${prefix}ModeManual`);
      const aiBtn = $(`${prefix}ModeAi`);
      const panel = $(`${prefix}AiPanel`);
      const fileInput = $(`${prefix}AiPhoto`);
      const modelSelect = $(`${prefix}AiModel`);
      const selectRow = $(`${prefix}AiSelectRow`);
      const personSelect = $(`${prefix}AiPersonSelect`);
      const personChips = $(`${prefix}AiPersonChips`);
      const analyzeBtn = $(`${prefix}AiAnalyzeBtn`);
      const visualGrid = $(`${prefix}AiVisualGrid`);
      const annotatedImg = $(`${prefix}AiAnnotatedImg`);
      const detectNote = $(`${prefix}AiDetectNote`);
      const cropCard = $(`${prefix}AiCropCard`);
      const cropImg = $(`${prefix}AiCropImg`);
      const cropNote = $(`${prefix}AiCropNote`);
      const profileGrid = $(`${prefix}AiProfileGrid`);
      const msgEl = $(`${prefix}AiMsg`);
      if (!manualBtn || !aiBtn || !panel) return;

      let activeSessionId = null;

      manualBtn.addEventListener('click', () => {
        manualBtn.classList.add('active');
        aiBtn.classList.remove('active');
        panel.hidden = true;
      });

      aiBtn.addEventListener('click', () => {
        aiBtn.classList.add('active');
        manualBtn.classList.remove('active');
        panel.hidden = false;
        checkAiBridgeHealth([`${prefix}AiBridgeBadge`]);
      });

      fileInput.addEventListener('change', async (e) => {
        const file = e.target.files && e.target.files[0];
        if (!file) return;
        msgEl.textContent = 'Running YOLOv11 person detection on uploaded photo…';
        selectRow.hidden = true;
        cropCard.hidden = true;
        profileGrid.hidden = true;

        const reader = new FileReader();
        reader.onload = async () => {
          try {
            const res = await fetch(`${AI_API}/api/detect`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ filename: file.name, image_base64: reader.result }),
            });
            const data = await res.json();
            if (!res.ok || !data.ok) throw new Error(data.error || 'Detection failed');
            activeSessionId = data.session_id;
            annotatedImg.src = data.annotated_image_data_url;
            visualGrid.hidden = false;
            detectNote.textContent = `YOLOv11 detected ${data.total_people_detected} person(s). Select the target person above.`;

            personSelect.innerHTML = '';
            if (personChips) personChips.innerHTML = '';
            if (!data.people || data.people.length === 0) {
              msgEl.textContent = 'No humans were detected by YOLOv11 in this photo. Please switch to Manual Entry or try another photo.';
              return;
            }
            data.people.forEach((p, i) => {
              const labelTxt = `Person ${i + 1} (${(p.confidence * 100).toFixed(1)}%)`;
              const opt = document.createElement('option');
              opt.value = p.person_id;
              opt.textContent = `Person ${i + 1} (${p.person_id} · conf ${(p.confidence * 100).toFixed(1)}%)`;
              personSelect.appendChild(opt);
              if (personChips) {
                const chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'ai-person-chip' + (i === 0 ? ' active' : '');
                chip.textContent = labelTxt;
                chip.addEventListener('click', () => {
                  personSelect.value = p.person_id;
                  personChips.querySelectorAll('.ai-person-chip').forEach((c) => c.classList.remove('active'));
                  chip.classList.add('active');
                });
                personChips.appendChild(chip);
              }
            });
            personSelect.addEventListener('change', () => {
              if (!personChips) return;
              const idx = personSelect.selectedIndex;
              personChips.querySelectorAll('.ai-person-chip').forEach((c, ci) => c.classList.toggle('active', ci === idx));
            });
            selectRow.hidden = false;
            msgEl.textContent = 'Select which human in the photo to profile, choose an AI model, and click Extract Visual Profile & Auto-Fill.';
          } catch (err) {
            msgEl.textContent = `Could not reach SETU Visual AI Bridge (http://127.0.0.1:8502): ${err.message}`;
          }
        };
        reader.readAsDataURL(file);
      });

      analyzeBtn.addEventListener('click', async () => {
        if (!activeSessionId || !personSelect.value) return;
        const chosenModel = modelSelect.value;
        analyzeBtn.disabled = true;
        msgEl.textContent = `Extracting visual profile for ${personSelect.value} using ${chosenModel}…`;
        try {
          const res = await fetch(`${AI_API}/api/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              session_id: activeSessionId,
              person_id: personSelect.value,
              model_choice: chosenModel,
            }),
          });
          const data = await res.json();
          if (!res.ok || !data.ok) throw new Error(data.error || 'Analysis failed');

          annotatedImg.src = data.highlighted_image_data_url;
          cropImg.src = data.selected_crop_data_url;
          cropCard.hidden = false;
          cropNote.textContent = `Selected: ${data.person_id} (${data.elapsed_sec}s)`;

          const auto = data.auto_fill || {};
          const stmtEl = $(statementId);
          if (stmtEl && auto.statement_summary) {
            stmtEl.value = auto.statement_summary;
          }
          if (markInputSelector) {
            const markEl = document.querySelector(markInputSelector);
            if (markEl && auto.distinguishing_mark) {
              markEl.value = auto.distinguishing_mark;
            }
          }

          const prof = auto.structured_profile || {};
          const entries = Object.entries(prof);
          if (entries.length) {
            profileGrid.innerHTML = entries
              .map(([k, v]) => `<div class="ai-profile-item"><strong>${esc(k)}</strong>${esc(v)}</div>`)
              .join('');
            profileGrid.hidden = false;
          }
          msgEl.textContent = `Auto-filled profile for ${data.person_id} in ${data.elapsed_sec}s. Please review and edit the statement below before submitting.`;
        } catch (err) {
          msgEl.textContent = `Profile extraction failed: ${err.message}`;
        } finally {
          analyzeBtn.disabled = false;
        }
      });
    }

    initVisualAiModal('missing', 'missingStatement', '#missingForm input[name="mark"]');
    initVisualAiModal('sighting', 'sightingStatement', null);

    // Missing Person form submission
    $('missingForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const id = 'DEMO-' + Math.random().toString(16).slice(2, 8).toUpperCase();
      const scan = quickCueScan(fd.get('statement'));
      const entry = {
        id,
        local: true,
        kind: 'missing',
        district: fd.get('district'),
        language: fd.get('language'),
        date: fd.get('date') || new Date().toISOString().slice(0, 10),
        name: [fd.get('given'), fd.get('surname')].filter(Boolean).join(' ').trim() || 'Name withheld',
        age: fd.get('age') || null,
        home: fd.get('home') || null,
        origin: fd.get('origin') || null,
        destination: fd.get('destination') || null,
        agency: fd.get('agency') || null,
        statement: fd.get('statement'),
        assertion: scan.assertion,
        flags: scan.flags,
        screen: scan.screen,
      };
      saveLocalSubmission(entry);
      renderTrackTable();
      const matches = findClientMatches(entry);
      $('missingResult').hidden = false;
      $('missingResult').innerHTML = `
        <h4>Report Recorded Locally · <span class="mono">${esc(id)}</span></h4>
        <p style="margin:4px 0 8px;font-size:13px">Screening preview: <strong>${esc(scan.assertion)}</strong> ${
          scan.flags.length ? '(' + scan.flags.map(esc).join(', ') + ')' : ''
        }. Use the full live SETU backend for E5/XLM-R scoring.</p>
        <strong>Sample candidate leads in this preview (${matches.length}):</strong>
        ${
          matches.length
            ? matches
                .map(
                  (m) =>
                    `<div class="match-item"><span class="mono">${esc(m.case.id)}</span> · <strong>${esc(m.case.name)}</strong> (${esc(m.case.district)}) — ${esc(m.reasons.join(', '))}</div>`
                )
                .join('')
            : '<div class="match-item">No overlapping sample tokens found. Report remains saved in Track Report for human review.</div>'
        }`;
      toast(`Saved demo report ${id} locally.`);
    });

    // Sighting form submission
    $('sightingForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const id = 'SIGHT-' + Math.random().toString(16).slice(2, 8).toUpperCase();
      const privacyOnly = fd.get('privacyOnly') === 'on';
      const scan = quickCueScan(fd.get('statement'));
      const entry = {
        id,
        local: true,
        kind: 'sighting',
        district: fd.get('district'),
        date: fd.get('date'),
        location: fd.get('location'),
        origin: fd.get('originHint') || null,
        name: privacyOnly ? 'Private Welfare Check' : 'Unidentified Sighting',
        statement: fd.get('statement'),
        privacyOnly,
        assertion: privacyOnly ? 'PRIVACY_CHECK' : scan.assertion,
        flags: privacyOnly ? ['privacy_request'] : scan.flags,
        screen: privacyOnly ? 'check wording' : scan.screen,
      };
      saveLocalSubmission(entry);
      renderTrackTable();
      $('sightingResult').hidden = false;
      $('sightingResult').innerHTML = `
        <h4>Sighting Lead Recorded Locally · <span class="mono">${esc(id)}</span></h4>
        <p style="margin:4px 0 0;font-size:13px">${
          privacyOnly
            ? 'Flagged as <strong>Restricted Welfare Check</strong> — no address or location is disclosed to requesters.'
            : 'Saved in the local Track Report register for authorized human review. No photo was uploaded.'
        }</p>`;
      toast(`Saved sighting lead ${id} locally.`);
    });

    // Auth modal tabs
    document.querySelectorAll('[data-auth-tab]').forEach((b) => {
      b.addEventListener('click', () => selectAuthTab(b.dataset.authTab));
    });
    $('authForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const role = currentAuthTab === 'investigator' ? 'investigator' : 'citizen';
      const name = $('authName').value.trim() || $('authEmail').value.trim();
      setSession({
        role,
        name,
        email: $('authEmail').value.trim(),
        district: $('authDistrict').value || null,
      });
      closeAllModals();
      toast(`Signed in locally as ${role === 'investigator' ? 'Investigator' : 'Citizen'} (Demo).`);
    });
    $('signOutBtn').addEventListener('click', () => {
      setSession(null);
      toast('Signed out of local demo session.');
    });
  }

  function selectAuthTab(tab) {
    currentAuthTab = tab;
    document.querySelectorAll('[data-auth-tab]').forEach((b) => {
      b.classList.toggle('active', b.dataset.authTab === tab);
    });
    $('authNameWrap').hidden = tab !== 'register';
    $('authBadgeWrap').hidden = tab !== 'investigator';
    $('authSubmitBtn').textContent =
      tab === 'investigator'
        ? 'Sign In as Investigator (Demo)'
        : tab === 'register'
        ? 'Create Local Demo Account'
        : 'Sign In as Citizen (Demo)';
  }

  renderChakra();
  populateDistricts();
  renderStats();
  renderTrackTable();
  renderDistrictDirectory();
  updateAuthUI();
  wireEvents();
})();
