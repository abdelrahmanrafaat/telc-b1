// Run with Playwright browser_run_code_unsafe; replace the preview URL if needed.
async (page) => {
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const base = "http://127.0.0.1:8767";
  const context = await page.context().browser().newContext({viewport:{width:1440, height:1000}});
  const test = await context.newPage();
  const errors = [];
  const failed = [];
  const scripts = [];
  const audio = [];
  test.on("pageerror", error => errors.push(error.message));
  test.on("requestfailed", request => failed.push(`${request.failure()?.errorText} ${request.url()}`));
  test.on("response", response => { if (response.status() >= 400) failed.push(`${response.status()} ${response.url()}`); });
  test.on("request", request => {
    if (request.resourceType() === "script") scripts.push(request.url());
    if (request.url().includes(".m4a")) audio.push(request.url());
  });
  try {
    await test.goto(`${base}/index.html`);
    await test.locator("#flashcard [data-card='reveal']").waitFor();
    assert(scripts.length === 1, "Preparation should need one script bundle");
    assert(await test.locator('link[rel="stylesheet"]').count() === 1, "Expected one stylesheet");
    const counts = await test.evaluate(() => ({words:window.TELC_VOCAB.words.length, verbs:window.TELC_VOCAB.verbs.length}));
    assert(counts.words === 300 && counts.verbs === 100, "Vocabulary was lost from the bundle");
    await test.locator("#flashcard [data-card='previous']").click();
    assert((await test.locator("#flashcard .flashcard-counter").innerText()).startsWith("300 of 300"), "Previous word control broke");
    await test.locator("#flashcard [data-card='reveal']").click();
    assert(await test.locator("#flashcard .flashcard-answer").isVisible(), "Word answer did not reveal");
    await test.locator('[data-phase-button="simulation"]').click();
    await test.locator("#paper-select option").first().waitFor({state:"attached"});
    assert(new URL(test.url()).searchParams.get("phase") === "simulation", "Phase navigation did not update the URL");
    assert(scripts.length === 2, "Simulation should load one additional script bundle");
    assert(await test.locator("#paper-select option").count() === 29, "Missing a test in the production bundle");
    await test.locator("#paper-select").selectOption("petra");
    await test.locator("#stage-select").selectOption("reading1");
    await test.locator("#paper-select").selectOption("marianne");
    await test.locator("#stage-select").selectOption("reading1");
    const selectableLayers = await test.locator(".card-text-layer").count();
    assert(selectableLayers > 0, "Scanned question text was lost after asset renaming");
    const selectable = await test.locator(".card-text-word").first().evaluate(element => {
      const range = document.createRange();
      range.selectNodeContents(element);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      return selection.toString().trim().length > 0;
    });
    assert(selectable, "Scanned question text cannot be selected");
    await test.setViewportSize({width:390, height:844});
    await test.locator("#task-content").evaluate(element => element.scrollIntoView({block:"start", behavior:"instant"}));
    await test.screenshot({path:"/tmp/telc-upload-reading-mobile.png"});
    await test.locator("#paper-select").selectOption("petra");
    await test.locator("#stage-select").selectOption("listening");
    await test.locator(".listening-part audio").first().waitFor();
    assert(audio.length === 0, "Production audio loaded before playback");
    await test.locator("#practice-more > summary").click();
    await test.locator("#score-button").click();
    assert(await test.locator(".listening-transcript").count() === 3, "Missing production transcripts");
    await test.reload();
    await test.locator(".listening-part audio").first().waitFor();
    assert(new URL(test.url()).searchParams.get("stage") === "listening", "Refresh lost the selected section");
    assert(await test.locator("#paper-select").inputValue() === "petra", "Refresh lost the selected test");
    for (const width of [390, 320]) {
      await test.setViewportSize({width, height:844});
      assert(!await test.evaluate(() => document.documentElement.scrollWidth > innerWidth), `Production overflow at ${width}px`);
    }
    const decodedImages = await test.evaluate(async () => {
      const images = new Set();
      const collect = value => {
        if (typeof value === "string" && value.startsWith("resources/") && value.endsWith(".webp")) images.add(value);
        else if (Array.isArray(value)) value.forEach(collect);
        else if (value && typeof value === "object") Object.values(value).forEach(collect);
      };
      collect(window.TELC_TYPED_PAPERS);
      const paths = [...images];
      let next = 0;
      await Promise.all(Array.from({length:8}, async () => {
        while (next < paths.length) {
          const path = paths[next++];
          await new Promise((resolve, reject) => {
            const image = new Image();
            image.onload = () => image.naturalWidth > 0 && image.naturalHeight > 0 ? resolve() : reject(new Error(`Empty image: ${path}`));
            image.onerror = () => reject(new Error(`Broken image: ${path}`));
            image.src = path;
          });
        }
      }));
      return paths.length;
    });
    assert(decodedImages === 327, "Missing an exam image from the bundle");
    assert(errors.length === 0 && failed.length === 0, [...errors, ...failed].join("\n"));
    return {words:300, verbs:100, tests:29, preparationScriptRequests:1, simulationScriptRequests:1, stylesheets:1, decodedImages, selectableTextLayers:selectableLayers, lazyAudio:true, refreshPreservesSelection:true, mobileWidths:[390,320], browserErrors:errors, failedRequests:failed};
  } catch (error) {
    throw new Error([error.message, ...errors, ...failed].join("\n"));
  } finally {
    await context.close();
  }
}
