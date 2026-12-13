import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";

async function capture(page: Page, file: string) {
  if (process.env.SOC_CAPTURE_SCREENSHOTS === "1") {
    await page.screenshot({ path: resolve("../screenshots", file), animations: "disabled" });
  }
}

test("load logs, compare detectors, triage an alert and reconstruct a timeline", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();

  await page.getByRole("link", { name: "Sample Data" }).click();
  const datasets = [
    "brute_force_attack.jsonl", "lateral_movement_sequence.log", "low_and_slow_evasion.log",
    "noisy_admin_activity.csv", "normal_auth_activity.csv", "unusual_login_ip.jsonl"
  ];
  for (const name of datasets) {
    await page.getByRole("row").filter({ hasText: name }).getByRole("button", { name: "Load" }).click();
    await expect(page.getByRole("status")).toContainText(`Loaded ${name}`);
  }
  await page.getByRole("row").filter({ hasText: datasets[0] }).getByRole("button", { name: "Load" }).click();
  await expect(page.getByRole("status")).toContainText("Already loaded");
  await page.getByRole("link", { name: "Logs" }).click();
  await expect(page.getByRole("heading", { name: "Normalized Events" })).toBeVisible();
  const outOfOrder = page.getByRole("row").filter({ hasText: "Out of order event appears after midday" });
  await expect(outOfOrder.getByText("out of order", { exact: true })).toBeVisible();
  await outOfOrder.getByText("Raw record", { exact: true }).click();
  await expect(outOfOrder.locator("pre")).toContainText("timestamp=2026-03-10T05:20:00");
  await outOfOrder.getByText("Raw record", { exact: true }).click();
  await page.evaluate(() => window.scrollTo(0, 0));
  await expect(page.getByRole("heading", { name: "File Integrity" })).toBeAttached();
  await capture(page, "02-normalized-logs.png");

  await page.getByRole("link", { name: "Alerts", exact: true }).click();
  await page.getByRole("button", { name: "Run Detection" }).click();
  await expect(page.getByRole("status")).toHaveText(/Detection completed · [1-9]\d* new ML alerts · [1-9]\d* new rule alerts/);
  await expect(page.getByRole("cell", { name: "Rule", exact: true }).first()).toBeVisible();
  await expect(page.getByRole("cell", { name: "ML", exact: true }).first()).toBeVisible();
  await capture(page, "03-alert-comparison.png");
  await page.getByRole("link", { name: "Dashboard" }).click();
  await expect(page.getByRole("heading", { name: "49", exact: true })).toBeVisible();
  await expect(page.getByText("Out-of-order timestamps: 2")).toBeVisible();
  await capture(page, "01-dashboard.png");

  await page.getByRole("link", { name: "Alerts", exact: true }).click();
  await page.getByRole("combobox", { name: "Alert type", exact: true }).selectOption("rule");
  await page.getByLabel("User", { exact: true }).fill("admin1");
  await page.getByRole("button", { name: "Apply Filters" }).click();
  await page.getByRole("row").filter({ hasText: "3 denials for one user" }).getByRole("link").click();
  await expect(page.getByRole("heading", { name: "Rule: Repeated access denied" })).toBeVisible();
  await page.getByRole("combobox", { name: "Status", exact: true }).selectOption("false_positive");
  await page.getByLabel("Case notes").fill("Planned patching window");
  await page.getByLabel("Add analyst note").fill("Verified the denial against the synthetic maintenance sample.");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("status")).toHaveText("Alert updated.");
  await page.reload();
  await expect(page.getByRole("combobox", { name: "Status", exact: true })).toHaveValue("false_positive");
  await expect(page.getByLabel("Case notes")).toHaveValue("Planned patching window");
  await expect(page.getByText("Verified the denial against the synthetic maintenance sample.")).toBeVisible();
  await page.getByRole("link", { name: "Investigate timeline" }).click();
  await expect(page.getByRole("heading", { name: "Related Activity" })).toBeVisible();
  await expect(page.getByText("Admin login for patching window")).toBeVisible();
  await expect(page.getByText("Alert event", { exact: true })).toBeVisible();
  await capture(page, "04-incident-timeline.png");

  await page.getByRole("link", { name: "Model Summary" }).click();
  await expect(page.getByRole("heading", { name: "Run #1: Isolation Forest" })).toBeVisible();
  await page.getByRole("link", { name: "Detection Gaps" }).click();
  await expect(page.getByText(/Run #1 · [1-9]\d* rule-only events/)).toBeVisible();
  await capture(page, "05-detection-gaps.png");

  await page.getByRole("link", { name: "Logs" }).click();
  const log = "timestamp=2026-03-10T09:00:00 source=app message=\"Browser synthetic upload\"\n";
  await page.getByLabel("Log file").setInputFiles({
    name: "browser-smoke.log", mimeType: "text/plain", buffer: Buffer.from(log)
  });
  await page.getByRole("button", { name: "Upload", exact: true }).click();
  await expect(page.getByRole("status")).toHaveText("Imported browser-smoke.log · 1 events");
  await expect(page.getByRole("cell").filter({ hasText: "Browser synthetic upload" })).toBeVisible();
  expect(pageErrors).toEqual([]);
});
