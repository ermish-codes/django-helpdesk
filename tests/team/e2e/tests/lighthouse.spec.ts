import { test, expect } from "@playwright/test";
import lighthouse from "lighthouse";
import * as chromeLauncher from "chrome-launcher";

test.describe("Lighthouse Audit", () => {

  test("Homepage Lighthouse audit (accessibility, best practices, SEO)", async () => {
    // Launch Chrome for Lighthouse
    const chrome = await chromeLauncher.launch({ chromeFlags: ["--headless"] });
    
    try {
      const options = {
        logLevel: "error",
        output: "json",
        onlyCategories: ["accessibility", "best-practices", "seo"],
        port: chrome.port,
      };
      
      const runnerResult = await lighthouse("http://localhost:8000/", options);
      const lhr = runnerResult.lhr;
      
      console.log("\n=== LIGHTHOUSE RESULTS (Homepage) ===");
      console.log("Accessibility Score: " + (lhr.categories.accessibility.score * 100));
      console.log("Best Practices Score: " + (lhr.categories["best-practices"].score * 100));
      console.log("SEO Score: " + (lhr.categories.seo.score * 100));
      
      // Log failed audits
      Object.values(lhr.categories.accessibility.auditRefs).forEach(ref => {
        const audit = lhr.audits[ref.id];
        if (audit && audit.score !== null && audit.score < 1) {
          console.log("[accessibility] " + audit.id + ": " + audit.title + " (score: " + audit.score + ")");
        }
      });
      
      // Assert accessibility score >= 80 (reasonable threshold)
      expect(lhr.categories.accessibility.score).toBeGreaterThanOrEqual(0.8);
      
    } finally {
      await chrome.kill();
    }
  }, 60000);

  test("Login page Lighthouse audit", async () => {
    const chrome = await chromeLauncher.launch({ chromeFlags: ["--headless"] });
    
    try {
      const options = {
        logLevel: "error",
        output: "json",
        onlyCategories: ["accessibility", "best-practices", "seo"],
        port: chrome.port,
      };
      
      const runnerResult = await lighthouse("http://localhost:8000/login/", options);
      const lhr = runnerResult.lhr;
      
      console.log("\n=== LIGHTHOUSE RESULTS (Login) ===");
      console.log("Accessibility Score: " + (lhr.categories.accessibility.score * 100));
      console.log("Best Practices Score: " + (lhr.categories["best-practices"].score * 100));
      console.log("SEO Score: " + (lhr.categories.seo.score * 100));
      
      expect(lhr.categories.accessibility.score).toBeGreaterThanOrEqual(0.8);
      
    } finally {
      await chrome.kill();
    }
  }, 60000);

});
