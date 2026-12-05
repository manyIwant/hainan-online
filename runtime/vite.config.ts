import { defineConfig } from "vite";
import path from "node:path";
import fs from "node:fs";

const REPO_ROOT = path.resolve(__dirname, "..");

/**
 * Serve ../assets and ../world directly during dev & preview without duplicating GBs of assets.
 */
function serveRepoStatic() {
  const prefixes = ["/assets/", "/world/", "/renders/"];
  const mime: Record<string, string> = {
    ".glb": "model/gltf-binary",
    ".gltf": "model/gltf+json",
    ".json": "application/json",
    ".hdr": "application/octet-stream",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".ktx2": "image/ktx2",
  };
  const attachStatic = (server: any) => {
    server.middlewares.use((req: any, res: any, next: any) => {
      const urlPath = (req.url || "").split("?")[0];
      if (!prefixes.some((p) => urlPath.startsWith(p))) return next();
      const filePath = path.join(REPO_ROOT, decodeURIComponent(urlPath));
      if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
        const ext = path.extname(filePath).toLowerCase();
        res.setHeader("Content-Type", mime[ext] || "application/octet-stream");
        res.setHeader("Cache-Control", "public, max-age=3600");
        fs.createReadStream(filePath).pipe(res);
        return;
      }
      next();
    });
  };
  return {
    name: "hainan-repo-static",
    configureServer: attachStatic,
    configurePreviewServer: attachStatic,
  };
}

export default defineConfig({
  plugins: [serveRepoStatic()],
  server: {
    host: "0.0.0.0",
    port: 4173,
    fs: {
      allow: [REPO_ROOT],
    },
  },
  build: {
    target: "es2022",
    outDir: "dist",
    rollupOptions: {
      input: {
        main: path.resolve(__dirname, "index.html"),
        inspector: path.resolve(__dirname, "inspector.html"),
        v4lab: path.resolve(__dirname, "v4-lab.html"),
      },
    },
  },
});
