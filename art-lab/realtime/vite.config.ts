import { defineConfig } from "vite";
import path from "node:path";
import fs from "node:fs";

const REPO_ROOT = path.resolve(__dirname, "../..");

const MIME: Record<string, string> = {
  ".glb": "model/gltf-binary",
  ".gltf": "model/gltf+json",
  ".json": "application/json",
  ".hdr": "application/octet-stream",
  ".exr": "application/octet-stream",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
  ".webp": "image/webp",
  ".ktx2": "image/ktx2",
  ".bin": "application/octet-stream",
  ".mp4": "video/mp4",
  ".webm": "video/webm",
  ".md": "text/markdown; charset=utf-8",
  ".html": "text/html; charset=utf-8",
};

function serveLabStatic() {
  const prefixes = ["/art-lab/", "/assets/", "/world-pack/", "/art-source/", "/shared-assets/", "/cities/", "/packages/", "/examples/"];
  const attach = (server: any) => {
    server.middlewares.use((req: any, res: any, next: any) => {
      const urlPath = (req.url || "").split("?")[0];
      if (!prefixes.some((p) => urlPath.startsWith(p))) return next();
      const safeRel = path.normalize(decodeURIComponent(urlPath)).replace(/^(\.\.[/\\])+/, "");
      const filePath = path.join(REPO_ROOT, safeRel);
      if (!filePath.startsWith(REPO_ROOT)) return next();
      if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
        const ext = path.extname(filePath).toLowerCase();
        res.setHeader("Content-Type", MIME[ext] || "application/octet-stream");
        res.setHeader("Cache-Control", "no-cache");
        fs.createReadStream(filePath).pipe(res);
        return;
      }
      next();
    });
  };
  return {
    name: "hainan-art-lab-static",
    configureServer: attach,
    configurePreviewServer: attach,
  };
}

export default defineConfig({
  plugins: [serveLabStatic()],
  server: {
    host: "127.0.0.1",
    port: 5190,
    strictPort: true,
    fs: {
      allow: [REPO_ROOT],
    },
  },
  build: {
    target: "es2022",
    outDir: "dist",
    rollupOptions: {
      input: {
        living: path.resolve(__dirname, "living.html"),
        artlab3: path.resolve(__dirname, "artlab3.html"),
        artlab4: path.resolve(__dirname, "artlab4.html"),
        artlab2: path.resolve(__dirname, "artlab2.html"),
        review_r3: path.resolve(__dirname, "review_r3.html"),
        city: path.resolve(__dirname, "city.html"),
        lab: path.resolve(__dirname, "lab.html"),
        review: path.resolve(__dirname, "review.html"),
      },
    },
  },
});
