#!/usr/bin/env python3
"""Shared shelf of finished screens for maligantgroup.co.za.  Usage:
 screens.py stage SPEC.json     encode finished files onto the 'ready' branch (not live)
 screens.py list                what is waiting, and what is live
 screens.py publish ID [ID..]   put approved sets live ('all' = everything waiting)
SPEC: {"id":"celavi-fri-dec18","venue":"CE·LA·VI","date":"2026-12-18","items":[
 {"type":"opener","file":"/x.mp4","name":"op-celavi-fri-dec18","title":"..","sub":"..","poster":8,"loop":5},
 {"type":"screen"|"vertical","file":..,"name":..,"title":"DJ Nel","sub":"..","brand":"celavi","poster":7},
 {"type":"flyer","file":"/x.jpg","name":"gfx-..","title":..,"brand":..,"format":".. · 9:16"}]}"""
import json,os,re,shutil,subprocess as sp,sys,tempfile
REPO=os.environ.get('SCREENS_REPO','https://github.com/MALIGANT-GROUP/maligant-site')
ARR={'opener':'OPENERS','screen':'DJS','vertical':'VDJS','flyer':'GRAPHICS'}
SEC={'opener':'Openers','screen':'DJ screens','vertical':'Vertical DJ screens'}
def run(*a,cwd=None): return sp.run(a,cwd=cwd,check=True,capture_output=True,text=True).stdout
def git(d,*a): return run('git','-c','user.name=Maligant Group','-c','user.email=maligantgroup@gmail.com','-c','push.negotiate=true',*a,cwd=d)
def clone(branch):
    d=tempfile.mkdtemp(prefix=branch+'-'); run('git','clone','-q','--depth','1','--branch',branch,REPO,d,cwd='/'); return d
def push(branch,change,msg):
    """Fresh clone, apply, push; start again if another chat pushed first."""
    for n in range(4):
        d=clone(branch)
        try:
            change(d); git(d,'add','-A')
            if not git(d,'status','--porcelain').strip(): return False
            git(d,'commit','-qm',msg)
            r=sp.run(['git','-c','push.negotiate=true','push','-q','origin','HEAD:'+branch],cwd=d,capture_output=True,text=True)
            if r.returncode==0: return True
            if not re.search('fetch first|non-fast-forward|cannot lock ref|stale info',r.stderr): sys.exit('PUSH REFUSED: '+r.stderr)
        finally: shutil.rmtree(d,ignore_errors=True)
    sys.exit('Could not push after 4 tries')
