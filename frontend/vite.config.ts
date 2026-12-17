import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
export default defineConfig({
  plugins: [
    tailwindcss(),
    {
      name: "offline",
      closeBundle() {
        const notices = [
          "react",
          "react-dom",
          "scheduler",
          "lucide-react",
          "tailwindcss",
        ]
          .map(
            (pkg) =>
              pkg +
              "\n" +
              readFileSync("node_modules/" + pkg + "/LICENSE", "utf8"),
          )
          .join("\n\n");
        writeFileSync("dist/licenses.txt", notices);
        const paths = [
          "/",
          "/manifest.webmanifest",
          "/icon192.png",
          "/icon512.png",
          ...readdirSync("dist/assets").map((i) => "/assets/" + i),
        ];
        const sw = readFileSync("sw.js", "utf8");
        const hash = createHash("sha256")
          .update(paths.join() + sw + readFileSync("dist/index.html"))
          .digest("hex")
          .slice(0, 12);
        writeFileSync(
          "dist/sw.js",
          sw
            .replace("__FILES__", JSON.stringify(paths))
            .replace("__HASH__", hash),
        );
      },
    },
  ],
});
