const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, AlignmentType, BorderStyle, Footer, PageNumber,
} = require('docx');

const FONT = 'Malgun Gothic';
const GREEN = '1F4D3A';
const GREY = '8A8A8A';
const path = require('path');
const specPath = process.argv[2];
const spec = JSON.parse(fs.readFileSync(specPath, 'utf-8'));
const baseDir = path.dirname(specPath);
const TITLE = spec.title;
const KICKER = spec.kicker;
const BYLINE = spec.byline;
const blocks = spec.blocks.map((b) => (b.img ? { ...b, img: { ...b.img, file: path.resolve(baseDir, b.img.file) } } : b));

// ───────── DOCX ─────────
const lineRuns = (lines, o = {}) =>
  lines.map((t, i) => new TextRun({ text: t, break: i ? 1 : 0, font: o.font || FONT, size: o.size || 22, italics: !!o.italics, color: o.color }));
const centered = (children, after = 360, line = 372) =>
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line, after }, children });

const body = [
  centered([new TextRun({ text: KICKER, font: FONT, size: 20, color: GREY })], 100),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 380, after: 280 }, children: [new TextRun({ text: TITLE, font: FONT, size: 38, color: GREEN })] }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 520 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: 'D9D9D9', space: 12 } },
    children: [new TextRun({ text: BYLINE, font: FONT, size: 19, color: GREY })],
  }),
];
for (const b of blocks) {
  if (b.p) body.push(centered(lineRuns(b.p), b.after ?? 400));
  else if (b.label) body.push(centered(lineRuns(b.label, { font: 'Georgia', italics: true, size: 24 }), 300, 348));
  else if (b.img) {
    body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 80 }, keepNext: true,
      children: [new ImageRun({ type: 'png', data: fs.readFileSync(b.img.file), transformation: { width: b.img.w, height: b.img.h }, altText: { title: 'image', description: b.img.alt, name: 'image' } })] }));
    if (b.caption.length) body.push(centered(lineRuns(b.caption, { size: 18, color: GREY }), 40, 300));
    body.push(centered(lineRuns([b.credit], { size: 16, color: GREY }), 440, 280));
  }
}

const doc = new Document({
  creator: '다비드스트링',
  title: '엔리코 마르케티 Enrico Marchetti',
  styles: { default: { document: { run: { font: FONT, size: 22 } } } },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1500, right: 1500 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: '다비드스트링  ·  ', font: FONT, size: 16, color: GREY }),
      new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY }) ] })] }) },
    children: body,
  }],
});

// ───────── HTML ─────────
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const lh = (lines) => lines.map(esc).join('<br>');
let h = '';
for (const b of blocks) {
  if (b.p) h += `<p${b.after ? ' class="tight"' : ''}>${lh(b.p)}</p>\n`;
  else if (b.label) h += `<p class="label">${lh(b.label)}</p>\n`;
  else if (b.img) {
    const data = fs.readFileSync(b.img.file).toString('base64');
    h += `<figure><img src="data:image/png;base64,${data}" alt="${esc(b.img.alt)}" style="max-width:${b.img.w > 400 ? '100%' : b.img.w + 'px'}"><figcaption>${lh(b.caption)}${b.caption.length ? '' : ''}<span>${esc(b.credit)}</span></figcaption></figure>\n`;
  }
}
const css = `
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#333;font-family:"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif;text-align:center;word-break:keep-all;overflow-wrap:break-word}
main{max-width:720px;margin:0 auto;padding:56px 24px 80px}
.kicker{margin:0 0 14px;color:#8a8a8a;font-size:15px}
h1{margin:0 0 34px;color:#1f4d3a;font-size:30px;font-weight:400;line-height:1.45}
.by{margin:0 0 44px;padding-bottom:26px;border-bottom:1px solid #e2e2e2;color:#8a8a8a;font-size:14px}
p{margin:0 0 2.2em;font-size:18px;line-height:2}
p.tight{margin-bottom:.6em}
p.label{font-family:Georgia,serif;font-style:italic;font-size:19px;line-height:1.85;margin-bottom:1.6em}
figure{margin:2.4em 0 2.6em}
figure img{height:auto;width:100%}
figcaption{margin-top:.8em;color:#8a8a8a;font-size:14px;line-height:1.7}
figcaption span{display:block;margin-top:.3em;font-size:12.5px}
@media(max-width:640px){main{padding:36px 18px 56px}h1{font-size:23px}p{font-size:16.5px}}
`;
const html = `<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(TITLE)} | 다비드스트링</title><style>${css}</style></head><body><main>\n<p class="kicker">${KICKER}</p>\n<h1>${esc(TITLE)}</h1>\n<p class="by">${esc(BYLINE.replace(/ {2}/g, ' '))}</p>\n${h}</main></body></html>`;

(async () => {
  const outDir = process.argv[3];
  const base = spec.outBase;
  fs.writeFileSync(`${outDir}/${base}.docx`, await Packer.toBuffer(doc));
  fs.writeFileSync(`${outDir}/${base}.html`, html);
  console.log('ok');
})();
