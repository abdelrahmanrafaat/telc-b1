async (page) => {
  const extension = "/Users/amagraby/Desktop/code/telc B1/study/tools/fixtures/zoom-extension";
  const context = await page.context().browser().browserType().launchPersistentContext("", {
    channel: "chrome", headless: true, viewport: { width: 1440, height: 900 },
    ignoreDefaultArgs: ["--disable-extensions"],
    args: [`--disable-extensions-except=${extension}`, `--load-extension=${extension}`],
  });
  const errors = [];
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  try {
    const extensionWorker = context.serviceWorkers()[0] || await context.waitForEvent("serviceworker");
    const test = await context.newPage();
    test.on("pageerror", error => errors.push(error.message));
    await test.goto("file:///Users/amagraby/Desktop/code/telc%20B1/study/index.html?phase=simulation&format=eva&stage=language1");
    await test.locator("#stage-select").waitFor();
    const tabs = await extensionWorker.evaluate(() => chrome.tabs.query({}));
    const tabId = tabs.find(tab => tab.url === test.url()).id;
    const nativeZoom = () => extensionWorker.evaluate(id => chrome.tabs.getZoom(id), tabId);
    const setZoom = factor => extensionWorker.evaluate(({id, factor}) => chrome.tabs.setZoom(id, factor), {id:tabId, factor});
    const settings = await extensionWorker.evaluate(id => chrome.tabs.getZoomSettings(id), tabId);
    assert(settings.defaultZoomFactor === 1, "Check requires browser default zoom to remain at 100%");
    const observe = async () => test.evaluate(() => {
      window.zoomMutations = [];
      window.zoomObserver?.disconnect();
      window.zoomObserver = new MutationObserver(records => window.zoomMutations.push(...records.map(record => ({
        target: record.target.id || record.target.parentElement?.id || record.target.tagName,
        attribute: record.attributeName,
      }))));
      window.zoomObserver.observe(document.querySelector(".timer-panel"), { subtree: true, childList: true, attributes: true, characterData: true });
      window.zoomObserver.observe(document.querySelector("title"), { subtree: true, childList: true, characterData: true });
    });
    await observe();
    await test.waitForTimeout(1600);
    assert(await test.evaluate(() => window.zoomMutations.length === 0), "Idle timer rewrites unchanged content");
    const title = await test.title();
    await test.locator("#timer-start").click();
    await test.waitForTimeout(1600);
    const zoomChecks = [];
    for (const factor of [1.25, 1.5, 2]) {
      await setZoom(factor);
      await observe();
      const before = await test.evaluate(() => ({ dpr: devicePixelRatio, width: innerWidth, time: document.querySelector("#timer-display").textContent }));
      await test.waitForTimeout(2200);
      const after = await test.evaluate(() => ({ dpr: devicePixelRatio, width: innerWidth, time: document.querySelector("#timer-display").textContent, mutations: window.zoomMutations }));
      assert(Math.abs(before.dpr - factor) < .01 && after.dpr === before.dpr && after.width === before.width, `Native Chrome zoom changed at ${factor}`);
      assert(await nativeZoom() === factor, `Browser zoom state reset at ${factor}`);
      assert(after.time !== before.time, "Countdown stopped updating");
      assert(after.mutations.length > 0 && after.mutations.every(record => record.target === "timer-display"), "Countdown rewrites controls or browser title");
      assert(await test.title() === title, "Countdown changes the browser title");
      zoomChecks.push({ factor, width: after.width, timerUpdates: after.mutations.length });
    }
    await test.locator("#timer-pause").click();
    await observe();
    await test.waitForTimeout(1600);
    assert(await test.evaluate(() => window.zoomMutations.length === 0), "Paused timer still rewrites content");
    assert((await test.locator("#timer-start").textContent()) === "Resume", "Paused timer has the wrong action");
    await test.locator("#timer-start").click();
    assert(await test.locator("#timer-pause").isVisible(), "Timer did not resume");
    await test.locator("#practice-more summary").click();
    await test.locator("#timer-reset").click();
    assert(await test.locator("#timer-start").isVisible(), "Reset did not stop the timer");
    assert((await test.locator("#timer-display").textContent()) === "90:00", "Reset changed the timer duration");
    const navigationChecks = [];
    for (const base of ["file:///Users/amagraby/Desktop/code/telc%20B1/study/", "http://127.0.0.1:8766/"]) {
      await test.goto(`${base}index.html?phase=simulation&format=thomas&stage=reading1`);
      await test.locator("#stage-select").waitFor();
      const originalAddress = test.url();
      for (const factor of [1.25, 1.5, 2]) {
        await setZoom(factor);
        const nextTest = await test.locator("#paper-select").inputValue() === "thomas" ? "vera" : "thomas";
        await test.locator("#paper-select").selectOption(nextTest);
        assert(await nativeZoom() === factor, `${base}: switching tests reset zoom at ${factor}`);
        await test.locator("#stage-select").selectOption("reading1");
        await test.locator("#stage-select").selectOption("reading2");
        assert(await nativeZoom() === factor, `${base}: switching sections reset zoom at ${factor}`);
        await test.goBack();
        await test.waitForFunction(() => document.querySelector("#stage-select").value === "reading1");
        await test.goForward();
        await test.waitForFunction(() => document.querySelector("#stage-select").value === "reading2");
        await test.locator('[data-phase-button="preparation"]').click();
        await test.locator('[data-phase-button="simulation"]').click();
        await test.setViewportSize({width:1440 + Math.round(factor * 10), height:900});
        assert(await nativeZoom() === factor, `${base}: history or phase navigation reset zoom at ${factor}`);
        assert(Math.abs(await test.evaluate(() => devicePixelRatio) - factor) < .01, "Rendered zoom reset after resizing");
        if (base.startsWith("file:")) assert(test.url() === originalAddress, "Local navigation changed the visible file URL");
        else assert(new URL(test.url()).searchParams.get("format") === nextTest && new URL(test.url()).searchParams.get("stage") === "reading2", "Hosted navigation stopped updating the URL");
        await test.locator("#task-content input[data-answer]").first().check();
        const checked = await test.locator("#task-content input[data-answer]:checked").first().getAttribute("name");
        await test.reload();
        await test.locator("#stage-select").waitFor();
        assert(await test.locator("#paper-select").inputValue() === nextTest && await test.locator("#stage-select").inputValue() === "reading2", "Refresh lost the selected test or section");
        assert(await test.locator(`input[name="${checked}"]:checked`).count() === 1, "Refresh lost the answer");
        navigationChecks.push({protocol:base.startsWith("file:") ? "file" : "http", factor, history:true, refresh:true, answer:true});
      }
    }
    assert(errors.length === 0, errors.join("\n"));
    return { isolatedTemporaryChromeProfile: true, defaultZoom:settings.defaultZoomFactor, nativeChromeZoom: zoomChecks, navigationChecks, idleMutations: 0, pausedMutations: 0, stableTitle: true, pauseResumeReset: true, errors };
  } finally {
    await context.close();
  }
}
