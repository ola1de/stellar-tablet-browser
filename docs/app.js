"use strict";
/* Mirrors docs/extensions.json — keep both in sync. Verdicts start as "testing". */
const EXTENSIONS = [
  {name:"uBlock Origin Lite",publisher:"Raymond Hill (gorhill)",category:"Privacy & Security",purpose:"Efficient MV3 content blocker for ads, trackers and miners.",store_url:"https://chromewebstore.google.com/detail/ublock-origin-lite/ddkjiahejlhfcafbddmgiahcphecmpfh",extension_id:"ddkjiahejlhfcafbddmgiahcphecmpfh",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"MV3 successor to uBlock Origin. Declarative rules; fewer cosmetic and custom-filter options than the MV2 original."},
  {name:"Dark Reader",publisher:"Dark Reader Ltd",category:"Appearance",purpose:"Generates a dark theme for websites, with brightness and contrast controls.",store_url:"https://chromewebstore.google.com/detail/dark-reader/eimadpbcbfnmbkopoojfekhnkhdbieeh",extension_id:"eimadpbcbfnmbkopoojfekhnkhdbieeh",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"The original Dark Reader. Check per-site rendering and popup layout at tablet widths."},
  {name:"Bitwarden Password Manager",publisher:"Bitwarden Inc.",category:"Privacy & Security",purpose:"Password manager and passkey vault with autofill.",store_url:"https://chromewebstore.google.com/detail/bitwarden-password-manage/nngceckbapebfimnlniiiahkandclblb",extension_id:"nngceckbapebfimnlniiiahkandclblb",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Core vault and autofill do not need a desktop app. Biometric unlock via native messaging will not work on Android."},
  {name:"Tampermonkey",publisher:"Jan Biniok",category:"Developer Tools",purpose:"Runs userscripts that change how websites look and behave.",store_url:"https://chromewebstore.google.com/detail/tampermonkey/dhdgffkkebhmkfjojejmpbldmpobfkfo",extension_id:"dhdgffkkebhmkfjojejmpbldmpobfkfo",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Userscript editor and dashboard are desktop-sized surfaces; test editing, import and per-script controls on tablet."},
  {name:"SponsorBlock for YouTube — Skip Sponsorships",publisher:"Ajay Ramachandran",category:"Video",purpose:"Skips sponsor segments, intros and other marked parts of YouTube videos.",store_url:"https://chromewebstore.google.com/detail/sponsorblock-for-youtube/mnjggcdmjocbbbhaepdhchncahnbgone",extension_id:"mnjggcdmjocbbbhaepdhchncahnbgone",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Crowdsourced segments. Test on youtube.com in Stellar, not in the YouTube app."},
  {name:"Keepa — Amazon Price Tracker",publisher:"Keepa GmbH",category:"Shopping",purpose:"Adds Amazon price-history charts and price-drop alerts.",store_url:"https://chromewebstore.google.com/detail/keepa-amazon-price-tracke/neebplgakaahbhdphmkckjjcegoiijjo",extension_id:"neebplgakaahbhdphmkckjjcegoiijjo",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Charts are injected into Amazon product pages; test chart width and touch targets on tablet and in a DeX window."},
  {name:"Return YouTube Dislike",publisher:"returnyoutubedislike.com (Anarios)",category:"Video",purpose:"Restores an estimated dislike count on YouTube videos.",store_url:"https://chromewebstore.google.com/detail/return-youtube-dislike/gebbhagfogifgggkldgodflihgfeippi",extension_id:"gebbhagfogifgggkldgodflihgfeippi",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Counts are estimates from archived data and extension-user votes. Test on youtube.com in Stellar."},
  {name:"Grammarly: AI Writing Assistant and Grammar Checker App",publisher:"Grammarly",category:"Writing",purpose:"Checks grammar, spelling, clarity and tone in web text fields.",store_url:"https://chromewebstore.google.com/detail/grammarly-ai-writing-assi/kbfnbcaeplbcioakkpcpgfkobkghlhen",extension_id:"kbfnbcaeplbcioakkpcpgfkobkghlhen",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Large extension with in-page overlays. Test suggestion popovers, sign-in and text-field handling with touch and keyboard."},
  {name:"Google Translate",publisher:"Google",category:"Language",purpose:"Translates highlighted text and words from the toolbar.",store_url:"https://chromewebstore.google.com/detail/google-translate/aapbdbdomjkkjkaonfhkkikfgjllcleb",extension_id:"aapbdbdomjkkjkaonfhkkikfgjllcleb",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Full-page translation is now a built-in browser feature; this extension covers selected-text translation."},
  {name:"OneTab",publisher:"OneTab Ltd",category:"Tab Management",purpose:"Converts open tabs into a single list to reduce clutter and memory use.",store_url:"https://chromewebstore.google.com/detail/onetab/chphlpgkkbolifaimnlloiipkdnihall",extension_id:"chphlpgkkbolifaimnlloiipkdnihall",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Tab lists are stored locally. Uninstalling the extension deletes its stored tabs — export before removing."},
  {name:"Session Buddy — Tab & Bookmark Manager",publisher:"Hansifer",category:"Tab Management",purpose:"Saves, restores and organises browsing sessions and collections of tabs.",store_url:"https://chromewebstore.google.com/detail/session-buddy-tab-bookmar/edacconmaakjimmfgnblocblbcdcpbko",extension_id:"edacconmaakjimmfgnblocblbcdcpbko",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Dashboard-heavy extension. Test session save/restore, search and collections at both tablet sizes."},
  {name:"JSON Viewer",publisher:"Dmytrii Lysak",category:"Developer Tools",purpose:"Formats and highlights JSON and JSONP in the browser.",store_url:"https://chromewebstore.google.com/detail/json-viewer/infiapocoodhkofhjboemkonbjboopbj",extension_id:"infiapocoodhkofhjboemkonbjboopbj",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"MV3 fork (Lysak/json-viewer) of the classic tulios JSON Viewer, whose original listing was removed. Disable other JSON formatters to avoid conflicts."},
  {name:"Zotero Connector",publisher:"Corporation for Digital Scholarship",category:"Research",purpose:"Saves references, PDFs and snapshots from web pages to your Zotero library.",store_url:"https://chromewebstore.google.com/detail/zotero-connector/ekhagklcjbdpajgpjgmbionohlpdbjgc",extension_id:"ekhagklcjbdpajgpjgmbionohlpdbjgc",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Test via the online-library route: save to zotero.org without the desktop app. The desktop helper (local app connection, citation insertion) cannot run on Android, so expect Partial unless the online save flow is clean."},
  {name:"GoFullPage - Full Page Screen Capture",publisher:"Full Page LLC",category:"Productivity",purpose:"Captures a full-page screenshot of the current page and exports it as PNG, JPEG or PDF.",store_url:"https://chromewebstore.google.com/detail/gofullpage-full-page-scre/fdpohaocaechififmbbbbbknoalclacl",extension_id:"fdpohaocaechififmbbbbbknoalclacl",verdict:"testing",tested_at:"Tablet 2560×1600 · DeX window 1366×768",notes:"Core-five acceptance extension. Capture and export are free; the premium editor is paid. Test long pages, inner scroll areas and export at both tablet sizes."}
];

const grid = document.getElementById("grid");
const searchEl = document.getElementById("search");
const categoryEl = document.getElementById("category");
const verdictEl = document.getElementById("verdict");
const countEl = document.getElementById("result-count");
const emptyEl = document.getElementById("empty");
const VERDICT_LABEL = {works:"Works",partial:"Partial",broken:"Broken",testing:"Testing"};

[...new Set(EXTENSIONS.map(e => e.category))].sort().forEach(cat => {
  const opt = document.createElement("option");
  opt.value = cat; opt.textContent = cat;
  categoryEl.appendChild(opt);
});

function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}

function card(e, i){
  const id = e.extension_id || "";
  const idBlock = id
    ? `<div class="id-row"><code id="extid-${i}">${esc(id)}</code><button class="btn btn-small" type="button" data-copy="${esc(id)}" data-status="status-${i}">Copy ID</button></div>
       <p class="copy-status" id="status-${i}" role="status" aria-live="polite"></p>
       <p class="id-help">Paste this ID into Chrome Web Store search, or open <code>chrome://<wbr>extensions</code> in Stellar (enable Developer mode if needed) and confirm the installed extension shows the same ID.</p>`
    : `<p class="id-help">ID: verify in store — search the Chrome Web Store for the exact name and publisher above.</p>`;
  return `<article class="card">
    <div class="card-top">
      <div><h3>${esc(e.name)}</h3><p class="publisher">by ${esc(e.publisher)}</p></div>
      <span class="badge badge-${esc(e.verdict)}">${esc(VERDICT_LABEL[e.verdict] || e.verdict)}</span>
    </div>
    <p class="purpose">${esc(e.purpose)}</p>
    <div class="meta"><span class="cat">${esc(e.category)}</span><span>Tested at: ${esc(e.tested_at)}</span></div>
    <p class="notes">${esc(e.notes)}</p>
    <div class="card-actions">
      <a class="btn btn-primary btn-small" href="${esc(e.store_url)}" target="_blank" rel="noopener noreferrer">Install from Chrome Web Store</a>
      <button class="btn btn-small" type="button" data-toggle="idpanel-${i}" aria-expanded="false" aria-controls="idpanel-${i}">Install by ID</button>
    </div>
    <div class="id-panel" id="idpanel-${i}" hidden>${idBlock}</div>
  </article>`;
}

function render(){
  const q = searchEl.value.trim().toLowerCase();
  const cat = categoryEl.value;
  const verdict = verdictEl.value;
  const list = EXTENSIONS.filter(e => {
    if (cat && e.category !== cat) return false;
    if (verdict && e.verdict !== verdict) return false;
    if (!q) return true;
    return [e.name,e.publisher,e.purpose,e.category,e.notes].join(" ").toLowerCase().includes(q);
  });
  grid.innerHTML = list.map(card).join("");
  emptyEl.hidden = list.length !== 0;
  countEl.textContent = list.length === EXTENSIONS.length
    ? `Showing all ${list.length} extensions`
    : `Showing ${list.length} of ${EXTENSIONS.length} extensions`;
}

grid.addEventListener("click", async (ev) => {
  const toggle = ev.target.closest("[data-toggle]");
  if (toggle) {
    const panel = document.getElementById(toggle.dataset.toggle);
    const open = panel.hidden;
    panel.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    return;
  }
  const copyBtn = ev.target.closest("[data-copy]");
  if (copyBtn) {
    const status = document.getElementById(copyBtn.dataset.status);
    try {
      await navigator.clipboard.writeText(copyBtn.dataset.copy);
      status.textContent = "Extension ID copied.";
    } catch {
      status.textContent = "Copy failed — select the ID text and copy it manually.";
    }
  }
});

function resetFilters(){ searchEl.value=""; categoryEl.value=""; verdictEl.value=""; render(); searchEl.focus(); }
document.getElementById("reset").addEventListener("click", resetFilters);
document.getElementById("empty-reset").addEventListener("click", resetFilters);
[searchEl, categoryEl, verdictEl].forEach(el => el.addEventListener("input", render));
render();
