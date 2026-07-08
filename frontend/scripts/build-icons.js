// Génère les icônes bitmap (build/icon.ico pour Windows, build/icon.png pour
// Linux) à partir du SVG source — le SVG reste la seule source de vérité.
// Lancé automatiquement par les scripts `dist:*` et par la CI de release.

const fs = require("fs");
const path = require("path");
const { Resvg } = require("@resvg/resvg-js");
const pngToIcoModule = require("png-to-ico");
const pngToIco = pngToIcoModule.default || pngToIcoModule;

const SVG_PATH = path.join(__dirname, "..", "src", "assets", "meetmark-icon.svg");
const BUILD_DIR = path.join(__dirname, "..", "build");
const ICO_SIZES = [16, 24, 32, 48, 64, 128, 256];
const LINUX_PNG_SIZE = 512;

function renderPng(svg, size) {
  const resvg = new Resvg(svg, { fitTo: { mode: "width", value: size } });
  return resvg.render().asPng();
}

async function main() {
  const svg = fs.readFileSync(SVG_PATH, "utf-8");
  fs.mkdirSync(BUILD_DIR, { recursive: true });

  const icoBuffers = ICO_SIZES.map((size) => renderPng(svg, size));
  const ico = await pngToIco(icoBuffers);
  fs.writeFileSync(path.join(BUILD_DIR, "icon.ico"), ico);

  fs.writeFileSync(path.join(BUILD_DIR, "icon.png"), renderPng(svg, LINUX_PNG_SIZE));

  console.log(`[icons] build/icon.ico (${ICO_SIZES.join(", ")} px) et build/icon.png (${LINUX_PNG_SIZE} px) générés depuis ${path.basename(SVG_PATH)}`);
}

main().catch((e) => {
  console.error("[icons] échec :", e.message);
  process.exit(1);
});
