// node shot.cjs out.png mode url[,url..] [clip] [t] ; mode body|face
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const G=process.env.G||'/home/user/game/browser-remaster';const s=http.createServer((q,r)=>{let u=q.url.split('?')[0];let f=u.startsWith('/w/')?'/tmp/w/'+u.slice(3):G+u;if(!fs.existsSync(f)){r.writeHead(404);return r.end()}const e=path.extname(f);r.writeHead(200,{'content-type':{'.html':'text/html','.js':'text/javascript','.json':'application/json'}[e]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage();p.on('console',m=>m.type()=='error'&&console.log(m.text()));await p.goto(`http://localhost:${s.address().port}/w/view/view.html`);await p.waitForFunction('window.OK');
const [,,out,mode,urls,clip='idle',t='0.5',ex='{}']=process.argv;let i=0;for(const u of urls.split(',')){console.log((await p.evaluate(([u,c,t,ex])=>show(u,c==='none'?null:c,+t,ex),[u,clip,t,JSON.parse(ex)])).join(' '));
for(const y of [0,90,-90,180]){const d=await p.evaluate(([y,m])=>m==='face'?shot(420,480,y,1.0*window.FY||1.64,.17):shot(420,900,y,.93,1.0),[y,mode]);fs.writeFileSync(`${process.env.PF||"/tmp/w/s_"}${i++}.png`,Buffer.from(d.split(',')[1],'base64'))}}
await b.close();s.close();require('child_process').execSync(`/tmp/w/v/bin/python -c "
from PIL import Image
n=${i};I=[Image.open(f'${process.env.PF||"/tmp/w/s_"}{k}.png').convert('RGB') for k in range(n)];w,h=I[0].size;o=Image.new('RGB',(w*4,h*(n//4)))
for k,a in enumerate(I):o.paste(a,(k%4*w,k//4*h))
o.save('${out}')"`)})();
