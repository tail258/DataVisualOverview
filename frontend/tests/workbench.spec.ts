import { expect, test } from "@playwright/test";
import { writeFile } from "node:fs/promises";
import { resolve } from "node:path";

test("完整项目流程可以在浏览器中完成", async ({ page, request }) => {
  const originalTitle = `自动测试图表-${Date.now()}`;
  const renamedTitle = `${originalTitle}-已重命名`;
  const created = await request.post("/api/projects", {
    data: {
      title: originalTitle,
      code: `
def render(params):
    return f'<main><h1>即时结果</h1><strong id="value">{params["count"]}</strong></main>'
`,
      parameters: [
        {
          name: "count",
          label: "样本数",
          min_value: 1,
          max_value: 10,
          step: 1,
          default_value: 4,
        },
      ],
    },
  });
  expect(created.ok()).toBeTruthy();
  const projectId = (await created.json()).id as string;

  try {
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: "让数据成为可调节的视觉实验" }),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "导入新可视化" })).toBeVisible();
    await expect(page.getByRole("button", { name: "AI 创建可视化" }).first()).toBeVisible();
    await page.getByRole("button", { name: originalTitle, exact: true }).click();
    await expect(page.getByRole("heading", { name: originalTitle })).toBeVisible();

    const resultFrame = page.frameLocator("iframe");
    await expect(resultFrame.locator("#value")).toHaveText("4.0");

    await page.getByLabel("样本数滑块").fill("8");
    await expect(resultFrame.locator("#value")).toHaveText("8.0");

    await page.getByRole("button", { name: "代码" }).click();
    await expect(page.getByText("visualization.py")).toBeVisible();
    await page.getByRole("button", { name: "关闭代码面板" }).click();

    await page
      .getByRole("button", { name: `打开“${originalTitle}”的操作菜单` })
      .click();
    page.once("dialog", (dialog) => dialog.accept(renamedTitle));
    await page.getByRole("menuitem", { name: "重命名" }).click();
    await expect(page.getByRole("heading", { name: renamedTitle })).toBeVisible();

    await page
      .getByRole("button", { name: `打开“${renamedTitle}”的操作菜单` })
      .click();
    await page.getByRole("menuitem", { name: "置顶" }).click();
    await page
      .getByRole("button", { name: `打开“${renamedTitle}”的操作菜单` })
      .click();
    await expect(page.getByRole("menuitem", { name: "取消置顶" })).toBeVisible();

    page.once("dialog", (dialog) => dialog.accept());
    await page.getByRole("menuitem", { name: "删除" }).click();
    await expect(page.getByRole("heading", { name: renamedTitle })).toHaveCount(0);
  } finally {
    await request.delete(`/api/projects/${projectId}`);
  }
});

test("AI 项目显示按需 AI 解读入口", async ({ page, request }) => {
  const created = await request.post("/api/projects", {
    data: {
      title: `AI 项目-${Date.now()}`,
      code: `def render(params): return f'<p>{params["top_n"]}</p>'`,
      parameters: [
        {
          name: "top_n",
          label: "显示类别数",
          min_value: 1,
          max_value: 10,
          step: 1,
          default_value: 5,
        },
      ],
    },
  });
  expect(created.ok()).toBeTruthy();
  const project = await created.json();
  await writeFile(
    resolve(process.cwd(), "../backend/data/projects", project.id, "ai_context.json"),
    JSON.stringify({ origin: "ai", analysis_goal: "比较类别趋势" }),
    "utf8",
  );

  try {
    await page.goto("/");
    await page.getByRole("button", { name: project.title, exact: true }).click();
    await expect(page.getByRole("button", { name: "AI 解读" })).toBeVisible();
  } finally {
    await request.delete(`/api/projects/${project.id}`);
  }
});
