// Run with Playwright browser_run_code_unsafe; replace the preview URL if needed.
async (page) => {
  const base = "http://127.0.0.1:8766";
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const browser = page.context().browser();
  const context = await browser.newContext({colorScheme:"light", viewport:{width:1440, height:1000}});
  const test = await context.newPage();
  const errors = [];
  test.on("pageerror", error => errors.push(error.message));
  const theme = () => test.locator("html").getAttribute("data-theme");
  const checkLayout = async () => {
    const layout = await test.evaluate(() => {
      const elements = [document.querySelector(".brand"), document.querySelector(".main-nav"), document.querySelector("#theme-toggle")];
      const bounds = elements.map(element => element.getBoundingClientRect());
      return document.documentElement.scrollWidth <= innerWidth && bounds.every((rect, i) =>
        rect.left >= 0 && rect.right <= innerWidth && (!i || bounds[i - 1].right <= rect.left));
    });
    assert(layout, "Header overlaps or page overflows");
  };
  const lowContrast = async () => test.evaluate(() => {
    const rgb = value => value.match(/[\d.]+/g).map(Number);
    const luminance = channels => channels.slice(0, 3).reduce((sum, channel, i) => {
      const n = channel / 255;
      return sum + (n <= .04045 ? n / 12.92 : ((n + .055) / 1.055) ** 2.4) * [.2126, .7152, .0722][i];
    }, 0);
    const issues = [];
    for (const element of document.querySelectorAll("body *")) {
      if (!element.checkVisibility({checkOpacity:true, checkVisibilityCSS:true}) || element.closest("[disabled], [aria-hidden=true], .card-text-layer") ||
          ![...element.childNodes].some(node => node.nodeType === Node.TEXT_NODE && node.textContent.trim())) continue;
      const style = getComputedStyle(element);
      const foreground = rgb(style.color);
      if (foreground[3] === 0) continue;
      let ancestor = element;
      let background;
      do {
        background = rgb(getComputedStyle(ancestor).backgroundColor);
        ancestor = ancestor.parentElement;
      } while (background[3] === 0 && ancestor);
      if (background[3] === 0) continue;
      const a = luminance(foreground), b = luminance(background);
      const contrast = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
      const large = parseFloat(style.fontSize) >= 24 || parseFloat(style.fontSize) >= 18.66 && parseInt(style.fontWeight, 10) >= 700;
      if (contrast + .01 < (large ? 3 : 4.5)) issues.push({text:element.textContent.trim().slice(0, 80), contrast:Math.round(contrast * 100) / 100, color:style.color, background, selector:element.className});
    }
    return issues;
  });
  try {
    await test.goto(`${base}/index.html`);
    await test.locator("#flashcard [data-card=reveal]").waitFor();
    assert(await theme() === "dark", "Dark mode is not the default on a light device");
    await test.emulateMedia({colorScheme:"dark"});
    await test.waitForFunction(() => document.documentElement.dataset.theme === "dark");
    const toggle = test.getByRole("button", {name:"Dark mode", exact:true});
    assert(await toggle.getAttribute("aria-pressed") === "true", "Toggle does not announce the active dark theme");
    await toggle.focus();
    await test.keyboard.press("Enter");
    assert(await theme() === "light", "Keyboard toggle did not switch to light mode");
    await test.reload();
    await toggle.waitFor();
    assert(await theme() === "light", "Saved light mode was overridden by the dark device preference");
    await toggle.click();
    assert(await theme() === "dark", "Toggle did not switch to dark mode");
    assert(await test.locator('meta[name="theme-color"]').getAttribute("content") === "#171c19", "Mobile browser color did not update");
    await test.reload();
    await test.locator("#flashcard [data-card=reveal]").click();
    assert(await theme() === "dark", "Dark mode was not restored on refresh");
    for (const width of [1440, 768, 390, 320]) {
      await test.setViewportSize({width, height:900});
      await checkLayout();
    }
    await test.setViewportSize({width:1440, height:1000});
    await test.locator("#flashcard").evaluate(element => element.scrollIntoView({block:"center", behavior:"instant"}));
    await test.screenshot({path:"/tmp/telc-dark-cards-desktop.png"});
    let contrastIssues = await lowContrast();
    await test.locator(".marks-guide > summary").click();
    contrastIssues.push(...await lowContrast());
    await test.locator('[data-vocab-view="list"]').click();
    contrastIssues.push(...await lowContrast());
    await test.locator('[data-phase-button="simulation"]').click();
    await test.locator("#paper-select option").first().waitFor({state:"attached"});
    await test.locator("#paper-select").selectOption("michaela");
    for (const stage of ["reading1", "reading2", "reading3", "language1", "language2", "writing", "speaking", "listening"]) {
      await test.locator("#stage-select").selectOption(stage);
      await checkLayout();
      assert(await theme() === "dark", `${stage}: navigation changed the theme`);
      if (stage === "writing") await test.locator("textarea").first().fill("Mein gespeicherter Entwurf.");
      if (stage === "listening") {
        await test.locator('[name=q41][value=r]').check();
        await test.locator("#practice-more > summary").click();
        await test.locator("#score-button").click();
        await test.locator(".listening-transcript summary").first().click();
        const audio = await test.locator(".listening-part audio").first().elementHandle();
        await toggle.click();
        assert(await audio.evaluate(element => element.isConnected), "Theme toggle replaced the audio player");
        assert(await test.locator('[name=q41][value=r]').isChecked(), "Theme toggle lost a selected answer");
        assert(await test.locator(".listening-evidence").count() === 20, "Theme toggle hid answer quotes");
        await toggle.click();
        await test.setViewportSize({width:390, height:844});
        await checkLayout();
        await test.locator(".listening-question").first().evaluate(element => element.scrollIntoView({block:"center", behavior:"instant"}));
        await test.screenshot({path:"/tmp/telc-dark-listening-mobile.png"});
        await test.setViewportSize({width:1440, height:1000});
      }
      contrastIssues.push(...await lowContrast());
    }
    await test.locator("#stage-select").selectOption("writing");
    assert(await test.locator("textarea").first().inputValue() === "Mein gespeicherter Entwurf.", "Theme/navigation lost the writing draft");
    await test.locator("#paper-select").selectOption("petra");
    for (const stage of ["reading1", "reading2", "reading3", "language1", "language2"]) {
      await test.locator("#stage-select").selectOption(stage);
      contrastIssues.push(...await lowContrast());
    }
    await test.emulateMedia({colorScheme:"light"});
    assert(await theme() === "dark", "Device change overrode a saved dark preference");
    assert(contrastIssues.length === 0, `Low contrast: ${JSON.stringify(contrastIssues.slice(0, 5))}`);
    assert(errors.length === 0, errors.join("\n"));
    return {savedPreferences:true, defaultsToDark:true, keyboardToggle:true, navigationPreservesTheme:true, answersAndDraftPreserved:true, audioPlayerPreserved:true, mobileWidths:[390, 320], contrastIssues, browserErrors:errors};
  } finally {
    await context.close();
  }
}
