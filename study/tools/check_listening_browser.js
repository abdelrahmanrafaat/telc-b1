// Run with Playwright browser_run_code_unsafe, passing this file as filename.
async (page) => {
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const url = "http://127.0.0.1:8766/index.html?phase=simulation&format=petra&stage=listening";
  const context = await page.context().browser().newContext({viewport:{width:1440, height:1000}});
  const test = await context.newPage();
  const errors = [];
  const requests = [];
  test.on("pageerror", error => errors.push(error.message));
  test.on("request", request => { if (request.url().includes(".m4a")) requests.push(request.url()); });
  try {
    await test.goto(url);
    await test.locator(".listening-part audio").first().waitFor();
    assert(await test.locator(".listening-part audio").count() === 3, "Expected one player for each Teil");
    assert(await test.locator(".listening-review").count() === 0, "Review appeared before answers were shown");
    assert(requests.length === 0, "Audio loaded before playback was requested");

    await test.evaluate(async () => {
      const players = [...document.querySelectorAll("audio[data-listening-part]")];
      players.forEach(audio => { audio.muted = true; });
      await players[0].play();
      await new Promise(resolve => {
        players[0].addEventListener("seeked", resolve, {once:true});
        players[0].currentTime = 17.5;
      });
      await players[1].play();
    });
    await test.waitForFunction(() => {
      const players = [...document.querySelectorAll("audio[data-listening-part]")];
      return players[0].paused && !players[1].paused;
    });
    assert(await test.evaluate(() => Boolean(JSON.parse(localStorage.getItem("telc-paper-progress-v2")).petra.timers.listening.endAt)), "Switching players paused the shared timer");

    await test.evaluate(async () => {
      const players = [...document.querySelectorAll("audio[data-listening-part]")];
      await new Promise(resolve => {
        players[1].addEventListener("seeked", resolve, {once:true});
        players[1].currentTime = 23.5;
      });
      players[1].pause();
      await players[2].play();
      await new Promise(resolve => {
        players[2].addEventListener("seeked", resolve, {once:true});
        players[2].currentTime = 11.25;
      });
      players[2].pause();
    });
    await test.waitForFunction(() => !JSON.parse(localStorage.getItem("telc-paper-progress-v2")).petra.timers.listening.endAt);
    const savedPositions = await test.evaluate(() => JSON.parse(localStorage.getItem("telc-paper-progress-v2")).petra.listeningParts);
    assert(savedPositions[1] >= 17.5 && savedPositions[2] >= 23.5 && savedPositions[3] >= 11.25, "Playback positions were mixed between parts");
    await test.reload();
    await test.locator(".listening-part audio").first().waitFor();
    await test.locator("#timer-start").click();
    await test.waitForFunction(() => {
      const audio = document.querySelector('audio[data-listening-part="3"]');
      return !audio.paused && audio.currentTime >= 11.25;
    });
    await test.locator("#timer-pause").click();

    await test.evaluate(() => {
      const source = window.TELC_LISTENING.tests[0];
      for (const part of source.parts) for (const question of part.questions) {
        const control = document.querySelector(`[name="q${question.number}"][value="${question.answer}"]`);
        control.checked = true;
        control.dispatchEvent(new Event("change", {bubbles:true}));
      }
    });
    await test.locator("#practice-more > summary").click();
    await test.locator("#score-button").click();
    assert(await test.locator(".listening-review").count() === 3, "Missing a review after answer reveal");
    const reviewPlacement = await test.locator(".listening-part").evaluateAll(parts => parts.every(part => {
      const review = part.querySelector(".listening-review");
      return review.previousElementSibling.tagName === "FIELDSET" && review.querySelector('[lang="de"]') && review.querySelector('[lang="en"]');
    }));
    assert(reviewPlacement, "Each bilingual review must follow its own Teil's questions");
    assert(/75\s*\/\s*75/.test(await test.locator(".result-metric").filter({hasText:"Listening"}).innerText()), "Listening score changed");
    await test.screenshot({path:"/tmp/telc-separate-players-desktop.png", fullPage:true});
    for (const width of [390, 320]) {
      await test.setViewportSize({width, height:844});
      const layout = await test.evaluate(() => ({
        overflow:document.documentElement.scrollWidth > innerWidth,
        players:[...document.querySelectorAll(".listening-part audio")].map(audio => {
          const player = audio.getBoundingClientRect();
          const part = audio.closest(".listening-part").getBoundingClientRect();
          return player.width > 0 && player.left >= part.left && player.right <= part.right;
        }),
      }));
      assert(!layout.overflow && layout.players.every(Boolean), `Player overflow at ${width}px`);
    }
    await test.screenshot({path:"/tmp/telc-separate-players-mobile.png", fullPage:true});
    await test.locator('[name="q41"][value="r"]').check();
    assert(await test.locator(".listening-review").count() === 0, "Editing answers left the review visible");
    await test.locator("#practice-more > summary").click();
    await test.locator("#timer-reset").click();
    const reset = await test.evaluate(() => JSON.parse(localStorage.getItem("telc-paper-progress-v2")).petra);
    assert(reset.listeningPart === 1 && Object.values(reset.listeningParts).every(time => time === 0), "Reset did not clear all three playback positions");
    assert(await test.locator("#timer-display").innerText() === "30:00", "Listening timer did not reset");
    await test.locator("#practice-more > summary").click();
    await test.locator("#focus-toggle").click();

    const allParts = [];
    const choices = await test.evaluate(() => window.TELC_LISTENING.tests.map(source => ({
      id:window.TELC_TYPED_PAPERS.papers.find(paper => source.pairedTestNumbers.includes(paper.number)).id,
      source:source.id,
      durations:source.parts.map(part => part.endSeconds - part.startSeconds),
    })));
    for (const choice of choices) {
      await test.locator("#paper-select").selectOption(choice.id);
      const clips = await test.evaluate(async () => Promise.all([...document.querySelectorAll("audio[data-listening-part]")].map(audio => new Promise((resolve, reject) => {
        audio.addEventListener("loadedmetadata", () => resolve({src:audio.getAttribute("src"), duration:audio.duration}), {once:true});
        audio.addEventListener("error", () => reject(new Error(`Cannot load ${audio.src}`)), {once:true});
        audio.preload = "metadata";
        audio.load();
      }))));
      assert(clips.length === 3 && new Set(clips.map(clip => clip.src)).size === 3, `${choice.source}: clips are shared between parts`);
      clips.forEach((clip, index) => assert(Math.abs(clip.duration - choice.durations[index]) < .15, `${clip.src}: incorrect clip duration`));
      allParts.push(...clips);
    }
    assert(new Set(allParts.map(clip => clip.src)).size === 45, "Expected 45 distinct clips");
    await test.evaluate(async () => {
      const audio = document.querySelector("audio[data-listening-part]");
      audio.muted = true;
      audio.currentTime = audio.duration - .15;
      await audio.play();
    });
    await test.waitForFunction(() => {
      const players = [...document.querySelectorAll("audio[data-listening-part]")];
      return players[0].ended && players[1].paused && players[2].paused;
    });

    await test.addInitScript(() => localStorage.setItem("telc-paper-progress-v2", JSON.stringify({
      petra:{answers:{"1":"a", "41":"f"}, listeningSourceId:"listening-01", listeningTime:310.9, stageId:"listening"},
    })));
    await test.goto(url);
    await test.locator(".listening-part audio").first().waitFor();
    const migrated = await test.evaluate(() => JSON.parse(localStorage.getItem("telc-paper-progress-v2")).petra);
    assert(migrated.listeningPart === 2 && Math.abs(migrated.listeningParts[2] - 21.5) < .01, "Old full-recording position was not migrated to the right Teil");
    assert(migrated.answers[1] === "a" && migrated.answers[41] === "f", "Migration lost saved answers");
    assert(errors.length === 0, errors.join("\n"));
    return {playersPerTest:3, uniqueClips:allParts.length, reviewLanguages:["de", "en"], reviewAfterEachPart:true, independentPlaybackPositions:true, oldPlaybackMigrated:true, exclusivePlayback:true, stopsAtPartEnd:true, lazyAudio:true, mobileWidths:[390, 320], browserErrors:errors};
  } finally {
    await context.close();
  }
}
