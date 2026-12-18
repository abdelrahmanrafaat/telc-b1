/* Offline preparation controls. The timed test engine is in simulator.js. */
(() => {
  "use strict";
  const vocab = window.TELC_VOCAB;
  if (!vocab) return;
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;","\"":"&quot;","'":"&#39;"}[char]));
  const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} };

  let themeChoice = read("telc-theme-v1", null);
  function applyTheme() {
    const theme = themeChoice === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    $("#theme-toggle").setAttribute("aria-pressed", String(theme === "dark"));
    $("#theme-toggle").title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    $('meta[name="theme-color"]').content = theme === "dark" ? "#171c19" : "#e4d9d0";
  }
  $("#theme-toggle").addEventListener("click", () => {
    themeChoice = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    write("telc-theme-v1", themeChoice);
    applyTheme();
  });
  window.addEventListener("storage", event => {
    if (event.key === "telc-theme-v1" || event.key === null) {
      themeChoice = read("telc-theme-v1", null);
      applyTheme();
    }
  });
  applyTheme();

  const navigation = window.TELC_NAVIGATION = {
    current() {
      return new URL(location.protocol === "file:" && typeof history.state?.telcRoute === "string"
        ? history.state.telcRoute : location.href);
    },
    push(url) {
      if (url.href === this.current().href) return;
      // Chrome resets local-file zoom when the visible URL changes, even just its fragment.
      if (location.protocol === "file:") history.pushState({...history.state, telcRoute:url.href}, "", location.href);
      else history.pushState(null, "", url);
    },
  };

  let simulationLoad;
  function loadSimulation() {
    if (simulationLoad) return simulationLoad;
    simulationLoad = ["data/typed_papers.js", "data/card_text.js", "data/listening.js", "simulator.js"].reduce((ready, src) => ready.then(() => new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = `${src}?v=20261025-6`;
      script.onload = resolve;
      script.onerror = () => reject(new Error(`Could not load ${src}`));
      document.head.append(script);
    })), Promise.resolve());
    return simulationLoad;
  }

  function setPhase(name, scroll = true) {
    document.body.dataset.phase = name;
    if (name === "simulation") loadSimulation().catch(error => console.error(error));
    if (name !== "simulation") document.body.classList.remove("exam-focus");
    $("#preparation").hidden = name !== "preparation";
    $("#simulation").hidden = name !== "simulation";
    $$('[data-phase-button]').forEach(button => button.classList.toggle("active", button.dataset.phaseButton === name));
    if (scroll) window.scrollTo({top:0,behavior:"smooth"});
  }
  function phaseFromUrl() {
    const url = navigation.current();
    const phase = url.searchParams.get("phase");
    return phase === "simulation" || (!phase && url.hash === "#simulation") ? "simulation" : "preparation";
  }
  function navigatePhase(name) {
    const url = navigation.current();
    url.searchParams.set("phase", name);
    if (name === "simulation") {
      const test = $("#paper-select").value;
      const stage = $("#stage-select").value;
      if (test) url.searchParams.set("format", test);
      if (stage) url.searchParams.set("stage", stage);
    } else {
      url.searchParams.delete("format");
      url.searchParams.delete("stage");
    }
    url.hash = "";
    navigation.push(url);
    setPhase(name);
  }
  $$('[data-phase-button]').forEach(button => button.addEventListener("click", () => navigatePhase(button.dataset.phaseButton)));
  $$('[data-go-simulation]').forEach(button => button.addEventListener("click", () => navigatePhase("simulation")));
  setPhase(phaseFromUrl(), false);
  window.addEventListener("popstate", () => setPhase(phaseFromUrl(), false));

  // Vocabulary
  const oldWordGroups=new Set(["Connectors and logic","Time and amount","Grammar and reference","Test and notices","Work, study and people","Travel and services","Daily life and expression"]);
  const oldWords=vocab.words.filter(entry=>oldWordGroups.has(entry.group));
  const oldKnown=read("telc-known-v1",[]);
  const migratedKnown=oldKnown.map(id=>id.startsWith("w")?oldWords[Number(id.slice(1))-1]?.id:id).filter(Boolean);
  const revisedCards=new Set(["w023","w084","w127","w128","w139","w157","w180","w183","w184","w187","w188","w189","w190","w244","w248","w263","w264","w265","w273","w274","w283","v052","v058","v094","v095"]);
  const priorKnown=read("telc-known-v2",migratedKnown);
  let known = new Set(read("telc-known-v3",priorKnown.filter(id=>!revisedCards.has(id))));
  write("telc-known-v3",[...known]);
  let listType = "words";
  let vocabView = "cards";
  let cardIndex = 0;
  let revealed = false;
  const indexed = type => vocab[type].map((entry, index) => ({...entry, unit:Math.floor(index/(type === "words" ? 30 : 10))+1, index:index+1}));
  const termHtml = entry => `${entry.article ? `<span class="article-token" data-article="${escapeHtml(entry.article)}">${escapeHtml(entry.article)}</span> ` : ""}<span>${escapeHtml(entry.term)}</span>${entry.plural ? ' <small class="plural-marker">plural</small>' : ""}`;
  function filteredVocab() {
    const unit = $("#unit-filter").value;
    const group = $("#topic-filter").value;
    const query = $("#vocab-search").value.trim().toLocaleLowerCase("de");
    const unknownOnly = $("#unknown-only").checked;
    return indexed(listType).filter(entry => (unit === "all" || entry.unit === Number(unit)) && (group === "all" || entry.group === group) && (!unknownOnly || !known.has(entry.id)) && (!query || `${entry.article || ""} ${entry.term} ${entry.meaning} ${entry.example}`.toLocaleLowerCase("de").includes(query)));
  }
  function fillVocabFilters() {
    const unit = $("#unit-filter");
    if (unit.options.length === 1) for (let i=1;i<=10;i++) unit.add(new Option(`Day ${i}`,String(i)));
    const group = $("#topic-filter");
    group.innerHTML = '<option value="all">All topics</option>';
    [...new Set(vocab[listType].map(entry => entry.group))].forEach(name => group.add(new Option(name,name)));
  }
  function saveKnown() { write("telc-known-v3", [...known]); }
  function updateProgress() {
    $("#vocab-progress").textContent = `${known.size} of 400 marked known`;
    $("#vocab-progress-bar").style.width = `${known.size/400*100}%`;
  }
  function renderVocab() {
    updateProgress();
    $("#flashcard").dataset.kind = listType;
    const entries = filteredVocab();
    $("#vocab-empty").hidden = entries.length > 0;
    $("#flashcard").hidden = vocabView !== "cards" || !entries.length;
    $("#vocab-list").hidden = vocabView !== "list" || !entries.length;
    if (!entries.length) return;
    if (vocabView === "cards") {
      cardIndex = Math.max(0,Math.min(cardIndex,entries.length-1));
      const entry = entries[cardIndex];
      const card = `<div class="flashcard-body"><span class="flashcard-meta">Day ${entry.unit} · ${escapeHtml(entry.group)}</span><div class="flashcard-term" lang="de">${termHtml(entry)}</div>${revealed ? `<div class="flashcard-answer"><strong>${escapeHtml(entry.meaning)}</strong><p lang="de">${escapeHtml(entry.example)}</p></div>` : '<p class="flashcard-hint">Say the meaning aloud. Then reveal the example.</p>'}</div>`;
      const reviewActions = revealed ? `<button type="button" class="button button-secondary" data-card="again">Needs review</button><button type="button" class="button button-primary" data-card="known">I know this</button>` : `<button type="button" class="button button-primary" data-card="reveal">Reveal meaning</button>`;
      const navigation = `<button type="button" class="button button-quiet" data-card="previous" ${entries.length === 1 ? "disabled" : ""}>← Previous</button><button type="button" class="button button-quiet" data-card="next" ${entries.length === 1 ? "disabled" : ""}>Next →</button>`;
      $("#flashcard").innerHTML = `${card}<div class="flashcard-actions"><div class="flashcard-review-actions" role="group" aria-label="Review card">${reviewActions}</div><div class="flashcard-navigation" role="group" aria-label="Card navigation">${navigation}</div></div><div class="flashcard-counter">${cardIndex+1} of ${entries.length} shown · ${known.has(entry.id) ? "Marked known" : "Needs review"}</div>`;
    } else {
      $("#vocab-list").innerHTML = entries.map(entry => `<div class="vocab-row ${known.has(entry.id)?"known":""}"><span class="vocab-row-index">${String(entry.index).padStart(3,"0")}</span><span class="vocab-row-term" lang="de">${termHtml(entry)}</span><span class="vocab-row-meaning">${escapeHtml(entry.meaning)}</span><span class="vocab-row-example" lang="de">${escapeHtml(entry.example)}</span><button type="button" class="mark-button" data-mark="${entry.id}">${known.has(entry.id)?"Known ✓":"Mark known"}</button></div>`).join("");
    }
  }
  $("#flashcard").addEventListener("click", event => {
    const button = event.target.closest("[data-card]"); if (!button) return;
    const action = button.dataset.card;
    const entries = filteredVocab();
    const entry = entries[cardIndex]; if (!entry) return;
    if (action === "reveal") revealed = true;
    if (action === "known") {known.add(entry.id); saveKnown(); revealed = false; if (!$("#unknown-only").checked) cardIndex++;}
    if (action === "again") {known.delete(entry.id); saveKnown(); revealed = false; cardIndex++;}
    if (action === "previous") {revealed = false; cardIndex = (cardIndex - 1 + entries.length) % entries.length;}
    if (action === "next") {revealed = false; cardIndex = (cardIndex+1)%entries.length;}
    renderVocab();
  });
  $("#vocab-list").addEventListener("click", event => {
    const button = event.target.closest("[data-mark]"); if (!button) return;
    known.has(button.dataset.mark) ? known.delete(button.dataset.mark) : known.add(button.dataset.mark);
    saveKnown(); renderVocab();
  });
  $$('[data-list]').forEach(button => button.addEventListener("click", () => {
    listType = button.dataset.list; cardIndex=0; revealed=false; fillVocabFilters();
    $$('[data-list]').forEach(item => item.classList.toggle("active",item===button)); renderVocab();
  }));
  $$('[data-vocab-view]').forEach(button => button.addEventListener("click", () => {
    vocabView = button.dataset.vocabView;
    $$('[data-vocab-view]').forEach(item => item.classList.toggle("active",item===button)); renderVocab();
  }));
  ["unit-filter","topic-filter","vocab-search","unknown-only"].forEach(id => $("#"+id).addEventListener(id === "vocab-search" ? "input" : "change", () => {cardIndex=0;revealed=false;renderVocab();}));
  fillVocabFilters(); renderVocab();

  const responseCards = JSON.parse($("#response-card-data").textContent);
  const responseKnown = new Set(read("telc-response-known-v1", []));
  let responsePart = "writing";
  let responseIndex = 0;
  let responseRevealed = false;
  const responseEntries = () => responseCards[responsePart].filter(entry => !$("#response-review-only").checked || !responseKnown.has(entry.id));
  function renderResponse() {
    const entries = responseEntries();
    const card = $("#response-flashcard");
    card.hidden = !entries.length;
    $("#response-empty").hidden = entries.length > 0;
    if (!entries.length) { card.innerHTML = ""; return; }
    responseIndex = (responseIndex + entries.length) % entries.length;
    const entry = entries[responseIndex];
    card.dataset.kind = responsePart;
    const actions = responseRevealed
      ? '<button type="button" class="button button-secondary" data-response="again">Needs review</button><button type="button" class="button button-primary" data-response="known">I know this</button>'
      : '<button type="button" class="button button-primary" data-response="reveal">Reveal German</button>';
    card.innerHTML = `<div class="flashcard-body"><span class="flashcard-meta">${escapeHtml(entry.group)}</span><div class="flashcard-term" lang="en">${escapeHtml(entry.en)}</div>${responseRevealed ? `<div class="flashcard-answer" lang="de"><strong>${escapeHtml(entry.de)}</strong></div>` : ""}</div><div class="flashcard-actions"><div class="flashcard-review-actions" role="group" aria-label="Review sentence">${actions}</div><div class="flashcard-navigation" role="group" aria-label="Sentence navigation"><button type="button" class="button button-quiet" data-response="previous" ${entries.length === 1 ? "disabled" : ""}>← Previous</button><button type="button" class="button button-quiet" data-response="next" ${entries.length === 1 ? "disabled" : ""}>Next →</button></div></div><div class="flashcard-counter">${responseIndex + 1} of ${entries.length} · ${responseKnown.has(entry.id) ? "Marked known" : "Needs review"}</div>`;
  }
  $("#response-flashcard").addEventListener("click", event => {
    const action = event.target.closest("[data-response]")?.dataset.response;
    if (!action) return;
    const entries = responseEntries();
    const entry = entries[responseIndex];
    if (!entry) return;
    responseRevealed = action === "reveal";
    if (action === "previous") responseIndex--;
    if (action === "next") responseIndex++;
    if (action === "known" || action === "again") {
      if (action === "known") responseKnown.add(entry.id);
      else responseKnown.delete(entry.id);
      write("telc-response-known-v1", [...responseKnown]);
      if (action === "again" || !$("#response-review-only").checked) responseIndex++;
    }
    renderResponse();
  });
  $$("[data-response-part]").forEach(button => button.addEventListener("click", () => {
    responsePart = button.dataset.responsePart;
    responseIndex = 0;
    responseRevealed = false;
    $$("[data-response-part]").forEach(item => {
      item.classList.toggle("active", item === button);
      item.setAttribute("aria-pressed", String(item === button));
    });
    renderResponse();
  }));
  $("#response-review-only").addEventListener("change", () => {
    responseIndex = 0;
    responseRevealed = false;
    renderResponse();
  });
  renderResponse();

})();
