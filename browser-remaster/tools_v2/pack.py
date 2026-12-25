# Builds dist/: the web version, with GLB models wrapped as JSON so any static host serves them.
import base64,json,os,shutil,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=sys.argv[1]
shutil.rmtree(D,ignore_errors=True);os.makedirs(D+'/assets')
for d in('src','vendor','assets/world','assets/ui'):shutil.copytree(f'{R}/{d}',f'{D}/{d}',ignore=shutil.ignore_patterns('*.md','LICENSE'))
for f in os.listdir(R+'/assets'):
    p=f'{R}/assets/{f}'
    if f.endswith('.glb'):json.dump({'glb':base64.b64encode(open(p,'rb').read()).decode()},open(f'{D}/assets/{f[:-4]}.json','w'))
    elif f.endswith('.json'):shutil.copy(p,D+'/assets/')
json.dump({f[:-4]:base64.b64encode(open(f'{R}/assets/voice/{f}','rb').read()).decode() for f in sorted(os.listdir(R+'/assets/voice'))},open(D+'/assets/voice.json','w'))
h=open(R+'/index.html').read().replace('<meta name="viewport"','<meta name="packed" content="1">\n<meta name="viewport"',1);open(D+'/index.html','w').write(h)
