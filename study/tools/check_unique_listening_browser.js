// Run with Playwright browser_run_code_unsafe in a separate browser context.
async page => {
  const context = await page.context().browser().newContext({viewport:{width:1440,height:1000}});
  const test = await context.newPage();
  const assert = (value, message) => { if (!value) throw new Error(message); };
  const errors = [], report = [];
  test.on('pageerror', error => errors.push(error.message));
  try {
    await test.goto('http://127.0.0.1:8766/index.html?phase=simulation&format=jan&stage=listening');
    await test.locator('.listening-part audio').first().waitFor();
    const cases = await test.evaluate(() => window.TELC_TYPED_PAPERS.papers.filter(p => p.number >=16 && p.number<=19).map(p => ({id:p.id,number:p.number})));
    await test.addInitScript(cases => {
      if(localStorage.getItem('unique-listening-check-seeded')) return;
      localStorage.setItem('unique-listening-check-seeded','1');
      const progress = Object.fromEntries(cases.map(p => [p.id,{answers:{1:'a',41:'r'},listeningSourceId:'old-source',listeningParts:{1:120},timers:{listening:{remaining:25,endAt:null}}}]));
      localStorage.setItem('telc-paper-progress-v2',JSON.stringify(progress));
    }, cases);
    await test.reload();
    await test.locator('.listening-part audio').first().waitFor();
    const migrated = await test.evaluate(() => JSON.parse(localStorage.getItem('telc-paper-progress-v2')));
    for (const item of cases) {
      assert(migrated[item.id].answers[1] === 'a', `${item.number}: lost written answer`);
      assert(!migrated[item.id].answers[41], `${item.number}: kept stale listening answer`);
      assert(migrated[item.id].listeningSourceId === `listening-${item.number}`, `${item.number}: wrong source`);
    }
    for (const item of cases) {
      await test.locator('#paper-select').selectOption(item.id);
      assert(await test.locator('audio[data-listening-part]').count()===3,`${item.number}: expected three players`);
      assert(await test.locator('.listening-question').count()===20,`${item.number}: expected twenty questions`);
      assert(await test.locator('.listening-review').count()===0,'Answers visible before reveal');
      const preload = await test.locator('audio').evaluateAll(players=>players.every(a=>a.preload==='none' && a.readyState===0));
      assert(preload,'Audio not lazy loaded');
      const clips = await test.evaluate(async number => {
        const source=window.TELC_LISTENING.tests.find(s=>s.number===number);
        const clips=[];
        for(const [i,audio] of [...document.querySelectorAll('audio[data-listening-part]')].entries()) {
          audio.muted=true;
          await audio.play();
          audio.pause();
          const duration=audio.duration;
          await new Promise((resolve,reject)=>{
            const timeout=setTimeout(()=>reject(new Error('Seek timed out')),10000);
            audio.addEventListener('seeked',()=>{clearTimeout(timeout);resolve();},{once:true});
            audio.currentTime=duration-3;
          });
          await audio.play();
          audio.pause();
          const expected=source.parts[i].endSeconds-source.parts[i].startSeconds;
          if(Math.abs(duration-expected)>0.2)throw new Error(`Clip duration differs: ${duration} / ${expected}`);
          clips.push({part:i+1,duration});
        }
        return clips;
      },item.number);
      await test.evaluate(number=>{
        const source=window.TELC_LISTENING.tests.find(s=>s.number===number);
        for(const part of source.parts)for(const q of part.questions){
          const input=document.querySelector(`[name="q${q.number}"][value="${q.answer}"]`);
          input.checked=true;input.dispatchEvent(new Event('change',{bubbles:true}));
        }
      },item.number);
      await test.locator('#practice-more').evaluate(el=>{el.open=true});
      await test.locator('#score-button').click();
      assert(/75\s*\/\s*75/.test(await test.locator('.result-metric').filter({hasText:'Listening'}).innerText()),`${item.number}: incorrect listening score`);
      assert(await test.locator('.listening-evidence').count()===20,'Missing evidence');
      assert(await test.locator('details.listening-transcript:not([open])').count()===3,'Transcript accordions missing');
      const matches=await test.locator('.listening-part').evaluateAll((parts,number)=>{
        const source=window.TELC_LISTENING.tests.find(s=>s.number===number);
        return parts.every((el,i)=>{
          const text=source.parts[i].transcript;
          const accord=el.querySelector('.listening-transcript');
          const normalized = lang => [...accord.querySelectorAll(`.source-prose[lang="${lang}"] p`)].map(p=>p.textContent).join(' ').replace(/\s+/g,' ').trim();
          return accord.previousElementSibling.tagName==='FIELDSET' && normalized('de') === text.de.replace(/\s+/g,' ').trim() && normalized('en') === text.en.replace(/\s+/g,' ').trim();
        });
      },item.number);
      assert(matches,'Full transcript missing or misplaced');
      if(item.number===19)assert(await test.getByText(/Corrected source key:/).count()===2,'Missing key correction notes');
      for(const width of [390,320]) {
        await test.setViewportSize({width,height:844});
        await test.locator('.listening-transcript summary').first().click();
        assert(!await test.evaluate(()=>document.documentElement.scrollWidth>innerWidth),`Overflow at ${width}`);
        await test.locator('.listening-transcript summary').first().click();
      }
      await test.setViewportSize({width:1440,height:1000});
      report.push({test:item.number,score:'75/75',clips,transcripts:3,quotes:20});
    }
    assert(!errors.length,errors.join('\n'));
    return {report,savedAnswersMigrated:true,mobileWidths:[390,320],errors};
  } finally {await context.close();}
}
