// Optional browser test. Install Playwright and its Chromium in a test environment.
// Use STUDIO_CHROMIUM_PATH for a pre-installed Chromium executable.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { resolve } = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function main() {
  const source = pathToFileURL(resolve(process.argv[2] || 'prompt-studio.html')).href;
  const browser = await chromium.launch({
    executablePath: process.env.STUDIO_CHROMIUM_PATH || undefined,
    args: process.env.STUDIO_CHROMIUM_PATH ? ['--no-sandbox', '--disable-dev-shm-usage'] : []
  });
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 820 }, acceptDownloads: true });
    const page = await context.newPage();
    const network = [];
    const errors = [];
    page.on('request', request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(source);
    await page.getByRole('heading', { name: 'Make the ask. Make it better.' }).waitFor();
    const search = page.getByRole('searchbox');
    await search.fill('build agent');
    assert.equal(await page.locator('#cards button').count(), 1);
    await page.locator('#cards button').click();
    const brief = page.getByRole('textbox', { name: /brief/ });
    await brief.fill('Make a seller workspace with private drafts.');
    assert.ok(await page.getByRole('button', { name: 'Copy prompt' }).isEnabled());
    await page.getByRole('checkbox', { name: /Add a second pass/ }).check();
    assert.match(await page.locator('#preview').inputValue(), /Quality pass before delivery/);
    await page.getByRole('button', { name: /Fill with sample/ }).click();
    assert.equal(await brief.inputValue(), 'Make a seller workspace with private drafts.');
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: /Download/ }).click();
    const download = await downloadPromise;
    assert.equal(download.suggestedFilename(), 'prompt_second_pass.txt');
    assert.match(await fs.readFile(await download.path(), 'utf8'), /Make a seller workspace with private drafts/);
    await search.fill('brainstorm');
    await page.locator('#cards button').click();
    await search.fill('build');
    await page.locator('#cards button').click();
    assert.equal(await brief.inputValue(), 'Make a seller workspace with private drafts.');
    await page.getByRole('button', { name: 'Clear inputs' }).click();
    assert.ok(await page.getByRole('button', { name: 'Copy prompt' }).isDisabled());
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await page.setViewportSize({ width: 1280, height: 900 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    assert.deepEqual(network, []);
    assert.deepEqual(errors, []);
    console.log('Prompt Studio desktop and mobile browser smoke passed.');
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
