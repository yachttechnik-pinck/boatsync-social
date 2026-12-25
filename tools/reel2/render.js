const {chromium}=require('playwright');
(async()=>{const [out,mode]=process.argv.slice(2);const fs=require('fs');fs.mkdirSync(out,{recursive:true});
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
 await p.goto('file://'+__dirname+'/'+(process.argv[4]||'reel2.html'));await p.waitForTimeout(800);
 const total=await p.evaluate(()=>TOTAL);
 const times=mode==='preview'?[1.6,3.5,5.5,7.2,8.6,10.5,11.4,12.6,13.6,16.5]:[...Array(Math.round(total*30)).keys()].map(i=>i/30);
 let i=0;for(const t of times){await p.evaluate(t=>render(t),t);await p.screenshot({path:`${out}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:90});i++}
 await b.close();console.log(total)})();
