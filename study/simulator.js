/* Offline, part-by-part telc practice. Scoring covers verified objective items only. */
(() => {
  "use strict";
  const dataset = window.TELC_TYPED_PAPERS;
  if (!dataset) return;
  const papers = dataset.papers;
  for (const paper of papers) {
    const listening = window.TELC_LISTENING?.tests.find(test => test.pairedTestNumbers.includes(paper.number));
    if (listening) paper.sections.listening = {
      id:"listening", title:"Listening", mode:"listening", minutes:Math.max(30, Math.ceil(listening.parts.reduce((total, part) => total + part.endSeconds - part.startSeconds, 0) / 60)), test:listening,
      questions:listening.parts.flatMap(part => part.questions.map(question => ({...question, weight:part.number === 2 ? 2.5 : 5}))),
    };
  }
  const byId = Object.fromEntries(papers.map(paper => [paper.id, paper]));
  const partIds = ["reading1", "reading2", "reading3", "language1", "language2", "listening", "writing", "oralPrep", "speaking"];
  const writtenIds = partIds.slice(0, 5);
  const objectiveIds = [...writtenIds, "listening"];
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const esc = value => String(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[char]));
  const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} };
  const scoreText = value => Number.isInteger(value) ? String(value) : value.toFixed(1);
  const alphabet = (start, end) => Array.from({length:end.charCodeAt(0)-start.charCodeAt(0)+1}, (_, index) => String.fromCharCode(start.charCodeAt(0)+index));
  const wordCount = value => (value.trim().match(/\S+/g) || []).length;
  const legacyIds = {standard:"marianne", hungary:"mara"};
  const query = window.TELC_NAVIGATION.current().searchParams;

  function freshState() {
    return {answers:{}, drafts:{}, selfScores:{}, timers:{}, viewZoom:{}, stageId:"", checked:false, groupSize:2, listeningParts:{}, listeningPart:1};
  }
  const saved = read("telc-paper-progress-v2", {});
  const old = read("telc-simulation-v1", {});
  const progress = {};
  for (const paper of papers) {
    const previous = saved[paper.id];
    if (previous) {
      progress[paper.id] = {...freshState(), ...previous};
    } else {
      const legacyKey = paper.id === "marianne" ? "standard" : paper.id === "mara" ? "hungary" : paper.id;
      const previousPaper = old[legacyKey];
      progress[paper.id] = previousPaper ? {
        ...freshState(), answers:previousPaper.answers || {},
        drafts:previousPaper.writing || {}, selfScores:previousPaper.scores || {},
      } : freshState();
    }
    progress[paper.id].answers ||= {};
    progress[paper.id].drafts ||= {};
    progress[paper.id].selfScores ||= {};
    progress[paper.id].timers ||= {};
    progress[paper.id].viewZoom ||= {};
    progress[paper.id].listeningParts ||= {};
    if (paper.id === "tamara" && progress[paper.id].reading1Source !== "training-environment-v1") {
      for (let number = 1; number <= 5; number++) delete progress[paper.id].answers[number];
      progress[paper.id].reading1Source = "training-environment-v1";
      progress[paper.id].checked = false;
    }
    const listening = paper.sections.listening.test;
    const listeningId = listening?.id;
    if (listeningId && progress[paper.id].listeningSourceId !== listeningId) {
      progress[paper.id].checked = false;
      progress[paper.id].listeningSourceId = listeningId;
      progress[paper.id].listeningParts = {};
      progress[paper.id].listeningPart = 1;
      delete progress[paper.id].listeningTime;
      delete progress[paper.id].timers.listening;
      for (let number = 41; number <= 60; number++) delete progress[paper.id].answers[number];
    }
    if (listening && Number.isFinite(progress[paper.id].listeningTime)) {
      const time = progress[paper.id].listeningTime;
      const part = listening.parts.find(part => time >= part.startSeconds && time < part.endSeconds) || listening.parts[0];
      progress[paper.id].listeningPart = part.number;
      progress[paper.id].listeningParts[part.number] = Math.max(0, time - part.startSeconds);
      delete progress[paper.id].listeningTime;
    }
  }
  const persistedId = read("telc-selected-paper-v2", "petra");
  let paperId = legacyIds[query.get("format")] || query.get("format") || persistedId;
  if (!byId[paperId]) paperId = "petra";
  const currentPaper = () => byId[paperId];
  const state = () => progress[paperId];
  const currentSection = () => currentPaper().sections[state().stageId];
  const available = paper => partIds.filter(id => paper.sections[id].mode !== "unavailable");
  const enabledQuestions = section => (section.questions || []).filter(question => !question.disabled);
  const saveProgress = () => write("telc-paper-progress-v2", progress);
  saveProgress();
  const testNumber = paper => `Test ${String(paper.number).padStart(2, "0")}`;

  for (const paper of papers) {
    const item = new Option(testNumber(paper), paper.id);
    $("#paper-select").add(item);
  }
  $("#paper-select").value = paperId;
  function chooseFirstStage(paper, requested = query.get("stage")) {
    const normalized = requested === "reading" ? "reading1" : requested === "oral-prep" ? "oralPrep" : requested;
    if (normalized && paper.sections[normalized] && paper.sections[normalized].mode !== "unavailable") return normalized;
    return available(paper)[0];
  }
  if (!state().stageId || !currentPaper().sections[state().stageId] || currentPaper().sections[state().stageId].mode === "unavailable") state().stageId = chooseFirstStage(currentPaper());
  if (query.get("stage")) state().stageId = chooseFirstStage(currentPaper());

  function groupFor(section = currentSection()) {
    return writtenIds.includes(section.id) ? "written" : section.id;
  }
  function durationFor(group) {
    if (group === "written") {
      const minutes = writtenIds.reduce((total, id) => total + (currentPaper().sections[id].mode === "unavailable" ? 0 : currentPaper().sections[id].pace), 0);
      return minutes + 5;
    }
    if (group === "speaking" && paperId === "mara" && state().groupSize === 3) return 20;
    return currentPaper().sections[group].minutes;
  }
  function timerFor(group = groupFor()) {
    const existing = state().timers[group];
    if (existing && Number.isFinite(existing.remaining)) return existing;
    const initial = {remaining:durationFor(group) * 60, endAt:null};
    state().timers[group] = initial;
    return initial;
  }
  const remaining = timer => timer.endAt ? Math.max(0, Math.ceil((timer.endAt - Date.now()) / 1000)) : timer.remaining;
  const listeningPlayers = () => $$("audio[data-listening-part]");
  const selectedListeningAudio = () => $(`audio[data-listening-part="${state().listeningPart}"]`) || listeningPlayers()[0];
  function playListening(audio) {
    const errorMessage = $(".listening-error", audio.closest(".listening-player"));
    audio.play().catch(() => { errorMessage.hidden = false; });
  }
  function pauseTimer(group = groupFor()) {
    if (group === "listening") listeningPlayers().forEach(audio => audio.pause());
    const timer = timerFor(group);
    timer.remaining = remaining(timer);
    timer.endAt = null;
    saveProgress();
  }
  function positionReferencePanels() {
    const timer = $("#simulation .timer-panel");
    const top = (parseFloat(getComputedStyle(timer).top) || 0) + timer.offsetHeight + 10;
    $("#simulation").style.setProperty("--test-reference-top", `${top}px`);
  }
  new ResizeObserver(positionReferencePanels).observe($("#simulation .timer-panel"));
  function closeMore() {
    const menu = $("#practice-more");
    const restoreFocus = menu.open && menu.contains(document.activeElement);
    menu.open = false;
    if (restoreFocus) $("summary", menu).focus({preventScroll:true});
  }
  $("#practice-more").addEventListener("click", event => {
    if (event.target.closest("button")) closeMore();
  });
  document.addEventListener("click", event => {
    if (!event.target.closest("#practice-more")) closeMore();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && $("#practice-more").open) closeMore();
  });
  function setFocus(active) {
    document.body.classList.toggle("exam-focus", active);
    $("#focus-toggle").textContent = active ? "Exit focus" : "Focus";
    $("#focus-toggle").setAttribute("aria-pressed", String(active));
    positionReferencePanels();
  }
  $("#focus-toggle").addEventListener("click", () => setFocus(!document.body.classList.contains("exam-focus")));
  $('[data-phase-button="preparation"]').addEventListener("click", () => {
    setFocus(false);
    if (listeningPlayers().length) pauseTimer("listening");
  });
  window.addEventListener("pagehide", () => { if (listeningPlayers().length) pauseTimer("listening"); });
  function renderTimer() {
    const group = groupFor();
    const timer = timerFor(group);
    const seconds = remaining(timer);
    if (timer.endAt && seconds === 0) {
      timer.remaining = 0;
      timer.endAt = null;
      saveProgress();
    }
    const display = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
    $("#timer-display").classList.toggle("expired", seconds === 0);
    const status = seconds === 0 ? "Time is up." : !timer.endAt && seconds < durationFor(group) * 60 ? "Paused." : "";
    const startLabel = seconds < durationFor(group) * 60 ? "Resume" : "Start";
    const view = [
      ["#timer-display", {textContent:display}],
      ["#timer-status", {textContent:status, hidden:!status}],
      ["#timer-start", {textContent:startLabel, disabled:seconds === 0, hidden:Boolean(timer.endAt), ariaLabel:`${startLabel} ${group === "listening" ? "listening" : "timer"}`}],
      ["#timer-pause", {disabled:!timer.endAt, hidden:!timer.endAt}],
    ];
    for (const [selector, properties] of view) {
      const element = $(selector);
      for (const [property, value] of Object.entries(properties)) {
        if (element[property] !== value) element[property] = value;
      }
    }
  }
  $("#timer-start").addEventListener("click", () => {
    const timer = timerFor();
    if (remaining(timer) === 0 || timer.endAt) return;
    timer.endAt = Date.now() + timer.remaining * 1000;
    saveProgress(); setFocus(true); renderTimer();
    $("#timer-pause").focus({preventScroll:true});
    if (groupFor() === "listening") playListening(selectedListeningAudio());
  });
  $("#timer-pause").addEventListener("click", () => {
    pauseTimer(); renderTimer();
    $("#timer-start").focus({preventScroll:true});
  });
  $("#timer-reset").addEventListener("click", () => {
    if (groupFor() === "listening") {
      pauseTimer();
      state().listeningParts = {};
      state().listeningPart = 1;
      listeningPlayers().forEach(audio => { audio.currentTime = 0; });
    }
    state().timers[groupFor()] = {remaining:durationFor(groupFor()) * 60, endAt:null};
    saveProgress(); renderTimer();
  });
  setInterval(renderTimer, 500);

  function prose(text, language = "de") {
    return `<div class="source-prose" lang="${language}">${text.split(/\n\s*\n/).map(paragraph => `<p>${esc(paragraph).replace(/\n/g, "<br>")}</p>`).join("")}</div>`;
  }
  function markedPassage(text, section) {
    return `<div class="source-prose cloze-passage" lang="de">${text.split(/(\(\d{2}\))/g).map(chunk => {
      const match = /^\((\d{2})\)$/.exec(chunk);
      if (match) {
        const question = section.questions.find(item => item.number === Number(match[1]));
        return `<span class="gap-marker ${question?.disabled ? "unusable" : ""}">${esc(chunk)}</span>`;
      }
      return esc(chunk).replace(/\n/g, "<br>");
    }).join("")}</div>`;
  }
  function answerLabel(section, question) {
    if (section.mode === "listening") return question.answer === "r" ? "Richtig" : "Falsch";
    if (section.mode === "headlines") return `${question.answer} · ${section.headlines[question.answer.charCodeAt(0) - 97]}`;
    if (section.mode === "multiple") return `${question.answer} · ${question.choices[question.answer.charCodeAt(0) - 97]}`;
    if (section.mode === "notices") return question.answer === "x" ? "x · no matching notice" : `${question.answer} · ${section.notices[question.answer.charCodeAt(0) - 97]}`;
    if (section.mode === "noticeCards" && question.answer === "x") return "x · no matching notice";
    if (section.mode === "cloze" && section.choices) return `${question.answer} · ${section.choices[question.number - section.first][question.answer.charCodeAt(0) - 97]}`;
    if (section.bank) return `${question.answer} · ${section.bank[question.answer.charCodeAt(0) - 97]}`;
    return question.answer;
  }
  function feedback(section, question) {
    if (question.disabled) return `<p class="item-disabled">Disabled: ${esc(question.disabled)}</p>`;
    if (!state().checked) return "";
    const chosen = state().answers[question.number];
    return `<p class="item-feedback ${chosen === question.answer ? "correct" : "wrong"}">${chosen === question.answer ? "Correct." : `Correct: ${esc(answerLabel(section, question))}${chosen ? ` · Your answer: ${esc(chosen)}` : " · No answer selected"}`}${question.answerNote ? ` <span>${esc(question.answerNote)}</span>` : ""}</p>`;
  }
  function selectAnswer(section, question, options, showText = false) {
    const chosen = state().answers[question.number] || "";
    return `<label class="answer-select-label" for="answer-${question.number}">Your answer · ${question.number}</label><select id="answer-${question.number}" data-answer="${question.number}" aria-label="Answer ${question.number}" ${question.disabled ? "disabled" : ""}><option value="">Choose…</option>${options.map((option, index) => `<option value="${esc(option)}" ${chosen === option ? "selected" : ""}>${esc(option)}${showText ? ` · ${esc(section.mode === "headlines" ? section.headlines[index] : section.mode === "notices" && option !== "x" ? section.notices[index].slice(0, 58) : section.bank ? section.bank[index] : "")}` : ""}</option>`).join("")}</select>${feedback(section, question)}`;
  }
  function radioAnswers(section, question, options) {
    if (question.disabled) return feedback(section, question);
    return `<div class="radio-options">${options.map((option, index) => {
      const letter = "abc"[index];
      return `<label class="radio-option"><input type="radio" name="q${question.number}" value="${letter}" data-answer="${question.number}" ${state().answers[question.number] === letter ? "checked" : ""}><span class="option-letter">${letter}</span><span>${esc(option)}</span></label>`;
    }).join("")}</div>${feedback(section, question)}`;
  }
  function updateUsedChoices() {
    const used = new Map();
    for (const question of enabledQuestions(currentSection())) {
      const answer = state().answers[question.number];
      if (answer) used.set(answer, [...(used.get(answer) || []), question.number]);
    }
    $$("[data-match-choice]", $("#task-content")).forEach(choice => {
      const questions = used.get(choice.dataset.matchChoice) || [];
      choice.classList.toggle("is-used", questions.length > 0);
      const status = questions.length ? `Selected for question${questions.length > 1 ? "s" : ""} ${questions.join(", ")}` : "";
      choice.setAttribute("title", status);
      if (status) choice.setAttribute("aria-description", status);
      else choice.removeAttribute("aria-description");
    });
  }
  function renderHeadlines(section) {
    const bank = `<div class="headline-bank"><h3>Headlines a–j</h3><ol>${section.headlines.map((heading, index) => `<li data-match-choice="${"abcdefghij"[index]}"><strong>${"abcdefghij"[index]}</strong><span lang="de">${esc(heading)}</span></li>`).join("")}</ol></div>`;
    const texts = `<div class="text-stack">${section.texts.map((text, index) => {
      const question = section.questions[index];
      return `<article class="text-question"><h3>Text ${question.number}</h3>${prose(text)}${selectAnswer(section, question, alphabet("a", "j"), true)}</article>`;
    }).join("")}</div>`;
    return `<div class="typed-layout">${bank}${texts}</div>`;
  }
  function renderMultiple(section) {
    const questions = `<div class="question-stack">${section.questions.map(question => `<article class="choice-question"><fieldset class="choice-group"><legend lang="de">${question.number}. ${esc(question.prompt)}</legend>${radioAnswers(section, question, question.choices)}</fieldset></article>`).join("")}</div>`;
    return `<div class="reading-layout"><article class="passage-card"><h3>Reading passage</h3>${prose(section.passage)}</article>${questions}</div>`;
  }
  function renderNotices(section) {
    const situations = `<div class="question-stack">${section.questions.map((question, index) => `<article class="text-question"><h3>Situation ${question.number}</h3><p lang="de">${esc(section.situations[index])}</p>${selectAnswer(section, question, [...alphabet("a", "l"), "x"])}</article>`).join("")}</div>`;
    const notices = `<div class="notice-bank"><h3>Notices a–l</h3>${section.notices.map((notice, index) => `<article data-match-choice="${"abcdefghijkl"[index]}"><strong>${"abcdefghijkl"[index]}</strong><p lang="de">${esc(notice)}</p></article>`).join("")}</div>`;
    return `<div class="notice-layout">${notices}${situations}</div>`;
  }
  function renderCloze(section) {
    const passage = `<article class="passage-card"><h3>Complete the letter</h3>${markedPassage(section.passage, section)}</article>`;
    const choices = `<div class="question-stack">${section.bank ? `<div class="word-bank"><h3>Word bank a–o</h3><ol>${section.bank.map((word, index) => `<li data-match-choice="${"abcdefghijklmno"[index]}"><strong>${"abcdefghijklmno"[index]}</strong><span>${esc(word)}</span></li>`).join("")}</ol></div>` : ""}${section.questions.map(question => `<article class="choice-question"><fieldset class="choice-group"><legend>Gap ${question.number}</legend>${section.choices ? radioAnswers(section, question, section.choices[question.number - section.first]) : question.disabled ? feedback(section, question) : selectAnswer(section, question, alphabet("a", "o"), true)}</fieldset></article>`).join("")}</div>`;
    return `<div class="reading-layout cloze-layout">${passage}${choices}</div>`;
  }
  function images(paths, title) {
    return `<div class="source-images">${paths.map((path, index) => `<figure><figcaption>${esc(title)} · source card ${index + 1} of ${paths.length}</figcaption>${cardImage(path, `${title}, source card ${index + 1}`)}</figure>`).join("")}</div>`;
  }
  const cardTextMeasure = document.createElement("canvas").getContext("2d");
  cardTextMeasure.font = "400 100px Arial";
  cardTextMeasure.fontKerning = "none";
  function cardImage(path, description, lazy = true) {
    const original = window.TELC_CARD_TEXT?.[path];
    const [left, top, cropWidth, cropHeight] = original?.crop || [0, 0, 1, 1];
    const region = ([x, y, width, height, ...rest]) => [(x - left) / cropWidth, (y - top) / cropHeight, width / cropWidth, height / cropHeight, ...rest];
    const layer = original && {...original, aspect:original.aspect * cropHeight / cropWidth,
      words:original.words.map(region), choices:Object.fromEntries(Object.entries(original.choices || {}).map(([letter, box]) => [letter, region(box)]))};
    const heights = original?.words.map(word => word[3]).sort((a, b) => a - b);
    const readableWidth = original?.crop ? Math.max(260, 22 * cropWidth / (original.aspect * heights[Math.floor(heights.length / 2)])) : null;
    const imageStyle = original?.crop ? ` style="position:absolute;width:${100 / cropWidth}%;left:${-left / cropWidth * 100}%;top:${-top / cropHeight * 100}%"` : "";
    const words = layer ? layer.words.map(([x, y, width, height, word, angle]) => {
      const fontSize = (height * layer.aspect * 100).toFixed(3);
      const scaleX = width / (height * layer.aspect * cardTextMeasure.measureText(word).width / 100);
      const transform = `${angle ? `rotate(${angle}deg) ` : ""}scaleX(${scaleX})`;
      return `<span class="card-text-word" style="left:${(x * 100).toFixed(3)}%;top:${(y * 100).toFixed(3)}%;width:${(width / scaleX * 100).toFixed(3)}%;height:${(height * 100).toFixed(3)}%;font-size:${fontSize}cqw;transform:${transform}">${esc(word)} </span>`;
    }).join("") : "";
    const strikes = Object.entries(layer?.choices || {}).map(([letter, [x, y, width, height]]) => `<svg class="choice-strike" data-match-choice="${letter}" style="left:${x * 100}%;top:${y * 100}%;width:${width * 100}%;height:${height * 100}%" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="${path.endsWith("-headlines.webp") ? "M 1 50 L 99 50" : "M 3 94 L 97 6"}" vector-effect="non-scaling-stroke"/></svg>`).join("");
    return `<div class="source-image-scroll"><div class="card-image${original?.crop ? " is-cropped" : ""}"${layer ? ` style="aspect-ratio:1 / ${layer.aspect}${readableWidth ? `;--card-readable-width:${readableWidth}px` : ""}"` : ""}><img src="${esc(path)}"${imageStyle} alt="${layer ? "" : esc(description)}" loading="${lazy ? "lazy" : "eager"}" draggable="false">${layer ? `<div class="card-text-layer" lang="de">${words}</div>` : ""}${strikes}</div></div>`;
  }
  function renderHeadlineCards(section) {
    const zoom = Boolean(state().viewZoom[section.id]);
    const bank = `<aside class="headline-bank image-headline-bank"><h3>Headlines a–j</h3>${cardImage(section.headlinesImage, "Printed headline choices a to j", false)}</aside>`;
    const texts = `<div class="text-stack">${section.questions.map(question => `<article class="text-question image-question"><h3>Text ${question.number}</h3>${cardImage(question.card, `Printed German text for question ${question.number}`)}${selectAnswer(section, question, alphabet("a", "j"))}</article>`).join("")}</div>`;
    return `<div class="image-card-layout headline-card-layout ${zoom ? "is-zoomed" : ""}">${bank}${texts}</div>`;
  }
  function compactAnswers(section, question) {
    return `<fieldset class="compact-answer"><legend>Answer ${question.number}</legend><div class="compact-options">${"abc".split("").map(letter => `<label><input type="radio" name="q${question.number}" value="${letter}" data-answer="${question.number}" ${state().answers[question.number] === letter ? "checked" : ""}><span>${letter}</span></label>`).join("")}</div>${feedback(section, question)}</fieldset>`;
  }
  function renderMultipleCards(section) {
    const zoom = Boolean(state().viewZoom[section.id]);
    const passage = `<article class="passage-card image-passage"><h3>Reading passage</h3>${cardImage(section.passageImage, "Printed reading passage for questions 6 to 10", false)}</article>`;
    const questions = `<div class="question-stack">${section.questions.map(question => `<article class="choice-question image-question"><h3>Question ${question.number}</h3>${cardImage(question.card, `Printed question ${question.number} and choices a, b, c`)}${compactAnswers(section, question)}</article>`).join("")}</div>`;
    return `<div class="image-card-layout multiple-card-layout ${zoom ? "is-zoomed" : ""}">${passage}${questions}</div>`;
  }
  function renderNoticeCards(section) {
    const zoom = Boolean(state().viewZoom[section.id]);
    const note = section.contextNote ? `<p class="task-note" lang="de">${esc(section.contextNote)}</p>` : "";
    const board = `<aside class="passage-card image-notice-bank"><h3>Notices a–l</h3>${cardImage(section.noticeImage, "Printed notices a to l for situations 11 to 20", false)}${note}</aside>`;
    const situations = `<div class="text-stack">${section.questions.map(question => `<article class="text-question image-question"><h3>Situation ${question.number}</h3>${cardImage(question.card, `Printed situation ${question.number}`)}${selectAnswer(section, question, [...alphabet("a", "l"), "x"])}</article>`).join("")}</div>`;
    return `<div class="image-card-layout notice-card-layout ${zoom ? "is-zoomed" : ""}">${board}${situations}</div>`;
  }
  function renderGrammarCards(section) {
    const zoom = Boolean(state().viewZoom[section.id]);
    const letter = `<article class="passage-card image-passage"><h3>Complete the letter</h3>${cardImage(section.letterImage, "Printed letter with gaps 21 to 30", false)}</article>`;
    const questions = `<div class="question-stack">${section.questions.map(question => `<article class="choice-question image-question"><h3>Gap ${question.number}</h3>${cardImage(question.card, `Printed options a, b, c for gap ${question.number}`)}${compactAnswers(section, question)}</article>`).join("")}</div>`;
    return `<div class="image-card-layout grammar-card-layout ${zoom ? "is-zoomed" : ""}">${letter}${questions}</div>`;
  }
  function renderWordBankCards(section) {
    const zoom = Boolean(state().viewZoom[section.id]);
    const letter = `<article class="passage-card image-passage"><h3>Complete the letter</h3>${cardImage(section.letterImage, "Printed letter with gaps 31 to 40", false)}</article>`;
    const bank = `<div class="word-bank word-bank-typed"><h3>Word bank a–o</h3><ol>${section.bank.map((word, index) => `<li data-match-choice="${"abcdefghijklmno"[index]}"><strong>${"abcdefghijklmno"[index]}</strong><span lang="de">${esc(word)}</span></li>`).join("")}</ol></div>`;
    const answers = `<div class="word-bank-answer-grid">${section.questions.map(question => `<div class="inline-answer-item">${selectAnswer(section, question, alphabet("a", "o"), true)}</div>`).join("")}</div>`;
    const source = `<details class="bank-source"><summary>Printed word bank</summary>${cardImage(section.bankImage, "Printed word bank a to o")}</details>`;
    return `<div class="image-card-layout word-bank-card-layout ${zoom ? "is-zoomed" : ""}">${letter}<aside class="word-bank-card-panel">${bank}${answers}${source}</aside></div>`;
  }
  function writingTask(task) {
    const draft = state().drafts[task.id] || "";
    const incoming = task.incoming ? `<div class="incoming-letter"><h4>Incoming message</h4>${prose(task.incoming)}</div>` : "";
    const instructions = task.promptText ? `<div class="incoming-letter"><h4>Task instructions</h4>${prose(task.promptText)}</div>` : "";
    return `<section class="writing-task"><div class="prompt-card"><h3>${esc(task.label)}</h3><p lang="de">${esc(task.situation)}</p>${incoming}${instructions}<p class="prompt-intro">Cover these points:</p><ol>${task.points.map(point => `<li>${esc(point)}</li>`).join("")}</ol></div><div class="writing-area"><label for="draft-${esc(task.id)}">Write your answer in German</label><textarea id="draft-${esc(task.id)}" data-draft="${esc(task.id)}" lang="de" spellcheck="true" placeholder="Start with a suitable greeting. Cover each requested point and close naturally.">${esc(draft)}</textarea><span class="word-count" data-word-count="${esc(task.id)}">${wordCount(draft)} words${task.minWords ? ` · source minimum ${task.minWords}` : ""}</span></div></section>`;
  }
  function ratingSelect(id, label) {
    const selected = String(state().selfScores[id] ?? "");
    return `<label>${esc(label)}<select data-self-score="${esc(id)}"><option value="">Choose a level</option>${[[5, "A · 5"], [3, "B · 3"], [1, "C · 1"], [0, "D · 0"]].map(([value, name]) => `<option value="${value}" ${selected === String(value) ? "selected" : ""}>${name}</option>`).join("")}</select></label>`;
  }
  function numberScore(id, label, max) {
    const value = state().selfScores[id] ?? "";
    return `<label>${esc(label)} <span>0–${max}</span><input type="number" min="0" max="${max}" step="1" inputmode="numeric" data-self-score="${esc(id)}" value="${esc(value)}"></label>`;
  }
  function renderWriting(section) {
    const source = section.images ? `<details class="original-prompt"><summary>Original page for reference</summary>${images(section.images, "Writing prompt")}</details>` : "";
    const selfRate = paperId === "mara"
      ? `${numberScore("writeLetter", "Task 1 estimate", 45)}${numberScore("writeShort", "Task 2 estimate", 30)}`
      : `${ratingSelect("writeTask", "Task completion")}${ratingSelect("writeFlow", "Communication")}${ratingSelect("writeAccuracy", "Accuracy")}`;
    return `${section.tasks.map(writingTask).join("")}${source}<div class="checklist"><label><input type="checkbox"> I covered every requested point with a concrete detail.</label><label><input type="checkbox"> My greeting, opening and closing fit the recipient.</label><label><input type="checkbox"> I checked verb position, tenses and useful linking words.</label></div><div class="self-score"><h3>Optional self estimate</h3><div class="self-score-grid">${selfRate}</div><p>${paperId === "mara" ? "Estimate the 45-point letter and 30-point email separately." : "For each criterion, A = 5, B = 3, C = 1 and D = 0. Multiply the three choices by 3 for a rough 45-point estimate."} These estimates do not affect your scored question subtotal.</p></div>`;
  }
  function renderOralPrep(section) {
    const notes = state().drafts.oralNotes || "";
    return `<p class="task-note">For ${esc(section.topic)}, write keywords: one reason, one personal example and two questions for your partner.</p><details class="original-prompt"><summary>Speaking cards</summary>${images(section.images, "Speaking preparation")}</details><div class="writing-area"><label for="oral-notes">Your preparation notes</label><textarea id="oral-notes" data-draft="oralNotes" lang="de" placeholder="Keywords are enough; avoid writing a script.">${esc(notes)}</textarea></div>`;
  }
  function renderSpeaking(section) {
    const groupSize = paperId === "mara" ? `<label class="group-size">Number of candidates <select data-group-size><option value="2" ${state().groupSize === 3 ? "" : "selected"}>2 · 15 minutes</option><option value="3" ${state().groupSize === 3 ? "selected" : ""}>3 · 20 minutes</option></select></label>` : "";
    return `<p class="task-note">If you practice alone, speak aloud and record your answer.</p>${groupSize}<details class="original-prompt" open><summary>Speaking cards</summary>${images(section.images, "Speaking task")}</details><div class="checklist"><label><input type="checkbox"> I asked my partner questions and reacted to the replies.</label><label><input type="checkbox"> I gave an opinion, a reason and a personal example.</label><label><input type="checkbox"> We agreed on a plan and responsibilities.</label></div><div class="self-score"><h3>Optional speaking estimate</h3><div class="self-score-grid">${numberScore("speak1", "Introduction", 15)}${numberScore("speak2", "Discussion", 30)}${numberScore("speak3", "Planning", 30)}</div><p>Speaking has 75 possible points. This is only your own estimate.</p></div>`;
  }

  function renderListening(section) {
    const test = section.test;
    return `<div class="listening-parts">${test.parts.map(part => `<section class="listening-part">
        <div class="listening-part-head"><h3 id="listening-part-${part.number}">Teil ${part.number}</h3><p class="listening-repeat">${part.number === 1 ? "Einmal hören" : "Zweimal hören"} · 25 points</p></div>
        <div class="listening-player"><audio data-listening-part="${part.number}" controls preload="none" src="${esc(part.audio)}" aria-labelledby="listening-part-${part.number}"></audio><p class="listening-error" hidden>Audio could not load. Check your connection and try again.</p></div>
        ${part.questions.map(question => `<fieldset class="listening-question"><legend lang="de"><span>${question.number}.</span> ${esc(question.statement)}</legend><div class="compact-options">${[["r", "Richtig"], ["f", "Falsch"]].map(([value, label]) => `<label><input type="radio" name="q${question.number}" data-answer="${question.number}" value="${value}" ${state().answers[question.number] === value ? "checked" : ""}><span>${label}</span></label>`).join("")}</div>${feedback(section, question)}${state().checked && question.en ? `<p class="listening-translation" lang="en">${esc(question.en)}</p>` : ""}${state().checked && question.evidence ? `<blockquote class="listening-evidence" lang="de" aria-label="Transcript excerpt for question ${question.number}">${esc(question.evidence.de)}</blockquote>` : ""}</fieldset>`).join("")}
        ${state().checked && part.transcript ? `<details class="listening-review listening-transcript"><summary>Full transcript</summary><h5>Deutsch</h5>${prose(part.transcript.de)}<h5>English</h5>${prose(part.transcript.en, "en")}</details>` : ""}
      </section>`).join("")}</div>`;
  }
  function mountListening() {
    const record = state();
    const testId = paperId;
    listeningPlayers().forEach(audio => {
      const part = audio.dataset.listeningPart;
      const errorMessage = $(".listening-error", audio.closest(".listening-player"));
      let lastStored = Math.floor(record.listeningParts[part] || 0);
      const savePosition = () => {
        record.listeningParts[part] = audio.ended ? 0 : audio.currentTime;
        saveProgress();
      };
      audio.addEventListener("loadedmetadata", () => {
        const target = record.listeningParts[part] || 0;
        if (target) audio.currentTime = Math.min(target, Math.max(0, audio.duration - .1));
      }, {once:true});
      audio.addEventListener("play", () => {
        if (paperId !== testId || currentSection().mode !== "listening") { audio.pause(); return; }
        listeningPlayers().forEach(other => { if (other !== audio) other.pause(); });
        record.listeningPart = Number(part);
        if (!record.checked) {
          const timer = timerFor("listening");
          if (!timer.endAt && remaining(timer) > 0) timer.endAt = Date.now() + timer.remaining * 1000;
        }
        saveProgress(); renderTimer();
      });
      audio.addEventListener("pause", () => {
        const timer = record.timers.listening;
        if (timer && !listeningPlayers().some(player => !player.paused)) {
          timer.remaining = remaining(timer);
          timer.endAt = null;
        }
        savePosition();
      });
      audio.addEventListener("timeupdate", () => {
        const second = Math.floor(audio.currentTime);
        if (Math.abs(second - lastStored) < 2) return;
        lastStored = second;
        savePosition();
      });
      audio.addEventListener("seeked", savePosition);
      audio.addEventListener("ended", savePosition);
      audio.addEventListener("error", () => { errorMessage.hidden = false; });
    });
  }

  const instructions = {
    reading1:"Match each of the five texts to one heading. You may use each heading once.",
    reading2:"Read the passage and choose a, b or c for each question.",
    reading3:"Match each situation to a notice. Use x when none fits; each notice can be used once.",
    language1:"Complete the gaps in the letter with the best of the three options.",
    language2:"Complete the letter using the word bank. Each word can be used once.",
    listening:"Listen and mark each statement Richtig or Falsch. The recording includes the reading pauses and repetitions.",
    writing:"Write in German under the timer. Cover every requested point.",
    oralPrep:"Use the preparation time to plan ideas, examples and questions.",
    speaking:"Speak through all three parts. Ask and respond, rather than reading a script.",
  };
  function renderTask(section) {
    if (section.mode === "listening") return renderListening(section);
    if (section.mode === "headlines") return renderHeadlines(section);
    if (section.mode === "multiple") return renderMultiple(section);
    if (section.mode === "notices") return renderNotices(section);
    if (section.mode === "cloze") return renderCloze(section);
    if (section.mode === "headlineCards") return renderHeadlineCards(section);
    if (section.mode === "multipleCards") return renderMultipleCards(section);
    if (section.mode === "noticeCards") return renderNoticeCards(section);
    if (section.mode === "grammarCards") return renderGrammarCards(section);
    if (section.mode === "wordBankCards") return renderWordBankCards(section);
    if (section.mode === "writing") return renderWriting(section);
    if (section.mode === "speaking" && section.id === "oralPrep") return renderOralPrep(section);
    if (section.mode === "speaking") return renderSpeaking(section);
    return `<p class="item-disabled">${esc(section.reason || "This part is unavailable.")}</p>`;
  }
  function renderStagePicker() {
    $("#stage-select").innerHTML = partIds.map(id => {
      const section = currentPaper().sections[id];
      const disabled = section.mode === "unavailable";
      return `<option value="${id}" ${disabled ? `disabled title="${esc(section.reason)}"` : ""}>${esc(section.title)}${disabled ? " · unavailable" : ""}</option>`;
    }).join("");
    $("#stage-select").value = state().stageId;
  }
  function renderStage() {
    closeMore();
    listeningPlayers().forEach(audio => audio.pause());
    const section = currentSection();
    const availableIds = available(currentPaper());
    $("#stage-title").textContent = section.title;
    $("#stage-instructions").textContent = instructions[section.id] || "";
    $("#score-button").textContent = section.mode === "listening" ? "Show answers" : "Check my answers";
    $("#task-content").innerHTML = renderTask(section);
    updateUsedChoices();
    if (section.mode === "listening") mountListening();
    renderStagePicker();
    const zoom = Boolean(state().viewZoom[section.id]);
    $("#image-zoom").hidden = !$(".image-card-layout", $("#task-content"));
    $("#image-zoom").setAttribute("aria-pressed", String(zoom));
    $("#image-zoom").textContent = zoom ? "Fit cards" : "Enlarge text";
    const index = availableIds.indexOf(section.id);
    $("#stage-next").hidden = index === availableIds.length - 1;
    renderTimer();
  }
  function hideResults() {
    state().checked = false;
    $("#results-panel").hidden = true;
    $("#score-result").innerHTML = "";
  }
  function renderPaper() {
    $("#paper-select").value = paperId;
    renderStage();
    if (state().checked) renderScoreResult(); else hideResults();
  }
  function stageAddress(stageId = state().stageId) {
    const url = window.TELC_NAVIGATION.current();
    url.searchParams.set("phase", "simulation");
    url.searchParams.set("format", paperId);
    url.searchParams.set("stage", stageId);
    url.hash = "";
    return url;
  }
  function updateAddress() {
    window.TELC_NAVIGATION.push(stageAddress());
  }
  function restoreAddress() {
    const route = window.TELC_NAVIGATION.current().searchParams;
    const requestedId = legacyIds[route.get("format")] || route.get("format");
    const nextId = byId[requestedId] ? requestedId : paperId;
    const nextPaper = byId[nextId];
    const savedStage = progress[nextId].stageId;
    const savedSection = nextPaper.sections[savedStage];
    const requestedStage = route.get("stage");
    const nextStage = requestedStage ? chooseFirstStage(nextPaper, requestedStage)
      : savedSection && savedSection.mode !== "unavailable" ? savedStage : available(nextPaper)[0];
    if (nextId === paperId && nextStage === state().stageId) return;
    const paperChanged = nextId !== paperId;
    if (paperChanged || groupFor() !== groupFor(nextPaper.sections[nextStage])) pauseTimer();
    paperId = nextId;
    state().stageId = nextStage;
    if (paperChanged) {
      setFocus(false);
      write("telc-selected-paper-v2", paperId);
    }
    saveProgress(); renderPaper();
  }
  window.addEventListener("popstate", restoreAddress);
  function selectStage(id) {
    const section = currentPaper().sections[id];
    if (!section || section.mode === "unavailable") return;
    const priorGroup = groupFor();
    const nextGroup = groupFor(section);
    if (priorGroup !== nextGroup) pauseTimer(priorGroup);
    state().stageId = id;
    saveProgress(); updateAddress(); renderStage();
    $(".timer-panel").scrollIntoView({behavior:"smooth", block:"start"});
  }
  $("#stage-select").addEventListener("change", event => selectStage(event.target.value));
  $("#score-result").addEventListener("click", event => {
    const link = event.target.closest("[data-result-stage]");
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    selectStage(link.dataset.resultStage);
    $("#stage-select").focus({preventScroll:true});
  });
  $("#stage-next").addEventListener("click", () => {
    const ids = available(currentPaper());
    const next = ids[ids.indexOf(state().stageId) + 1];
    if (next) selectStage(next);
  });
  $("#paper-select").addEventListener("change", event => {
    const previousStage = state().stageId;
    pauseTimer(); setFocus(false);
    paperId = event.target.value;
    if (!byId[paperId]) return;
    if (previousStage === "listening" && currentPaper().sections.listening.mode === "listening") {
      state().stageId = "listening";
    } else if (!state().stageId || !currentPaper().sections[state().stageId] || currentPaper().sections[state().stageId].mode === "unavailable") {
      state().stageId = available(currentPaper())[0];
    }
    write("telc-selected-paper-v2", paperId);
    saveProgress(); updateAddress(); renderPaper();
  });

  $("#task-content").addEventListener("change", event => {
    const control = event.target;
    if (control.matches("[data-answer]")) {
      const number = control.dataset.answer;
      if (control.value) state().answers[number] = control.value;
      else delete state().answers[number];
      updateUsedChoices();
      hideResults();
      $$(".item-feedback, .listening-translation, .listening-evidence, .listening-review", $("#task-content")).forEach(item => item.remove());
      saveProgress();
    }
    if (control.matches("[data-self-score]")) {
      state().selfScores[control.dataset.selfScore] = control.value;
      hideResults();
      saveProgress();
    }
    if (control.matches("[data-group-size]")) {
      pauseTimer("speaking");
      state().groupSize = Number(control.value);
      state().timers.speaking = {remaining:durationFor("speaking") * 60, endAt:null};
      saveProgress(); renderTimer();
    }
  });
  $("#image-zoom").addEventListener("click", event => {
    const button = event.currentTarget;
    const sectionId = currentSection().id;
    const zoom = !state().viewZoom[sectionId];
    state().viewZoom[sectionId] = zoom;
    button.setAttribute("aria-pressed", String(zoom));
    button.textContent = zoom ? "Fit cards" : "Enlarge text";
    $(".image-card-layout", $("#task-content")).classList.toggle("is-zoomed", zoom);
    saveProgress();
  });
  $("#task-content").addEventListener("input", event => {
    const control = event.target;
    if (control.matches("[data-draft]")) {
      const id = control.dataset.draft;
      state().drafts[id] = control.value;
      hideResults();
      saveProgress();
      const count = $(`[data-word-count="${id}"]`);
      const task = currentSection().tasks?.find(item => item.id === id);
      if (count) count.textContent = `${wordCount(control.value)} words${task?.minWords ? ` · source minimum ${task.minWords}` : ""}`;
    }
    if (control.matches("[data-self-score]")) {
      state().selfScores[control.dataset.selfScore] = control.value;
      hideResults();
      saveProgress();
    }
  });

  function numeric(id, max) {
    const raw = state().selfScores[id];
    if (raw === undefined || raw === "") return null;
    const value = Number(raw);
    return Number.isFinite(value) && value >= 0 && value <= max ? value : null;
  }
  function selfEstimates() {
    const writing = currentPaper().sections.writing;
    let writingValue = null;
    if (writing.mode !== "unavailable") {
      if (paperId === "mara") {
        const first = numeric("writeLetter", 45), second = numeric("writeShort", 30);
        if (first !== null && second !== null && wordCount(state().drafts.letter || "") && wordCount(state().drafts.shortEmail || "")) writingValue = first + second;
      } else {
        const parts = [numeric("writeTask", 5), numeric("writeFlow", 5), numeric("writeAccuracy", 5)];
        if (parts.every(item => item !== null) && wordCount(state().drafts.email || "")) writingValue = 3 * parts.reduce((a, b) => a + b, 0);
      }
    }
    const speaking = currentPaper().sections.speaking;
    const speakParts = [numeric("speak1", 15), numeric("speak2", 30), numeric("speak3", 30)];
    const speakingValue = speaking.mode !== "unavailable" && speakParts.every(item => item !== null) ? speakParts.reduce((a, b) => a + b, 0) : null;
    return {writingValue, speakingValue};
  }
  function renderScoreResult() {
    if (!state().checked) return;
    const rows = objectiveIds.map(id => {
      const section = currentPaper().sections[id];
      const questions = enabledQuestions(section);
      let correct = 0, answered = 0, score = 0;
      for (const question of questions) {
        const actual = state().answers[question.number];
        if (actual) answered++;
        if (actual === question.answer) { correct++; score += question.weight ?? section.weight; }
      }
      return {id, title:section.title, available:questions.length, answered, correct,
        score, max:questions.reduce((total, question) => total + (question.weight ?? section.weight), 0)};
    }).filter(row => row.available);
    const earned = rows.reduce((total, row) => total + row.score, 0);
    const max = rows.reduce((total, row) => total + row.max, 0);
    const wrong = objectiveIds.flatMap(id => {
      const section = currentPaper().sections[id];
      return enabledQuestions(section).filter(question => state().answers[question.number] !== question.answer).map(question => ({section, question}));
    });
    const {writingValue, speakingValue} = selfEstimates();
    const estimates = [
      writingValue === null ? "Writing: no complete self estimate" : `Writing self estimate: ${scoreText(writingValue)}/${currentPaper().sections.writing.maxPoints}`,
      currentPaper().sections.speaking.mode === "unavailable" ? "Speaking: unavailable" : speakingValue === null ? "Speaking: no complete self estimate" : `Speaking self estimate: ${scoreText(speakingValue)}/75`,
    ];
    $("#score-result").innerHTML = `<div class="result-summary"><strong>${scoreText(earned)} / ${scoreText(max)}</strong></div><div class="result-grid">${rows.map(row => `<a class="result-metric" href="${esc(stageAddress(row.id).href)}" data-result-stage="${row.id}"><span>${esc(row.title)}</span><strong>${scoreText(row.score)}<small> / ${scoreText(row.max)}</small></strong><small>${row.answered}/${row.available} answered</small></a>`).join("")}</div><p class="estimate-line">${estimates.map(esc).join(" · ")}</p>${wrong.length ? `<details class="scoring-help"><summary>Review ${wrong.length} wrong or blank answer${wrong.length === 1 ? "" : "s"}</summary><ul class="mistake-list">${wrong.map(({section, question}) => `<li><strong>${question.number}</strong> · ${esc(section.title)} · ${state().answers[question.number] ? `your ${esc(state().answers[question.number])}; ` : "blank; "}correct ${esc(answerLabel(section, question))}</li>`).join("")}</ul></details>` : `<p class="result-perfect">All enabled objective answers are correct.</p>`}`;
    $("#results-panel").hidden = false;
  }
  $("#score-button").addEventListener("click", () => {
    pauseTimer();
    state().checked = true;
    saveProgress(); renderStage(); renderScoreResult();
    $(currentSection().mode === "listening" ? "#task-content" : "#results-panel").scrollIntoView({behavior:"smooth", block:"start"});
  });
  $("#reset-paper").addEventListener("click", () => {
    if (!window.confirm(`Clear all saved answers, drafts and timers for ${testNumber(currentPaper())}?`)) return;
    pauseTimer();
    progress[paperId] = freshState();
    state().stageId = available(currentPaper())[0];
    saveProgress(); setFocus(false); updateAddress(); renderPaper();
  });

  renderPaper();
})();
