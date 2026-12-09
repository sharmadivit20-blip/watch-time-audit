const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const {resolve} = require("node:path");
const {chromium} = require("playwright");

(async () => {
    const browser = await chromium.launch({
        executablePath: process.env.CHROMIUM_EXECUTABLE || undefined,
        args: ["--no-sandbox", "--disable-dev-shm-usage"]
    });
    try {
        const page = await browser.newPage({viewport: {width: 1360, height: 900}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(process.env.APP_URL || pathToFileURL(resolve(__dirname,"../index.html")).href);
        assert.match(await page.title(), /Watch Time Audit/);
        assert.match(await page.locator("#status").innerText(), /-0.08 seconds/);
        assert.equal(await page.locator("tbody tr").count(), 10);
        await page.selectOption("#spec-select", "duration");
        assert.equal(await page.locator("tbody tr").count(), 5);
        await page.selectOption("#source-select", "random");
        assert.match(await page.locator("#status").innerText(), /\+0.40 seconds/);
        await page.locator("#cohort").focus();
        await page.keyboard.press("Enter");
        assert.equal(await page.locator("#cohort").getAttribute("aria-pressed"), "true");
        assert.equal(await page.locator("tbody tr").count(), 10);
        await page.selectOption("#offset-select", "1");
        assert.equal(await page.locator("tbody tr").count(), 16);
        await page.locator("#bundle").click();
        assert.match(await page.locator("#status").innerText(), /10.4% completion versus 3.8%/);
        await page.locator("#plan").click();
        assert.match(await page.locator("#cards").innerText(), /12,969/);
        await page.selectOption("#target-select", "0.9");
        assert.match(await page.locator("#cards").innerText(), /17,362/);
        await page.setViewportSize({width: 390, height: 844});
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
        await page.waitForFunction(() => document.querySelector("#chart").getAttribute("viewBox") === "0 0 345 200");
        assert.equal(await page.locator("#chart").getAttribute("viewBox"), "0 0 345 200");
        await page.locator("#diagnose").click();
        assert.equal(await page.locator("#source-select").inputValue(), "random");
        assert.deepEqual(errors, []);
        if (process.env.SCREENSHOT_PATH) await page.screenshot({path:process.env.SCREENSHOT_PATH,fullPage:true});
        console.log(`Passed Chromium ${browser.version()} desktop, keyboard, and 390px mobile tests`);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode=1; });
