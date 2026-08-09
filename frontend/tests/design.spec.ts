import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

async function mockEmptyProjectList(page: Page) {
  await page.route("**/api/projects", async (route) => {
    if (route.request().method() === "GET") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: "[]",
      });
      return;
    }
    await route.continue();
  });
}

test("首页使用科学仪器主视觉并移除旧错版元素", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      name: "让数据成为可调节的视觉实验",
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.locator(".hero-lens")).toBeVisible();
  await expect(page.locator(".brand-title__art")).toHaveCount(0);
  await expect(page.locator(".specimen")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "AI 创建可视化" }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "导入第一个可视化" }),
  ).toBeVisible();
});

test("数据透镜底部只呈现无文字的玻璃反光", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.goto("/");

  await expect(page.locator(".hero-lens__reflection")).toBeVisible();
  await expect(page.locator(".hero-lens__reflection-copy")).toHaveCount(0);
});

test("数据透镜响应鼠标位置和参数输入", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.goto("/");

  const lens = page.locator(".hero-lens");
  await expect(lens).toHaveAttribute("data-interactive", "pointer");
  await expect(lens).toHaveCSS("--pointer-x", "50%");
  await lens.hover({ position: { x: 120, y: 180 } });
  await expect.poll(() => lens.evaluate((element) => element.style.getPropertyValue("--pointer-x"))).not.toBe("50%");

  const tension = page.getByRole("slider", { name: "曲线张力" });
  await tension.fill("80");
  await expect(tension).toHaveValue("80");
});

test("首页两个入口继续打开原有弹窗", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.goto("/");

  await page.getByRole("button", { name: "AI 创建可视化" }).first().click();
  await expect(
    page.getByRole("heading", { name: "AI 创建可视化" }),
  ).toBeVisible();
  await expect(page.locator(".ai-progress [aria-current=step]")).toHaveText(
    "1. 描述数据",
  );
  await page.getByRole("button", { name: "关闭 AI 创建" }).click();

  await page.getByRole("button", { name: "导入第一个可视化" }).click();
  await expect(
    page.getByRole("heading", { name: "导入 Python 可视化" }),
  ).toBeVisible();
  await expect(page.getByText("IMPORT / PYTHON", { exact: true })).toBeVisible();
});

test("首页在小屏保持单列可用且尊重减弱动效", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");

  await expect(
    page.getByRole("heading", { name: "让数据成为可调节的视觉实验" }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "导入第一个可视化" })).toBeVisible();
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth))
    .toBeTruthy();
  await expect(page.locator(".hero-lens__wave").first()).toHaveCSS(
    "animation-name",
    "none",
  );
  await expect
    .poll(() =>
      page.locator(".welcome-stage__copy h1 span").evaluate((element) => {
        const range = document.createRange();
        range.selectNodeContents(element);
        return Array.from(range.getClientRects()).every(
          (bounds) => bounds.left >= 0 && bounds.right <= window.innerWidth,
        );
      }),
    )
    .toBeTruthy();
});

test("首页在平板宽度不产生横向滚动", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.setViewportSize({ width: 1024, height: 768 });
  await page.goto("/");

  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    )
    .toBeTruthy();
  await expect
    .poll(() =>
      page.locator(".hero-lens").evaluate((element) => {
        const bounds = element.getBoundingClientRect();
        return bounds.left >= 0 && bounds.right <= window.innerWidth;
      }),
    )
    .toBeTruthy();
});

test("首页桌面视觉回归", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/");

  await expect(page.locator(".empty-state")).toHaveScreenshot(
    "modern-lens-home-desktop.png",
    { animations: "disabled", caret: "hide", scale: "css" },
  );
});

test("首页手机视觉回归", async ({ page }) => {
  await mockEmptyProjectList(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  await expect(page.locator(".empty-state")).toHaveScreenshot(
    "modern-lens-home-mobile.png",
    { animations: "disabled", caret: "hide", scale: "css" },
  );
});

test("工作台视觉回归", async ({ page }) => {
  await page.route("**/api/projects", async (route) => {
    if (route.request().method() !== "GET") {
      await route.continue();
      return;
    }
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "visual-qa",
          title: "流线参数实验",
          code: "def render(params): return '<div>preview</div>'",
          parameters: [
            { name: "tension", label: "曲线张力", min_value: 0, max_value: 100, step: 1, default_value: 48 },
            { name: "density", label: "轨迹密度", min_value: 20, max_value: 100, step: 1, default_value: 72 },
            { name: "amplitude", label: "波动幅度", min_value: 0, max_value: 100, step: 1, default_value: 64 },
          ],
          is_pinned: false,
          created_at: "2026-08-04T00:00:00Z",
          updated_at: "2026-08-04T00:00:00Z",
          is_ai_generated: false,
        },
      ]),
    });
  });
  await page.route("**/api/projects/visual-qa/render", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        html: "<main style='font:600 24px system-ui;color:#18212c;padding:48px'>实时可视化结果</main>",
        error: null,
        duration_ms: 86,
      }),
    });
  });
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/");
  await page.getByRole("button", { name: "流线参数实验", exact: true }).click();
  await expect(page.frameLocator("iframe").getByText("实时可视化结果")).toBeVisible();

  await expect(page.locator(".workspace")).toHaveScreenshot(
    "modern-workspace-desktop.png",
    { animations: "disabled", caret: "hide", scale: "css" },
  );
});

test("侧栏目录编号为三位且不改变项目按钮名称", async ({ page, request }) => {
  const title = `目录编号-${Date.now()}`;
  const created = await request.post("/api/projects", {
    data: {
      title,
      code: `def render(params): return f'<p>{params["value"]}</p>'`,
      parameters: [
        {
          name: "value",
          label: "数值",
          min_value: 1,
          max_value: 10,
          step: 1,
          default_value: 4,
        },
      ],
    },
  });
  expect(created.ok()).toBeTruthy();
  const project = (await created.json()) as { id: string };

  try {
    await page.goto("/");
    const projectButton = page.getByRole("button", { name: title, exact: true });
    await expect(projectButton).toBeVisible();
    await expect(projectButton.locator(".project-row__index")).toHaveText(
      /^\d{3}$/,
    );
    await expect(projectButton.locator(".project-row__index")).toHaveAttribute(
      "aria-hidden",
      "true",
    );
    const projectNumber = await projectButton
      .locator(".project-row__index")
      .textContent();

    await projectButton.click();
    await expect(page.locator(".workspace-project-number")).toHaveText(
      `PROJECT / ${projectNumber}`,
    );
    await expect(page.getByRole("heading", { name: title, exact: true })).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "参数，1 项", exact: true }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "可视化结果", exact: true }),
    ).toBeVisible();
  } finally {
    await request.delete(`/api/projects/${project.id}`);
  }
});
