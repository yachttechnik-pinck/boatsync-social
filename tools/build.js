// Erzeugt aus content/posts.json die Bilder (docs/m/<id>/<n>.jpg) und schedule.json.
// Aufruf: node tools/build.js   (braucht Playwright mit Chromium)
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path');
const ROOT=path.dirname(__dirname);
(async()=>{
 const posts=JSON.parse(fs.readFileSync(path.join(ROOT,'content/posts.json'),'utf8'));
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
 await p.goto('file://'+path.join(ROOT,'tools/slide.html'));await p.waitForTimeout(400);
 const schedule=[];
 for(const post of posts){
  const dir=path.join(ROOT,'docs/m',post.id);fs.mkdirSync(dir,{recursive:true});
  const media=[];
  if(post.type==='reel'){
   const f=path.basename(post.video);fs.copyFileSync(path.join(ROOT,'content/video',f),path.join(dir,f));media.push(`m/${post.id}/${f}`);
  } else {
   for(let i=0;i<post.slides.length;i++){
    await p.evaluate(([s,i,n])=>renderSlide(s,i,n),[post.slides[i],i,post.slides.length]);
    await p.evaluate(()=>document.fonts.ready);
    const f=`${i+1}.jpg`;await p.screenshot({path:path.join(dir,f),type:'jpeg',quality:92});media.push(`m/${post.id}/${f}`);
   }
  }
  schedule.push({id:post.id,when:post.when,type:post.type,media,caption:post.caption});
 }
 fs.writeFileSync(path.join(ROOT,'schedule.json'),JSON.stringify(schedule,null,2));
 const tpl=fs.readFileSync(path.join(ROOT,'tools/plan.html'),'utf8');
 fs.writeFileSync(path.join(ROOT,'docs/plan.html'),tpl.replace('__SCHEDULE__',JSON.stringify(schedule).replace(/</g,'\\u003c')));
 await b.close();console.log(`${schedule.length} Beiträge gebaut`);
})();
