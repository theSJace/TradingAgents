import { defineConfig } from "@trigger.dev/sdk";
import { pythonExtension } from "@trigger.dev/build/extensions/python";

export default defineConfig({
  project: process.env.TRIGGER_PROJECT_REF || "<your-project-ref>",
  dirs: ["./trigger"],
  runtime: "node",
  logLevel: "info",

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
