import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 990 },
  });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(process.env.BASE_URL || "http://127.0.0.1:8080");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const shot = async (name) => {
    await page.mouse.move(0, 0);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: "../docs/" + name + ".png" });
  };
  await page.getByText("Welcome to DeskPilot").waitFor();
  await shot("login");
  await click("Continue as Alex");
  await page.getByText("Welcome back, Alex").waitFor();
  await shot("dashboard");
  await click("My tickets");
  await page.getByText("VPN connection drops").first().click();
  await page.getByText("Ticket opened").waitFor();
  await click("Close details");
  await click("Dashboard");
  await click("Ask DeskPilot");
  const send = async (text) => {
    await page.getByLabel("Message DeskPilot").fill(text);
    await click("Send message");
  };
  await send("What is the annual leave policy?");
  await page.locator("summary").first().click();
  await send("How many days of leave do I have left?");
  await page.getByText(/You have 12/).waitFor();
  await shot("assistant");
  await send(
    "My laptop is not connecting to Wi-Fi. Please raise an IT ticket.",
  );
  await click("Cancel");
  await page.getByText("Ticket cancelled.").waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await click("Open navigation");
  await click("Dashboard");
  await shot("mobile");
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await click("Open navigation");
  await click("Switch employee");
  await page.getByText("Priya Shah").click();
  await click("Continue as Priya");
  await page.getByText("Welcome back, Priya").waitFor();
  assert.equal(await page.getByText("VPN connection drops").count(), 0);
  assert.deepEqual(errors, []);
  console.log("Browser checks passed");
} finally {
  await browser.close();
}
