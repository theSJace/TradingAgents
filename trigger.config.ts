import { defineConfig } from "@trigger.dev/sdk";
import { pythonExtension } from "@trigger.dev/python/extension";

export default defineConfig({
  project: process.env.TRIGGER_PROJECT_REF || "proj_vpjwiwiypwhltygjavtw",
  dirs: ["./trigger"],
  runtime: "node",
  logLevel: "info",
  maxDuration: 3600, // 1 hour - analysis pipeline needs time for multiple LLM calls

  retries: {
    enabledInDev: false,
    default: {
      maxAttempts: 3,
      minTimeoutInMs: 1000,
      maxTimeoutInMs: 10000,
      factor: 2,
      randomize: true,
    },
  },

  build: {
    autoDetectExternal: true,
    keepNames: true,
    minify: false,
    extensions: [
      pythonExtension({
        scripts: ["./scripts/**/*.py", "./tradingagents/**/*.py", "./cli/**/*.py"],
        requirementsFile: "./requirements.txt",
        devPythonBinaryPath: ".venv/bin/python",
      }),
    ],
  },
});
