// 장면 HTML을 프레임마다 캡처해서 mp4로 만듦.
//   node story_anim/render.js <html> <길이(초)> <출력.mp4> [폭] [높이] [cues.json] [장면이름]
// html은 window.render(t) (또는 render(장면이름, t))를 제공해야 함. cues.json은 window.CUES로 들어감.
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

(async () => {
  const [html, dur, out] = [process.argv[2], parseFloat(process.argv[3]), process.argv[4]];
  const w = parseInt(process.argv[5] || "1080"), h = parseInt(process.argv[6] || "1080");
  const cues = process.argv[7] ? JSON.parse(fs.readFileSync(process.argv[7], "utf8")) : null;
  const scene = process.argv[8] || null;
  const fps = 30, n = Math.round(dur * fps);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto("file://" + path.resolve(html));
  await page.evaluate(c => { window.CUES = c; return document.fonts.ready; }, cues);
  await page.waitForTimeout(1500);   // 일러스트 이미지 디코딩 대기
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < n; i++) {
    await page.evaluate(([s, t]) => s ? window.render(s, t) : window.render(t), [scene, i / fps]);
    const buf = await page.screenshot({ type: "png" });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  await new Promise(r => ff.on("close", r));
  await browser.close();
  console.log(out, n, "frames");
})();
