// 장면 HTML을 프레임마다 캡처해서 mp4로 만듦.
//   node story_anim/render.js <장면이름> <길이(초)> <출력.mp4>
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const path = require("path");

(async () => {
  const [name, dur, out] = [process.argv[2], parseFloat(process.argv[3]), process.argv[4]];
  const fps = 30, n = Math.round(dur * fps);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1080 } });
  await page.goto("file://" + path.resolve(__dirname, "scenes.html"));
  await page.evaluate(() => document.fonts.ready);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < n; i++) {
    await page.evaluate(([nm, t]) => window.render(nm, t), [name, i / fps]);
    ff.stdin.write(await page.screenshot({ type: "png" }));
  }
  ff.stdin.end();
  await new Promise(r => ff.on("close", r));
  await browser.close();
  console.log(out, n, "frames");
})();
