(() => {
  const PAIRS = __PAIRS__;
  const BLACK = __BLACK__;
  const WHITE = __WHITE__;
  const CAP = __CAP__;
  const SALARY_MIN = __SALARY_MIN__;
  const REQUIRE_KW = __REQUIRE_KW__;
  const EXCLUDE_KW = __EXCLUDE_KW__;
  const INTERVAL = __INTERVAL__;

  window.__wapi = { i: 0, ok: [], fail: [], skip: 0, stop: false, total: 0 };
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  (async () => {
    const els = [...document.querySelectorAll('.job-card-wrap')];
    const seenJob = {};
    const jobs = els.map(el => (el.__vue__ && el.__vue__.data) || null).filter(Boolean);
    window.__wapi.total = jobs.length;
    let sent = 0;

    for (const j of jobs) {
      if (window.__wapi.stop || sent >= CAP) break;
      const name = (j.jobName || '').slice(0, 24);
      const brand = j.brandName || '';
      const sal = j.salaryDesc || '';

      if (seenJob[j.encryptJobId]) { window.__wapi.skip++; continue; }
      seenJob[j.encryptJobId] = 1;

      if (EXCLUDE_KW.some(k => (name + sal).includes(k))) { window.__wapi.skip++; continue; }
      if (REQUIRE_KW.length && !REQUIRE_KW.some(k => name.includes(k))) { window.__wapi.skip++; continue; }

      const m = sal.match(/(\d+)-(\d+)K/);
      const salMax = m ? parseInt(m[2], 10) : 0;
      const inWhite = WHITE.length ? WHITE.some(b => brand.includes(b)) : true;
      if (!inWhite || salMax < SALARY_MIN) { window.__wapi.skip++; continue; }
      if (BLACK.some(h => brand.includes(h))) { window.__wapi.skip++; continue; }
      if (PAIRS.some(p => brand.includes(p[0]) && name.startsWith(p[1]))) { window.__wapi.skip++; continue; }

      if (!j.securityId || !j.encryptJobId) { window.__wapi.fail.push('missing_param:' + name); continue; }

      try {
        const url = 'https://www.zhipin.com/wapi/zpgeek/friend/add.json'
          + '?securityId=' + encodeURIComponent(j.securityId)
          + '&jobId=' + encodeURIComponent(j.encryptJobId)
          + '&lid=' + encodeURIComponent(j.lid || '');
        const r = await fetch(url, { method: 'POST', credentials: 'include' });
        const res = await r.json();
        if (res.code === 0) {
          window.__wapi.ok.push(brand + '|' + name + '|' + sal);
          sent++;
          try { localStorage.setItem('__wapi_persist', JSON.stringify(window.__wapi.ok)); } catch (e) {}
        } else if (/上限|120|沟通|验证|频繁/.test(res.message || '')) {
          window.__wapi.stop = true;
          window.__wapi.fail.push('limit:' + (res.message || '').slice(0, 40));
        } else {
          window.__wapi.fail.push(name + ':code' + res.code + ':' + (res.message || '').slice(0, 24));
        }
      } catch (e) {
        window.__wapi.fail.push('ERR:' + e.message.slice(0, 30));
      }

      window.__wapi.i++;
      await sleep(INTERVAL[0] + Math.random() * (INTERVAL[1] - INTERVAL[0]));
    }
    window.__wapi.done = true;
  })();

  return 'kicked pairs=' + PAIRS.length + ' cap=' + CAP;
})()