def ff(*a): run('ffmpeg','-loglevel','error','-y',*map(str,a))
def dims(f): return tuple(map(int,run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',f).strip().strip(',').split(',')))
def check(s):
    assert re.fullmatch(r'[a-z0-9-]+',s['id']) and re.fullmatch(r'\d{4}-\d\d-\d\d',s['date']) and s['venue'] and s['items']
    for i in s['items']:
        assert i['type'] in ARR,i['type']; assert re.fullmatch(r'[a-z0-9-]+',i['name']),i['name']; assert i['title']
        assert i['type']=='opener' or i.get('brand'),'brand missing: '+i['name']
        assert i.get('format' if i['type']=='flyer' else 'sub'),'text missing: '+i['name']
def encode(i,out):
    n,f=i['name'],i['file']; w,h=dims(f); v=h>w
    if i['type'] in('opener','screen'): assert w>h,f'{n} must be landscape'
    if i['type']=='vertical': assert v,f'{n} must be vertical'
    b,t=f'{out}/site/bts',f'{out}/site/thumbs'
    for p in(b+'/sm',t+'/md',t+'/sm'): os.makedirs(p,exist_ok=True)
    if i['type']=='flyer':
        for p,sz,q in((t,'1080',88),(t+'/md','720',84),(t+'/sm','480',82)): run('convert',f,'-auto-orient','-resize',sz+'x','-strip','-quality',str(q),f'{p}/{n}.jpg')
        return
    S='1080:1920' if v else '1920:1080'; L='720:1280' if v else '1280:720'; X=['-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-an','-movflags','+faststart']
    ff('-i',f,'-vf','scale='+S,*X,'-crf',24,'-maxrate','4M','-bufsize','8M',f'{b}/{n}.mp4')
    ff('-ss',i.get('loop',0),'-t',15,'-i',f,'-vf','scale='+L,*X,'-crf',23,'-maxrate','3M','-bufsize','6M',f'{b}/{n}-loop.mp4')
    ff('-ss',i.get('poster',3),'-i',f,'-frames:v',1,'-vf','scale='+S,'-q:v',3,f'{b}/{n}.jpg')
    run('convert',f'{b}/{n}.jpg','-resize','400x711' if v else '560x315','-strip','-quality','84',f'{b}/sm/{n}.jpg')
def stage(spec):
    s=json.load(open(spec)); check(s); tmp=tempfile.mkdtemp()
    for i in s['items']: encode(i,tmp); i.pop('file')
    json.dump(s,open(tmp+'/spec.json','w'),ensure_ascii=False,indent=1)
    def ch(d): shutil.rmtree(f"{d}/waiting/{s['id']}",ignore_errors=True); shutil.copytree(tmp,f"{d}/waiting/{s['id']}")
    push('ready',ch,'Ready: '+s['id']); shutil.rmtree(tmp); print('READY (not live):',s['id'])
def apply(site,src):
    s=json.load(open(src+'/spec.json')); check(s); p=site+'/site/index.html'; h=open(p).read(); vj=json.load(open(site+'/videos.json'))
    shutil.copytree(src+'/site',site+'/site',dirs_exist_ok=True); q=lambda x:json.dumps(x,ensure_ascii=False)
    for i in s['items']:
        n,ty=i['name'],i['type']; a='const %s = [\n'%ARR[ty]; assert h.count(a)==1,'site layout changed: '+a
        if ty=='flyer':
            line=f'  {{date:{q(s["date"])}, rail:true, title:{q(i["title"])}, client:{q(s["venue"])}, brand:{q(i["brand"])}, format:{q(i["format"])}, img:{q(n)}}},'; key=f'img:{q(n)}'
            if f'"{n}"' not in re.search(r'const SMALL_THUMBS = \[.*?\]',h,re.S)[0]: h=h.replace('const SMALL_THUMBS = [',f'const SMALL_THUMBS = ["{n}", ',1)
        else:
            br=f'brand:{q(i["brand"])}, ' if ty!='opener' else ''
            line=f'  {{date:{q(s["date"])}, title:{q(i["title"])}, {br}sub:{q(i["sub"])}, vid:{q(n)}}},'; key=f'vid:{q(n)}'
            m=re.search(r'const VID = \{.*?\};',h,re.S)
            for k in(n,n+'-loop'):
                if f'"{k}":' not in m[0]: e=re.search(r'const VID = \{.*?\};',h,re.S).end()-2; h=h[:e]+f',"{k}":"{k}"'+h[e:]
            vj['videos'][n]=dict(project=s['venue'] if ty=='opener' else i['title'],title=i['title'],detail=i['sub'],sections=[SEC[ty]],onSite=True,file=n+'.mp4',poster=f'bts/{n}.jpg',preview=f'bts/{n}-loop.mp4',local=True,streamId='')
        h='\n'.join(l for l in h.split('\n') if not(l.lstrip().startswith('{') and key in l and 'date:' in l))   # replace, never duplicate
        h=h.replace(a,a+line+'\n',1)
    open(p,'w').write(h); open(site+'/videos.json','w').write(json.dumps(vj,indent=1,ensure_ascii=True)+'\n')
def waiting(d): w=d+'/waiting'; return sorted(x for x in os.listdir(w) if os.path.isfile(f'{w}/{x}/spec.json')) if os.path.isdir(w) else []
def publish(ids):
    r=clone('ready'); w=waiting(r); ids=w if ids==['all'] else ids; miss=[i for i in ids if i not in w]
    if miss: sys.exit('NOT ON THE SHELF: '+', '.join(miss)+' | waiting: '+(', '.join(w) or 'nothing'))
    if not ids: return print('Nothing waiting')
    def ch(d):
        for i in ids: apply(d,f'{r}/waiting/{i}')
        run('node','scripts/build-config.mjs',cwd=d)
    done=push('main',ch,'Publish screens: '+', '.join(ids))
    def rm(d):
        for i in ids: shutil.rmtree(f'{d}/waiting/{i}',ignore_errors=True)
        open(d+'/published.txt','a').writelines(i+'\n' for i in ids)
    push('ready',rm,'Live: '+', '.join(ids)); print('PUSHED LIVE:' if done else 'ALREADY LIVE:',', '.join(ids))
def show():
    d=clone('ready')
    for i in waiting(d): s=json.load(open(f'{d}/waiting/{i}/spec.json')); print('WAITING',i,'|',s['venue'],'|',', '.join(x['type']+' '+x['title'] for x in s['items']))
    print('LIVE:',' '.join(open(d+'/published.txt').read().split()[-12:]) if os.path.exists(d+'/published.txt') else 'none yet')
if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]==['stage'] and len(a)==2: stage(a[1])
    elif a==['list']: show()
    elif a[:1]==['publish'] and len(a)>1: publish(a[1:])
    else: sys.exit(__doc__)
