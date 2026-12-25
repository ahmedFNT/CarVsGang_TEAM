// close-ups: node zoom.cjs out.png "url|yaw|cy|hh|cx|clip|t" ...
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const G='/home/user/game/browser-remaster';const s=http.createServer((q,r)=>{let u=q.url.split('?')[0];let f=u.startsWith('/w/')?'/tmp/w/'+u.slice(3):G+u;if(!fs.existsSync(f)){r.writeHead(404);return r.end()}const e=path.extname(f);r.writeHead(200,{'content-type':{'.html':'text/html','.js':'text/javascript','.json':'application/json'}[e]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage();await p.goto(`http://localhost:${s.address().port}/w/view/view.html`);await p.waitForFunction('window.OK');
const a=process.argv.slice(3);let last='';const out=process.argv[2];for(let i=0;i<a.length;i++){const [u,y,cy,hh,cx,clip='idle',t='0.5']=a[i].split('|');const k=u+clip+t;if(k!==last){await p.evaluate(([u,c,t])=>show(u,c,+t),[u,clip,t]);last=k}const d=await p.evaluate(([y,cy,hh,cx])=>shot(480,560,y,cy,hh,cx),[+y,+cy,+hh,+(cx||0)]);fs.writeFileSync(`${out}.${i}.png`,Buffer.from(d.split(',')[1],'base64'))}
await b.close();s.close();require('child_process').execSync(`/tmp/w/v/bin/python -c "
from PIL import Image
n=${a.length};c=min(n,${process.env.C||4});I=[Image.open(f'${out}.{k}.png').convert('RGB') for k in range(n)];w,h=I[0].size;o=Image.new('RGB',(w*c,h*(-(-n//c))))
for k,a in enumerate(I):o.paste(a,(k%c*w,k//c*h))
o.save('${out}')"`)})();
