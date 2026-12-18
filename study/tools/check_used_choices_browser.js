async (page) => {
  const context = await page.context().browser().newContext({ viewport: { width: 1440, height: 900 } });
  const test = await context.newPage();
  const errors = [];
  const results = [];
  test.on("pageerror", error => errors.push(error.message));
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const marked = () => test.locator("#task-content [data-match-choice].is-used").evaluateAll(nodes => nodes.map(node => node.dataset.matchChoice));
  const expectMarked = async values => {
    assert(JSON.stringify((await marked()).sort()) === JSON.stringify(values.sort()), `Expected used choices ${values}`);
  };
  try {
    await test.goto("http://127.0.0.1:8766/index.html?phase=simulation&format=eva&stage=reading1");
    await test.locator("[data-match-choice]").first().waitFor({ state: "attached" });
    const cases = await test.evaluate(() => {
      const byMode = new Map();
      for (const paper of window.TELC_TYPED_PAPERS.papers) {
        for (const section of Object.values(paper.sections)) {
          if (["headlines", "notices", "headlineCards", "noticeCards", "wordBankCards"].includes(section.mode)
              || section.mode === "cloze" && section.bank) {
            if (!byMode.has(section.mode)) byMode.set(section.mode, { paper: paper.id, stage: section.id, mode: section.mode });
          }
        }
      }
      return [...byMode.values()];
    });
    assert(cases.length === 6, "Missing a matching-choice renderer");
    for (const width of [1440, 390]) {
      await test.setViewportSize({ width, height: 900 });
      for (const item of cases) {
        await test.goto(`http://127.0.0.1:8766/index.html?phase=simulation&format=${item.paper}&stage=${item.stage}`);
        await test.locator("[data-match-choice]").first().waitFor({ state: "attached" });
        const controls = test.locator("select[data-answer]:enabled");
        for (const control of await controls.all()) await control.selectOption("");
        await expectMarked([]);
        await controls.nth(0).selectOption("a");
        await expectMarked(["a"]);
        assert((await test.locator('[data-match-choice="a"]').getAttribute("title")).includes("Selected for question"), "Missing usage status");
        const appearance = await test.locator('[data-match-choice="a"]').evaluate(node => node.tagName.toLowerCase() === "svg"
          ? { decoration: getComputedStyle(node).display, selectable: getComputedStyle(node).pointerEvents }
          : { decoration: getComputedStyle(node.querySelector("span,p")).textDecorationLine, selectable: true });
        assert(["block", "line-through"].includes(appearance.decoration), "Strike through is not visible");
        assert(appearance.selectable === true || appearance.selectable === "none", "Overlay blocks text selection");
        await controls.nth(1).selectOption("a");
        await controls.nth(0).selectOption("b");
        await expectMarked(["a", "b"]);
        await controls.nth(1).selectOption("");
        await expectMarked(["b"]);
        await test.reload();
        await test.locator("[data-match-choice]").first().waitFor({ state: "attached" });
        await expectMarked(["b"]);
        await test.locator("#practice-more summary").click();
        await test.locator("#score-button").click();
        await expectMarked(["b"]);
        const checkedFeedback = await test.locator(".item-feedback").count();
        assert(checkedFeedback > 0, "Answer checking did not render");
        await controls.nth(0).selectOption("");
        await expectMarked([]);
        assert(await test.locator(".item-feedback").count() === 0, "Feedback not cleared after answer change");
        results.push({ width, ...item });
      }
    }
    await test.goto("http://127.0.0.1:8766/index.html?phase=simulation&format=michaela&stage=reading1");
    await test.locator("[data-match-choice]").first().waitFor({ state: "attached" });
    await test.locator('[data-answer="1"]').selectOption("c");
    await test.locator("#stage-select").selectOption("reading3");
    await expectMarked([]);
    await test.locator('[data-answer="11"]').selectOption("x");
    await expectMarked([]);
    await test.locator('[data-answer="11"]').selectOption("c");
    await expectMarked(["c"]);
    await test.locator("#practice-more summary").click();
    await test.locator("#image-zoom").click();
    await expectMarked(["c"]);
    await test.evaluate(() => document.documentElement.dataset.theme = "dark");
    await expectMarked(["c"]);
    test.once("dialog", dialog => dialog.accept());
    await test.locator("#practice-more summary").click();
    await test.locator("#reset-paper").click();
    await expectMarked([]);
    await test.locator("#stage-select").selectOption("reading3");
    await expectMarked([]);
    await test.locator("#stage-select").selectOption("reading2");
    assert(await test.locator("[data-match-choice]").count() === 0, "Marks leaked into unrelated question types");
    assert(errors.length === 0, errors.join("\n"));
    return { cases: results, persistence: true, reuse: true, clearing: true, sectionIsolation: true, zoomAndDarkMode: true, textSelectionPreserved: true, errors };
  } finally {
    await context.close();
  }
}
