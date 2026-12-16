// Print deck/tearsheet.html to deck/ASX_Risk_Foundation_tearsheet.pdf (A4, backgrounds on).
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage();
  await pg.goto("file://" + path.join(__dirname, "tearsheet.html"));
  const out = path.join(__dirname, "ASX_Risk_Foundation_tearsheet.pdf");
  await pg.pdf({ path: out, format: "A4", printBackground: true, margin: { top: 0, bottom: 0, left: 0, right: 0 } });
  await b.close();
  console.log(out);
})();
