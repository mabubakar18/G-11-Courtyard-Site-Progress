import json,sys
c=json.load(open('consts.json'))
prev=json.load(open(sys.argv[1]))
live_rec=c['PROGRESS_DAYS']['2026-12-01']
ok=True
def chk(name,a,b,tol=1e-9):
    global ok
    bad=[]
    if isinstance(a,dict):
        for k in a:
            if k not in b: bad.append(('missing',k)); continue
            x,y=a[k],b[k]
            if isinstance(x,list) and isinstance(y,list) and len(x)==len(y):
                for i,(p,q) in enumerate(zip(x,y)):
                    if (p is None)!=(q is None) or (p is not None and isinstance(p,(int,float)) and abs(p-q)>tol): bad.append((k,i,p,q))
            elif x!=y: bad.append((k,x,y))
    print(('OK  ' if not bad else 'FAIL'),name, bad[:4], len(bad))
    if bad: ok=False
# 1 room trades -> DATA.rooms heads 6..9
rooms={r['room']:r['vals'] for r in c['DATA']['rooms']}
d={}
for k,v in prev['mep_rooms'].items():
    if k in rooms:
        d[k]=[rooms[k][6],rooms[k][7],rooms[k][8],rooms[k][9]]
    else: print('room not in live',k)
cmp_live={k:[rooms[k][6],rooms[k][7],rooms[k][8],rooms[k][9]] for k in d}
mine={k:v['trades'][:4] for k,v in prev['mep_rooms'].items()}
chk('room trade heads 6-9', mine, cmp_live)
# 2 MEP_ROOM items and rooms
live_items=c['MEP_ROOM']['items']
print('MEP_ROOM items equal:', live_items==[i['label'] for i in prev['mep_items']])
live_mr=c['MEP_ROOM']['rooms']
chk('MEP_ROOM.rooms', {k:[None if x is None else x for x in v['items']] for k,v in prev['mep_rooms'].items()}, live_mr)
# 3 elev plaster
live_pl={x['label']:x['vals'] for x in c['ELEV']['plaster']}
mine_pl={x['label']:x['vals'] for x in prev['plaster']}
chk('ELEV.plaster', mine_pl, live_pl)
live_pc={x['label']:x['vals'] for x in c['ELEV']['plaster_court']}
mine_pc={x['label']:x['vals'] for x in prev['plaster_court']}
chk('ELEV.plaster_court', mine_pc, live_pc)
# 4 gm
gl={x['label']:x for x in c['GM']['levels']}
ml={x['label']:x for x in prev['gm']['levels']}
for lab in ml:
    for f in ('gutka','marble','avg'):
        a=ml[lab][f]; b=gl[lab][f]
        if (a if f=='avg' else None) is not None and f=='avg':
            if abs(a-b)>1e-9: print('GM avg diff',lab,a,b); ok=False
        elif f!='avg':
            if any(abs(x-y)>1e-9 for x,y in zip(a,b)): print('GM',f,'diff',lab,a,b); ok=False
print('GM levels checked', len(ml))
print('GM overall mine', prev['gm']['overall'], 'live', c['GM']['overall'])
print('GM courtyard mine', [ (x['label'],x['vals'],x['avg']) for x in prev['gm']['courtyard']][:3], 'live', c['GM']['courtyard'][:3])
print('GM court overall mine', prev['gm']['courtyard_overall'], 'live', c['GM']['courtyard_overall'])
# 5 corridors vs 1 Dec record
lc=live_rec['corr']
mc=prev['corr']
print('corr keys', sorted(mc)==sorted(lc))
badc=0
for f in lc:
    for a,b in zip(mc.get(f,[]),lc[f]):
        for kk in ('side','compass','label','conduit','paneling','screed'):
            x,y=a[kk],b[kk]
            if isinstance(x,float) and isinstance(y,(int,float)):
                if abs(x-y)>1e-9: badc+=1; print('corr diff',f,kk,x,y)
            elif x!=y: badc+=1; print('corr diff',f,kk,x,y)
print('corr mismatches', badc)
# 6 summary floors vs MEP floor trade rows
summ={x['label']:x['vals'] for x in c['DATA']['summary']}
pf=[f for f in prev['mep_floors']][:7]
print('floor labels', [f['label'] for f in pf])
print('done; all ok =', ok)
