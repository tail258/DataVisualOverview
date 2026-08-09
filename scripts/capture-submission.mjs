import { chromium } from "../frontend/node_modules/playwright/index.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const baseUrl = "http://127.0.0.1:8000";
const assetsDir = path.join(root, "docs", "assets");
const submissionDir = path.join(root, "submission");
const videoTmpDir = path.join(submissionDir, ".capture-tmp");
const workspaceTitle = "离线演示｜销售趋势实验";

fs.mkdirSync(assetsDir, { recursive: true });
fs.mkdirSync(submissionDir, { recursive: true });
if (fs.existsSync(videoTmpDir)) fs.rmSync(videoTmpDir, { recursive: true, force: true });
fs.mkdirSync(videoTmpDir, { recursive: true });

const browser = await chromium.launch({ channel: "chrome", headless: true });

const homeContext = await browser.newContext({ viewport: { width: 1920, height: 1050 } });
const home = await homeContext.newPage();
await home.route("**/api/projects", async (route) => {
  await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
});
await home.goto(baseUrl, { waitUntil: "networkidle" });
await home.locator(".empty-state").waitFor({ state: "visible", timeout: 30000 });
await home.screenshot({ path: path.join(assetsDir, "home.png") });
await homeContext.close();

const context = await browser.newContext({
  viewport: { width: 1920, height: 1050 },
  recordVideo: { dir: videoTmpDir, size: { width: 1920, height: 1050 } },
});
const page = await context.newPage();
await page.goto(baseUrl, { waitUntil: "networkidle" });
const projectButton = page.getByRole("button", { name: workspaceTitle, exact: true });
await projectButton.waitFor({ state: "visible", timeout: 30000 });
await projectButton.click();
await page.locator("iframe.result-frame").waitFor({ state: "visible", timeout: 30000 });
await page.frameLocator("iframe.result-frame").locator(".plotly-graph-div").waitFor({ state: "visible", timeout: 30000 });
await page.screenshot({ path: path.join(assetsDir, "workspace.png") });

await page.waitForTimeout(3000);
const sliders = page.locator('input[type="range"]');
await sliders.nth(0).fill("1");
await page.waitForTimeout(4500);
await sliders.nth(1).fill("4");
await page.waitForTimeout(4500);
await page.getByRole("button", { name: "代码", exact: true }).click();
await page.locator('.code-panel[aria-label="Python 代码"]').waitFor({ state: "visible", timeout: 10000 });
await page.waitForTimeout(5000);
await page.getByRole("button", { name: "代码", exact: true }).click();
await page.waitForTimeout(5000);

const video = page.video();
await context.close();
if (video) {
  const recordedPath = await video.path();
  fs.copyFileSync(recordedPath, path.join(submissionDir, "demo-fallback.webm"));
}
fs.rmSync(videoTmpDir, { recursive: true, force: true });
await browser.close();

console.log("Captured docs/assets/home.png");
console.log("Captured docs/assets/workspace.png");
console.log("Captured submission/demo-fallback.webm");
