import { schedules, task } from "@trigger.dev/sdk";
import { python } from "@trigger.dev/python";

/**
 * Watchlist of tickers to analyze on each scheduled run.
 * Update this array or load it from an external source (DB, env, etc.)
 */
const WATCHLIST = ["SPY", "AAPL", "MSFT", "NVDA", "TSLA"];

/**
 * Scheduled task that runs the TradingAgents analysis for every ticker
 * in the watchlist.
 *
 * Attach a schedule via the Trigger.dev dashboard or imperatively with:
 *   await schedules.create({
 *     task: portfolioAnalysis.id,
 *     cron: "0 9 * * 1-5",
 *     timezone: "America/New_York",
 *   });
 */
function normalizeDate(input: string | Date): string {
  const d = typeof input === "string" ? new Date(input) : input;
  return d.toISOString().split("T")[0];
}

export const portfolioAnalysis = schedules.task({
  id: "portfolio-analysis",
  run: async (payload) => {
    const runDate = normalizeDate(payload.timestamp);
    const results: Array<{
      ticker: string;
      status: "ok" | "error";
      reportPath?: string;
      signal?: string;
      error?: string;
    }> = [];

    console.log(`[portfolio-analysis] Starting watchlist analysis for ${runDate}`);
    console.log(`[portfolio-analysis] Tickers: ${WATCHLIST.join(", ")}`);

    for (const ticker of WATCHLIST) {
      console.log(`[portfolio-analysis] Analyzing ${ticker}...`);

      try {
        // Run the headless Python script with env vars
        const output = await python.runScript("./scripts/run_analysis.py", [
          ticker,
          runDate,
          "--analysts",
          "market,news,fundamentals",
          "--provider",
          process.env.LLM_PROVIDER || "zai",
          "--deep-think",
          process.env.DEEP_THINK_MODEL || "glm-5.1",
          "--quick-think",
          process.env.QUICK_THINK_MODEL || "glm-4.5-air",
          "--research-depth",
          process.env.RESEARCH_DEPTH || "1",
          "--output-dir",
          "./reports",
          "--output-language",
          process.env.OUTPUT_LANGUAGE || "English",
        ], {
          env: Object.fromEntries(
            Object.entries({
              OPENAI_API_KEY: process.env.OPENAI_API_KEY,
              ANTHROPIC_API_KEY: process.env.ANTHROPIC_API_KEY,
              GOOGLE_API_KEY: process.env.GOOGLE_API_KEY,
              AZURE_OPENAI_API_KEY: process.env.AZURE_OPENAI_API_KEY,
              AZURE_OPENAI_ENDPOINT: process.env.AZURE_OPENAI_ENDPOINT,
              MARKETSTACK_API_KEY: process.env.MARKETSTACK_API_KEY,
              ZAI_API_KEY: process.env.ZAI_API_KEY,
            }).filter(([_, v]) => v !== undefined && v !== "")
          ),
        });

        // Parse the JSON result emitted by the script
        const lines = output.stdout.split("\n");
        const jsonLine = lines.find((l) => l.startsWith("{"));
        const parsed = jsonLine ? JSON.parse(jsonLine) : {};

        results.push({
          ticker,
          status: "ok",
          reportPath: parsed.report_path,
          signal: parsed.signal,
        });

        console.log(`[portfolio-analysis] ${ticker} complete → ${parsed.signal}`);
      } catch (err: any) {
        console.error(`[portfolio-analysis] ${ticker} failed:`, err.message);
        results.push({
          ticker,
          status: "error",
          error: err.message,
        });
      }
    }

    const okCount = results.filter((r) => r.status === "ok").length;
    const errorCount = results.filter((r) => r.status === "error").length;

    console.log(
      `[portfolio-analysis] Done. ${okCount} succeeded, ${errorCount} failed.`
    );

    return {
      date: runDate,
      tickersAnalyzed: WATCHLIST.length,
      succeeded: okCount,
      failed: errorCount,
      results,
    };
  },
});
