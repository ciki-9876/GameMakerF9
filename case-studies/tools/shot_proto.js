// 用法: node shot_proto.js <html> <out-prefix> <w> <h> "query1" "query2" ...
// 例: THREE_DIR=/path/to/node_modules/three node shot_proto.js kindle/proto/index.html out/k 960 600 "t=0.2" "t=14&fov=wide"
// three.js 的 CDN 请求会被转到本地 THREE_DIR，所以离线/受限网络也能截图。
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [html, out, w, h, ...qs] = process.argv.slice(2);
  const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const p = await b.newPage({viewport:{width:+w,height:+h}});
  const errs=[]; p.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); p.on('pageerror',e=>errs.push(String(e)));
  await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', r => {
    const f = r.request().url().split('three@0.187.0/')[1];
    r.fulfill({ path: path.join(process.env.THREE_DIR || 'node_modules/three', f), contentType: 'text/javascript' });
  });
  for (let i=0;i<qs.length;i++){
    await p.goto('file://'+path.resolve(html)+'?'+qs[i]);
    await p.waitForFunction(()=>window.__frames>(window.__wantFrames||3), null, {timeout:240000});
    await p.waitForTimeout(400);
    await p.screenshot({path:`${out}_${i}.png`});
    console.log('ok', qs[i]);
  }
  console.log('errors', JSON.stringify(errs.slice(0,8)));
  await b.close();
})();
