// Try the app in a real browser (Microsoft Edge), with the real backend.
// Start the backend and "npm run dev" first. Then run: npm run e2e
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";

const ADDRESS = process.env.APP_URL ?? "http://127.0.0.1:5173";
const SCREENSHOTS = new URL("../../docs/screenshots/", import.meta.url);
const SAVE_PICTURES = process.env.SAVE_PICTURES !== "no";
const PHONE = { width: 390, height: 844 };

mkdirSync(SCREENSHOTS, { recursive: true });

// A date some days before today in India, as year-month-day.
function daysAgo(days) {
  const day = new Date(Date.now() - days * 24 * 60 * 60 * 1000);
  return day.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function dayFirst(isoDate) {
  return isoDate.split("-").reverse().join("-");
}

async function savePicture(page, name) {
  if (!SAVE_PICTURES) return;
  const path = new URL(`${name}.png`, SCREENSHOTS);
  await page.screenshot({ path: decodeURIComponent(path.pathname).replace(/^\/(\w:)/, "$1"), fullPage: true });
}

async function openProblem(page, label) {
  await page.goto(ADDRESS);
  await page.getByRole("button", { name: label }).click();
}

async function showAnswer(page) {
  await page.getByRole("button", { name: "Show my answer" }).click();
  await page.getByRole("heading", { name: "Your answer" }).waitFor();
}

async function checkFriend(page) {
  await openProblem(page, "My friend didn't get the money");
  await page.getByLabel("Type of bank").selectOption("COMMERCIAL");
  const sms = `Sent Rs.500.00 From HDFC Bank A/C *5678 On ${dayFirst(daysAgo(5))} Ref 700587654321 Call 919876543210`;
  await page.getByLabel("Bank SMS (optional)").fill(sms);
  await page.getByRole("button", { name: "Read SMS" }).click();
  await page.getByText("reference 700587654321").waitFor();
  assert.equal(await page.getByLabel("Payment date").inputValue(), daysAgo(5));
  await savePicture(page, "2-details");

  await showAnswer(page);
  await page.getByText("₹400", { exact: true }).waitFor();
  await page.getByText("Possible compensation", { exact: true }).waitFor();
  await page.getByText("do not make clear who receives").waitFor();
  const link = await page.getByRole("link", { name: /Open the source/ }).first().getAttribute("href");
  assert.match(link, /^https:\/\/web\.rbi\.org\.in\//);

  await page.getByRole("button", { name: "Copy complaint" }).click();
  await page.getByText("Copied.").waitFor();
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  assert.match(copied, /700587654321/);
  assert.match(copied, /₹500\.00/);
  assert.match(copied, /confirm who will receive it/);
  await savePicture(page, "3-answer");
}

async function checkShop(page) {
  await openProblem(page, "The shop didn't get the payment");
  await page.getByLabel("Type of bank").selectOption("UCB");
  await page.getByLabel("Payment date").fill(daysAgo(20));
  await page.getByLabel("My money hasn't come back yet").uncheck();
  await page.getByLabel("Date the money came back").fill(daysAgo(10));
  await showAnswer(page);
  await page.getByText("₹500", { exact: true }).waitFor();
}

async function checkFraud(page) {
  await openProblem(page, "Fraud, or I was tricked");
  await page.getByRole("heading", { name: "Call 1930 and your bank now" }).waitFor();
  assert.equal(await page.locator("input, select, textarea").count(), 0, "No form before the warning");
  assert.equal(await page.getByRole("link", { name: "Call 1930" }).getAttribute("href"), "tel:1930");
  await savePicture(page, "4-fraud");
  await page.getByRole("button", { name: "I have called. Show my rights" }).click();
  await page.getByLabel("Type of bank").selectOption("COMMERCIAL");
  await page.getByLabel("Payment date").fill("2027-01-01");
  await page.getByLabel("What happened? (optional)").fill("I told a caller my OTP and lost money");
  await showAnswer(page);
  await page.locator(".rule").first().getByText("you were careless").waitFor();
  await page.getByText("If you approved the payment yourself because of a scam").waitFor();
  assert.equal(await page.getByText("Possible compensation", { exact: true }).count(), 0);
}

async function checkIgnoredComplaint(page) {
  await openProblem(page, "My complaint was ignored");
  await page.getByLabel("Type of bank").selectOption("UCB");
  await page.getByLabel("Payment date").fill(daysAgo(60));
  await showAnswer(page); // the Ombudsman date is left empty
  await page.getByText("deposits of Rs.50 crore or more").waitFor();
  await page.getByText("You can complain to the RBI Ombudsman.").first().waitFor();
  assert.match(await page.locator("#complaint").inputValue(), /^To: The RBI Ombudsman/);
}

async function checkErrorsAndLoading(page) {
  await openProblem(page, "My friend didn't get the money");
  await page.getByRole("button", { name: "Show my answer" }).click();
  assert.equal(await page.getByRole("heading", { name: "Your answer" }).count(), 0, "Empty form must stay");

  await page.getByLabel("Type of bank").selectOption("COMMERCIAL");
  await page.getByLabel("Payment date").fill(daysAgo(2));
  await page.getByLabel("My money hasn't come back yet").uncheck();
  await page.getByLabel("Date the money came back").fill(daysAgo(4));
  await page.getByRole("button", { name: "Show my answer" }).click();
  await page.getByText("The return date cannot be before the payment date.").waitFor();

  await page.route("**/api/answer", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 300));
    await route.abort();
  });
  await page.getByRole("button", { name: "Show my answer" }).click();
  await page.getByRole("button", { name: "Finding your rule…" }).waitFor();
  await page.getByText("We can't reach the server.").waitFor();
}

