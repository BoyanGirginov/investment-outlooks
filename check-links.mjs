import { readFileSync, readdirSync, appendFileSync, existsSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import { setTimeout as pause } from 'node:timers/promises';

const jobs = new Map();
const years = readdirSync('data').filter(s => /^\d{4}\.json$/.test(s));
assert(years.length, 'No editions');
const dateOK = s => /^\d{4}-\d\d-\d\d$/.test(s) && new Date(s).toISOString().startsWith(s);
const categories = ['Banks & wealth', 'Hedge funds', 'Private markets', 'Venture & technology', 'AI & industry',
  'ETF issuers', 'Asset managers', 'Research & ratings', 'Public forecasts', 'Commodities & property'];
for (const name of years) {
  const d = JSON.parse(readFileSync('data/' + name, 'utf8'));
  assert.equal(name, d.year + '.json');
  assert(dateOK(d.updated) && d.entries.length);
  if (d.workbook) assert(d.workbook === 'downloads/Outlooks-' + d.year + '.xlsx' && existsSync(d.workbook));
  const seen = new Set();
  for (const item of d.entries) {
    for (const field of ['title','publisher','summary','label','url']) assert(item[field]?.trim(), field);
    assert(categories.includes(item.catalogue), item.title);
    assert(['Outlook','Thematic','Brief','Related','Projection'].includes(item.type));
    assert(['PDF','Web','Webcast','Podcast'].includes(item.format));
    assert(Array.isArray(item.topics) && item.topics.length && item.topics.every(t=>t.trim()));
    assert(dateOK(item.added) && item.added <= d.updated);
    assert(!seen.has(item.url), 'Repeated URL ' + item.url);
    seen.add(item.url);
    if (item.additional) assert(item.additional.label && item.additional.url);
    for (const link of [item, item.additional].filter(Boolean)) {
      const u = new URL(link.url);
      assert(u.protocol === 'https:' && !u.username && !u.password && !u.port, link.url);
      if (!jobs.has(u.hostname)) jobs.set(u.hostname, []);
      jobs.get(u.hostname).push({url:link.url, pdf:link.label === 'PDF', name:d.year + ' ' + item.publisher + ' / ' + link.label});
    }
  }
  console.log(d.year + ' validated, ' + seen.size + ' publications');
}
if (process.argv.includes('--validate')) process.exit(0);

// Only check curated catalogue URLs on the default branch. Never send GitHub credentials.
const reports = [];
async function check(job) {
  for (let attempt=0; attempt<2; attempt++) {
    try {
      const res = await fetch(job.url, {
        signal: AbortSignal.timeout(16000),
        headers:{'User-Agent':'InvestmentOutlooks/1.0 (+https://github.com/BoyanGirginov/investment-outlooks)'}
      });
      const type = res.headers.get('content-type') || '';
      await res.body?.cancel();
      if (res.ok) {
        if (job.pdf && type.includes('text/html')) return 'HTML returned for PDF';
        return 'OK';
      }
      if ([401,403,429,451].includes(res.status)) return 'Access limited ' + res.status;
      if (attempt) return 'HTTP ' + res.status;
    } catch (e) {
      if (attempt) return e.cause?.code || e.name;
    }
    await pause(1200);
  }
}
const queue=[...jobs.values()];
async function worker() {
  while (queue.length) {
    const group = queue.shift();
    for (const job of group) {
      const status = await check(job);
      reports.push({...job,status});
      if (status!=='OK') console.log(status, job.name, job.url);
      if (group.length>1) await pause(300);
    }
  }
}
await Promise.all(Array.from({length:6},worker));
const missing=reports.filter(x=>['HTTP 404','HTTP 410'].includes(x.status));
const review=reports.filter(x=>x.status!=='OK'&&!missing.includes(x));
const ok=reports.length-review.length-missing.length;
const line=ok+' reachable, '+missing.length+' missing, '+review.length+' requiring manual review.';
console.log(line);
if(process.env.GITHUB_STEP_SUMMARY) {
  const sections=['# Publisher links',line];
  for(const [heading,list] of [['Missing twice',missing],['Check manually',review]]) {
    sections.push('## '+heading);
    for(const j of list) sections.push('- ['+j.name+'](<'+j.url+'>) — '+j.status);
    if(!list.length) sections.push('None');
  }
  appendFileSync(process.env.GITHUB_STEP_SUMMARY, sections.join('\n\n')+'\n');
}
if(missing.length || !ok) process.exitCode=1;

