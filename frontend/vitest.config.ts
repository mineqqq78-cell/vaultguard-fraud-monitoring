import { defineConfig, mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: ["./src/tests/setup.ts"],
      reporters: ["default", "junit"],
      outputFile: { junit: "../outputs/reports/frontend-tests.xml" },
    },
  }),
);
