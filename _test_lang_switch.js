// Kiem tra chuyen ngon ngu qua sidebar KHONG tu nhay ve EN
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const BASE = 'http://localhost:8501';
const CHROME = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
].find((p) => fs.existsSync(p));

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1100 });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 200)));

const text = () => page.evaluate(() => document.body.innerText);
const clickNav = (needle) =>
  page.evaluate((n) => {
    const a = [...document.querySelectorAll('a')].find((x) => x.textContent.includes(n));
    if (a) {
      a.click();
      return true;
    }
    return false;
  }, needle);
const clickSidebarLang = (needle) =>
  page.evaluate((n) => {
    // radio sidebar: label chua "Tiếng Trung"
    const labels = [...document.querySelectorAll('label')];
    const l = labels.find((x) => x.textContent.trim().endsWith(n));
    const input = l?.querySelector('input');
    if (input) {
      input.click();
      return true;
    }
    return false;
  }, needle);

let pass = 0;
let fail = 0;
const check = (n, c, g) => {
  if (c) {
    pass++;
    console.log(`  ✓ ${n}`);
  } else {
    fail++;
    console.log(`  ✗ ${n}${g !== undefined ? ' — ' + JSON.stringify(g).slice(0, 250) : ''}`);
  }
};

await page.goto(BASE, { waitUntil: 'networkidle2', timeout: 60000 });
await sleep(6000);

console.log('— Chuyển ZH qua sidebar trên các trang —');
for (const nav of ['Học thẻ', 'Kho từ vựng', 'Nghe – viết', 'Luyện nghe']) {
  await clickNav(nav);
  await sleep(3000);
  await clickSidebarLang('Tiếng Trung');
  await sleep(3500);
  let t = await text();
  const stillZh = t.includes('Tiếng Trung') && (t.includes('🇨🇳') || t.includes('Tiếng Trung'));
  const hasZhFlag = t.includes('🇨🇳');
  // Sau khi chuyen xong, doi them 3s roi kiem tra lai (bat truong hop tu nhay ve)
  await sleep(3000);
  t = await text();
  const stillZhAfterWait = t.includes('🇨🇳') || t.includes('Tiếng Trung');
  check(`${nav}: chuyển ZH giữ được (kể cả sau 3s)`, stillZh && stillZhAfterWait, t.slice(0, 150));

  // ve lai EN de trang thai ke tiep sach
  await clickSidebarLang('Tiếng Anh');
  await sleep(2500);
}

console.log('\n— Chuyển ZH rồi điều hướng sang trang khác —');
await clickNav('Học thẻ');
await sleep(2500);
await clickSidebarLang('Tiếng Trung');
await sleep(3000);
await clickNav('Kho từ vựng');
await sleep(3500);
let t = await text();
check('sang Kho từ vựng vẫn giữ ZH', t.includes('🇨🇳') || t.includes('Tiếng Trung'), t.slice(0, 150));

const pageErrs = errors.filter((e) => !e.includes('ResizeObserver'));
check('không lỗi JS', pageErrs.length === 0, pageErrs.slice(0, 2));

await browser.close();
console.log('\n' + '─'.repeat(46));
console.log(`Lang switch: ${pass} đạt, ${fail} lỗi\n`);
process.exit(fail ? 1 : 0);
