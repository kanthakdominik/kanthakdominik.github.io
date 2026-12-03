// Renders .bpmn files with bpmn-js in headless Chromium and prints import warnings.
// Usage: node tools/diagrams/render.cjs <repo-root> <png-out-dir> <file.bpmn>...
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
(async () => {
  const repo = process.argv[2], out = process.argv[3], files = process.argv.slice(4);
  const lib = fs.readFileSync(path.join(repo,'node_modules/bpmn-js/dist/bpmn-viewer.production.min.js'),'utf8');
  const css = ['diagram-js.css','bpmn-js.css','bpmn-font/css/bpmn.css'].map(f=>{try{return fs.readFileSync(path.join(repo,'node_modules/bpmn-js/dist/assets',f),'utf8')}catch(e){return ''}}).join('\n');
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1200,height:700}});
  await p.setContent(`<style>${css} #c{width:1150px;height:650px}</style><div id=c></div><script>${lib}</script>`);
  for (const f of files) {
    const xml = fs.readFileSync(f,'utf8');
    const res = await p.evaluate(async (xml)=>{ const v = new BpmnJS({container:'#c'}); document.querySelector('#c').innerHTML=''; const v2=new BpmnJS({container:'#c'}); const r = await v2.importXML(xml); v2.get('canvas').zoom('fit-viewport'); return r.warnings.map(w=>w.message); }, xml);
    console.log(path.basename(f), 'warnings:', JSON.stringify(res));
    await p.screenshot({path: path.join(out, path.basename(f)+'.png')});
  }
  await b.close();
})();
