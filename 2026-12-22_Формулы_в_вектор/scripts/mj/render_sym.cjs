const fs = require('fs');
const MathJax = require('@mathjax/src');
const items = JSON.parse(fs.readFileSync('../sym_mathml.json', 'utf8'));
MathJax.init({
  loader: { load: ['input/mml', 'output/svg', 'adaptors/liteDOM'] },
  output: { font: 'mathjax-stix2', linebreaks: { inline: false, automatic: false } },
  svg: { fontCache: 'none' },
}).then(async (MJ) => {
  const ad = MJ.startup.adaptor;
  fs.mkdirSync('../svgsym', { recursive: true });
  const meta = [];
  for (let i = 0; i < items.length; i++) {
    const disp = items[i].includes('display="block"');
    const node = await MJ.mathml2svgPromise(items[i], { display: false });
    const full = ad.outerHTML(node);
    let s = full.slice(full.indexOf('<svg'), full.lastIndexOf('</svg>') + 6);
    const head = s.slice(0, s.indexOf('>'));
    const g = (a) => { const m = head.match(new RegExp(' ' + a + '="([^"]*)"')); return m ? m[1] : ''; };
    const w = g('width'), h = g('height'), st = g('style');
    if (!head.includes('xmlns=')) s = s.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ');
    fs.writeFileSync(`../svgsym/s${String(i + 1).padStart(3, '0')}.svg`, s);
    meta.push({ i: i + 1, disp, w, h, style: st });
  }
  fs.writeFileSync('../svgsym/meta.json', JSON.stringify(meta, null, 1));
  console.log('done', items.length);
}).catch(e => { console.error(e); process.exit(1); });
