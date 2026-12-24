"""What the split kept against the truth. usage: compare.py TRUTH DIR TIMECOL IDCOL[,IDCOL2] [cat]"""
import csv,gzip,sys,collections,datetime as D
truth,d,tc,ids=sys.argv[1:5]; C=collections.Counter
T=list(csv.DictReader(open(truth,newline=''))); ms=lambda s:int(D.datetime.fromisoformat(s).timestamp()*1000)
by=collections.defaultdict(list)
for i,r in enumerate(T):
    k=next((r[c] for c in ids.split(',') if r[c]),''); r['id']=k; by[ms(r[tc]),k].append(i)
rows=[(r['user_id'],r['parent_asin'],int(r['timestamp'])) for p in ('train','valid','test') for r in csv.DictReader(gzip.open(f'{d}/Shop.{p}.csv.gz','rt',newline=''))]
st=C(); got=set(); person=collections.defaultdict(set); ident=collections.defaultdict(set); un=[]
for u,i,t in rows:
    l=by.get((t,i))
    if not l: st['no such line']+=1; un.append(i); continue
    r=T[l[0]]; st[r['line_state']+(' (order)' if r['line_state']=='refunded' and r['state']=='refunded' else ' (one line)' if r['line_state']=='refunded' else '')]+=1
    got.update(l); ident[u].add(r['person']); person[r['person']].add(u)
good=[i for i,r in enumerate(T) if r['line_state']=='purchase']; miss=[T[i] for i in good if i not in got]
print(f'{d}: kept {len(rows)}; true purchases {len(good)}, of them in {len(good)-len(miss)}, missing {len(miss)}'); print('  kept rows are:',dict(st)); 
print('  missing: till without e-mail',sum(r["till"]=="1" for r in miss),', no id',sum(not r["id"] for r in miss))
print('  IDs that hold several people:',sum(len(p)>1 for p in ident.values()),'largest',max(map(len,ident.values())),'| people under several IDs:',sum(len(p)>1 for p in person.values()),'of',len(person))
pi=collections.defaultdict(set); vi=collections.defaultdict(set)
for i in got: pi[T[i]['product']].add(T[i]['id']); vi[T[i]['sku']].add(T[i]['id'])
print('  products split in several items:',sum(len(x)>1 for x in pi.values()),'of',len(pi),'| one variant under several IDs:',sum(len(x)>1 for x in vi.values()),'of',len(vi),'| no such line e.g.',[x[:50] for x,_ in C(un).most_common(2)])
