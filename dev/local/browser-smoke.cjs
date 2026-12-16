const { readFileSync } = require('node:fs');
const { join, resolve } = require('node:path');
const { createRequire } = require('node:module');
const { randomUUID } = require('node:crypto');

const frontend = resolve(process.argv[2]);
const { chromium } = createRequire(join(frontend, 'package.json'))('playwright');
const password = readFileSync(join(__dirname, '../../.local-dev/stack/owner-password.txt'), 'utf8').trim();

async function main() {
  const browser = await chromium.launch({ channel: 'msedge' });
  try {
    const page = await browser.newPage();
    await page.goto('http://127.0.0.1:8010/clients');
    await page.waitForURL('**/login');
    await page.locator('#email').fill('owner@mahendra.test');
    await page.locator('#password').fill(password);
    await page.locator('button[type="submit"]').click();
    await page.waitForURL('**/home');
    await page.getByRole('heading', { name: 'Home Dashboard' }).waitFor();
    await page.getByRole('region', { name: 'Key business metrics' }).waitFor();
    await page.getByRole('img', { name: 'Cash flow by period' }).waitFor();
    const activeClients = page.locator('article').filter({has: page.getByRole('heading', {name: 'Active clients'})}).getByRole('link');
    const clientsBefore = Number(await activeClients.textContent());
    if (!Number.isInteger(clientsBefore)) throw new Error('The active client total did not load');

    await page.goto('http://127.0.0.1:8010/clients');
    await page.getByRole('button', { name: 'Add client' }).click();
    const name = 'Local browser smoke ' + randomUUID().slice(0, 8);
    await page.getByRole('textbox', { name: 'Name' }).fill(name);
    const saved = page.waitForResponse(response =>
      /\/api\/v1\/businesses\/[^/]+\/clients$/.test(response.url()) && response.request().method() === 'POST');
    await page.getByRole('button', { name: 'Save client', exact: true }).click();
    const response = await saved;
    if (response.status() !== 201) throw new Error(`Client creation returned ${response.status()}`);
    await page.reload();
    await page.getByText(name, { exact: true }).waitFor();
    await page.getByRole('navigation', { name: 'Primary navigation' }).getByRole('link', { name: 'Home', exact: true }).click();
    await page.getByRole('heading', { name: 'Home Dashboard' }).waitFor();
    await activeClients.filter({hasText: new RegExp('^' + (clientsBefore + 1) + '$')}).waitFor();
    console.log('Verified the live Angular dashboard, route guard, real Supabase sign-in, and persisted client creation');
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