// Press Back while the answer, and then the SMS result, are still on their way.
async function checkBackWhileLoading(page) {
  const waitThenContinue = async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 500));
    await route.continue();
  };
  await page.route("**/api/*", waitThenContinue);

  await openProblem(page, "My friend didn't get the money");
  await page.getByLabel("Type of bank").selectOption("COMMERCIAL");
  await page.getByLabel("Payment date").fill(daysAgo(5));
  const lateAnswer = page.waitForResponse("**/api/answer");
  await page.getByRole("button", { name: "Show my answer" }).click();
  await page.getByRole("button", { name: "Back" }).click();
  await (await lateAnswer).finished();
  await page.waitForTimeout(200);
  assert.equal(await page.getByRole("heading", { level: 1 }).innerText(), "What went wrong?");

  await page.getByRole("button", { name: "My friend didn't get the money" }).click();
  await page.getByLabel("Bank SMS (optional)").fill(`Rs.500 debited on ${dayFirst(daysAgo(5))}`);
  const lateSms = page.waitForResponse("**/api/analyze");
  await page.getByRole("button", { name: "Read SMS" }).click();
  await page.getByRole("button", { name: "Back" }).click();
  await page.getByRole("button", { name: "The shop didn't get the payment" }).click();
  await (await lateSms).finished();
  await page.waitForTimeout(200);
  assert.equal(await page.getByLabel("Payment date").inputValue(), "", "Old SMS filled in a new form");
}

async function checkRefundSms(page) {
  await openProblem(page, "My friend didn't get the money");
  await page.getByLabel("Bank SMS (optional)").fill(`Refund of Rs.500 credited on ${dayFirst(daysAgo(1))}`);
  await page.getByRole("button", { name: "Read SMS" }).click();
  await page.getByText("not about your payment").waitFor();
  assert.equal(await page.getByLabel("Payment date").inputValue(), "");
}

// The real LLM was never used, so this reply is fake. It only checks the screen.
async function checkExplanationIsShown(page) {
  await page.route("**/api/answer", async (route) => {
    const body = await (await route.fetch()).json();
    body.explanation = "A fake explanation [p2p-2026].";
    body.explanation_status = "ok";
    await route.fulfill({ json: body });
  });
  await openProblem(page, "My friend didn't get the money");
  await page.getByLabel("Type of bank").selectOption("COMMERCIAL");
  await page.getByLabel("Payment date").fill(daysAgo(5));
  await showAnswer(page);
  await page.getByText("A fake explanation").waitFor();
  await page.getByText("Written by AI").waitFor();
}

async function checkKeyboardAndLook(page) {
  await page.goto(ADDRESS);
  await page.getByRole("heading", { name: "What went wrong?" }).waitFor();
  await page.getByText("General information, not legal advice").waitFor();
  await page.getByText("Never enter a PIN or OTP").waitFor();
  await page.evaluate(() => document.fonts.ready);
  await savePicture(page, "1-problem");

  const look = await page.evaluate(() => {
    const card = getComputedStyle(document.querySelector(".card"));
    const body = getComputedStyle(document.body);
    return [body.backgroundColor, body.color, card.borderRadius, card.backgroundColor, body.fontFamily.split(",")[0]];
  });
  assert.deepEqual(look, ["rgb(228, 241, 239)", "rgb(12, 43, 44)", "28px", "rgb(255, 255, 255)", "Figtree"]);

  // Only the keyboard: go to the second button and press Enter.
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await page.getByRole("heading", { name: "Tell us about the payment" }).waitFor();
  assert.equal(await page.evaluate(() => document.activeElement.tagName), "H1");

  const heights = await page.locator("button").evaluateAll((buttons) => buttons.map((b) => b.offsetHeight));
  assert.ok(heights.every((height) => height >= 48), `Button heights: ${heights}`);
  const unlabelled = await page
    .locator("input, select, textarea")
    .evaluateAll((fields) => fields.filter((field) => field.labels.length === 0).length);
  assert.equal(unlabelled, 0, "Every field needs a label");
  const tooWide = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  assert.equal(tooWide, false, "The page must not scroll sideways");
}

const CHECKS = [
  checkFriend,
  checkShop,
  checkFraud,
  checkIgnoredComplaint,
  checkErrorsAndLoading,
  checkBackWhileLoading,
  checkRefundSms,
  checkExplanationIsShown,
  checkKeyboardAndLook,
];

const browser = await chromium.launch({ channel: "msedge" });

// Run one check in its own private window. Return true if it passed.
async function run(check) {
  const context = await browser.newContext({ viewport: PHONE, permissions: ["clipboard-read", "clipboard-write"] });
  const page = await context.newPage();
  page.setDefaultTimeout(10_000);
  const consoleErrors = [];
  page.on("pageerror", (error) => consoleErrors.push(error.message));
  try {
    await check(page);
    assert.deepEqual(consoleErrors, []);
    console.log(`PASS ${check.name}`);
    return true;
  } catch (error) {
    console.log(`FAIL ${check.name}: ${error.message}`);
    return false;
  } finally {
    await context.close();
  }
}

const results = await Promise.all(CHECKS.map(run)); // the checks do not depend on each other
await browser.close();
process.exitCode = results.every(Boolean) ? 0 : 1;
