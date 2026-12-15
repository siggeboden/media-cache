// usage: node tools/render.js <file.html> <out.png>
// ASPECT GUARD (owner 2026-12-15): before the screenshot, every <img> and CSS background image is checked. If a photo
// is drawn with another width/height ratio than its own (stretched or squeezed > 1 %), nothing is written and the
// process exits with code 3. object-fit cover/contain and background-size cover/contain/auto never distort.
const {chromium}=require('playwright');const TOL=0.01;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:1});
await p.goto('file://'+require('path').resolve(process.argv[2]));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
const bad=await p.evaluate(async(TOL)=>{const out=[];const err=(nw,nh,w,h)=>Math.abs((nw/nh)/(w/h)-1);
 for(const im of document.images){if(!im.naturalWidth)continue;const fit=getComputedStyle(im).objectFit;const r=im.getBoundingClientRect();
  if(fit==='fill'&&r.width&&r.height){const e=err(im.naturalWidth,im.naturalHeight,r.width,r.height);
   if(e>TOL)out.push(`<img src=${im.getAttribute('src')}> ${im.naturalWidth}x${im.naturalHeight} drawn ${Math.round(r.width)}x${Math.round(r.height)} (${(e*100).toFixed(1)}%)`)}}
 for(const el of document.querySelectorAll('*')){const cs=getComputedStyle(el);const m=/url\("?(.*?)"?\)/.exec(cs.backgroundImage);if(!m)continue;
  const sz=cs.backgroundSize.split(',')[0].trim().split(/\s+/);if(sz.length<2||sz.includes('auto')||sz[0]==='cover'||sz[0]==='contain')continue;
  const im=new Image();im.src=m[1];try{await im.decode()}catch(e){continue}const r=el.getBoundingClientRect();
  const px=(v,box)=>v.endsWith('%')?parseFloat(v)/100*box:parseFloat(v);const w=px(sz[0],r.width),h=px(sz[1],r.height);
  if(w&&h){const e=err(im.naturalWidth,im.naturalHeight,w,h);if(e>TOL)out.push(`background ${m[1]} ${im.naturalWidth}x${im.naturalHeight} drawn ${Math.round(w)}x${Math.round(h)} (${(e*100).toFixed(1)}%)`)}}
 return out},TOL);
if(bad.length){console.error('ASPECT GUARD: distorted image(s), not rendered. Crop first (tools/aspect.py cover) or use object-fit:cover.\n  '+bad.join('\n  '));await b.close();process.exit(3)}
await p.screenshot({path:process.argv[3]});await b.close()})();
