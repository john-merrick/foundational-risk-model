// Print an HTML page in deck/ to A4 PDF (backgrounds on).
// Usage: node deck/print_pdf.js [input.html] [output.pdf]  (defaults: tearsheet.html → ASX_Risk_Foundation_tearsheet.pdf)
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [inp = "tearsheet.html", outName = "ASX_Risk_Foundation_tearsheet.pdf"] = process.argv.slice(2);
  const b = await chromium.launch();
  const pg = await b.newPage();
  await pg.goto("file://" + path.join(__dirname, inp));
  const out = path.join(__dirname, outName);
  await pg.pdf({ path: out, format: "A4", printBackground: true, margin: { top: 0, bottom: 0, left: 0, right: 0 } });
  await b.close();
  console.log(out);
})();
