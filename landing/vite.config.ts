import { defineConfig } from "vite";
import { tanstackStart } from "@tanstack/react-start/plugin/vite";
import { nitro } from "nitro/vite";
import viteReact from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import tsConfigPaths from "vite-tsconfig-paths";

export default defineConfig({
  server: { port: 8080 },
  plugins: [
    tsConfigPaths({ projects: ["./tsconfig.json"] }),
    tailwindcss(),
    tanstackStart(),
    nitro({
      // Use the Vercel Nitro preset so the TanStack Start app deploys as a
      // Vercel-ready serverless/edge function. This can be overridden at build
      // time with the NITRO_PRESET environment variable.
      preset: "vercel",
    }),
    viteReact(),
  ],
});
