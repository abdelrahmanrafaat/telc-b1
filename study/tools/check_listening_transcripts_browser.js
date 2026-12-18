// Run with Playwright browser_run_code_unsafe, passing this file as filename.
async (page) => {
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const context = await page.context().browser().newContext({viewport:{width:1440, height:1000}});
  const test = await context.newPage();
  const errors = [];
  const mediaRequests = [];
  test.on("pageerror", error => errors.push(error.message));
  test.on("request", request => { if (request.url().includes(".m4a")) mediaRequests.push(request.url()); });
  try {
    await test.goto("http://127.0.0.1:8766/index.html?phase=simulation&format=petra&stage=listening");
    await test.locator(".listening-part audio").first().waitFor();
    const choices = await test.evaluate(() => window.TELC_LISTENING.tests.map(source => ({
      id:window.TELC_TYPED_PAPERS.papers.find(candidate => source.pairedTestNumbers.includes(candidate.number)).id,
      source:source.id,
    })));
    let checked = 0;
    let quoted = 0;
    for (const choice of choices) {
      await test.locator("#paper-select").selectOption(choice.id);
      assert(await test.locator(".listening-review").count() === 0, `${choice.source}: transcript revealed before answers`);
      assert(await test.locator(".listening-evidence").count() === 0, `${choice.source}: quotes revealed before answers`);
      await test.locator("#practice-more > summary").click();
      await test.locator("#score-button").click();
      assert(await test.locator("details.listening-transcript:not([open])").count() === 3, `${choice.source}: expected three closed transcript accordions`);
      assert(await test.locator(".listening-evidence").count() === 20, `${choice.source}: expected twenty question excerpts`);
      const quotesMatch = await test.locator(".listening-part").evaluateAll((parts, sourceId) => {
        const source = window.TELC_LISTENING.tests.find(item => item.id === sourceId);
        return parts.every((part, index) => [...part.querySelectorAll(".listening-question")].every((fieldset, questionIndex) => {
          const question = source.parts[index].questions[questionIndex];
          const excerpt = fieldset.querySelector("blockquote.listening-evidence[lang=de]");
          return excerpt && excerpt.textContent === question.evidence.de
            && fieldset.querySelector("legend span").textContent === `${question.number}.`;
        }));
      }, choice.source);
      assert(quotesMatch, `${choice.source}: excerpt missing or attached to the wrong question`);
      for (const accordion of await test.locator(".listening-transcript").all()) {
        assert(!await accordion.locator(".source-prose").first().isVisible(), `${choice.source}: collapsed transcript is visible`);
        await accordion.locator("summary").click();
        assert(await test.locator(".listening-transcript[open]").count() === 1, `${choice.source}: accordions do not open independently`);
        assert(await accordion.locator('.source-prose[lang="de"]').isVisible(), `${choice.source}: German transcript did not open`);
        assert(await accordion.locator('.source-prose[lang="en"]').isVisible(), `${choice.source}: English transcript did not open`);
        await accordion.locator("summary").click();
      }
      const complete = await test.locator(".listening-part").evaluateAll((parts, sourceId) => {
        const source = window.TELC_LISTENING.tests.find(item => item.id === sourceId);
        const normalize = text => text.replace(/\s+/g, " ").trim();
        return parts.every((part, index) => {
          const review = part.querySelector(".listening-transcript");
          return review.previousElementSibling.tagName === "FIELDSET"
            && review.querySelector("summary").textContent === "Full transcript"
            && ["de", "en"].every(language => normalize([...review.querySelectorAll(`.source-prose[lang="${language}"] p`)].map(p => p.textContent).join(" ")) === normalize(source.parts[index].transcript[language]))
            && !source.parts[index].summary;
        });
      }, choice.source);
      assert(complete, `${choice.source}: transcript missing, shortened or misplaced`);
      checked += 3;
      quoted += 20;
    }
    for (const width of [390, 320]) {
      await test.setViewportSize({width, height:844});
      const overflow = await test.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      assert(!overflow, `Transcript overflow at ${width}px`);
      const aligned = await test.locator(".listening-part-head").evaluateAll(heads => heads.every(head => {
        const title = head.querySelector("h3").getBoundingClientRect();
        const detail = head.querySelector("p").getBoundingClientRect();
        return title.right < detail.left && Math.abs(title.top + title.height / 2 - detail.top - detail.height / 2) < 1;
      }));
      assert(aligned, `Teil headings misaligned at ${width}px`);
      await test.locator(".listening-transcript summary").first().click();
      assert(await test.locator(".listening-transcript[open]").count() === 1, `Mobile accordion did not open at ${width}px`);
      assert(!await test.evaluate(() => document.documentElement.scrollWidth > innerWidth), `Expanded transcript overflow at ${width}px`);
      await test.locator(".listening-transcript summary").first().click();
    }
    await test.setViewportSize({width:390, height:844});
    await test.locator(".listening-question").first().evaluate(element => element.scrollIntoView({block:"start", behavior:"instant"}));
    await test.screenshot({path:"/tmp/telc-listening-excerpts-mobile.png"});
    await test.setViewportSize({width:1440, height:1000});
    await test.locator(".listening-parts").evaluate(element => element.scrollIntoView({block:"start", behavior:"instant"}));
    await test.screenshot({path:"/tmp/telc-listening-excerpts-desktop.png"});
    assert(mediaRequests.length === 0, "Showing quotes and transcripts loaded audio before playback");
    const audio = await test.locator(".listening-part audio").first().elementHandle();
    await test.locator('[name="q41"][value="r"]').check();
    assert(await test.locator(".listening-review").count() === 0, "Editing an answer left the transcript visible");
    assert(await test.locator(".listening-evidence").count() === 0, "Editing an answer left the quotes visible");
    assert(await test.locator(".listening-translation").count() === 0, "Editing an answer left the translations visible");
    assert(await audio.evaluate(element => element.isConnected), "Editing an answer replaced the audio player");
    await test.locator("#practice-more > summary").click();
    await test.locator("#score-button").click();
    assert(await test.locator(".listening-evidence").count() === 20, "Showing answers again did not restore excerpts");
    assert(await test.locator("details.listening-transcript:not([open])").count() === 3, "Showing answers again did not restore closed accordions");
    assert(errors.length === 0, errors.join("\n"));
    return {sources:choices.length, quotedQuestions:quoted, completeBilingualTranscripts:checked, closedAccordions:true, afterEachTeil:true, hiddenBeforeAnswers:true, hiddenAfterAnswerChange:true, audioPlayerPreserved:true, lazyAudio:true, mobileWidths:[390, 320], browserErrors:errors};
  } finally {
    await context.close();
  }
}
