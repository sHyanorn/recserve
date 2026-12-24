"""The same for a converter that gives one item per product (item = products-export handle). usage: compare_products.py TRUTH FORSALE.csv SPLITDIR"""
import csv,gzip,sys,collections,datetime as D
truth,fs,d=sys.argv[1:]
rows=[(r['user_id'],r['parent_asin'],int(r['timestamp'])) for p in ('train','valid','test') for r in csv.DictReader(gzip.open(f'{d}/Shop.{p}.csv.gz','rt',newline=''))]
T=list(csv.DictReader(open(truth,newline=''))); ms=lambda s:int(D.datetime.fromisoformat(s).timestamp()*1000)
at=collections.defaultdict(list)
for r in T: at[ms(r['utc_shopify']),r['email']].append(r)
c=collections.Counter()
for u,i,t in rows:
    L=at.get((t,u),[]); m=[r for r in L if r['product']==i]
    c[m[0]['line_state'] if m else 'wrong product' if L else 'nobody']+=1
good={(ms(r['utc_shopify']),r['email'],r['product']) for r in T if r['line_state']=='purchase' and r['till']=='0'}; have={(t,u,i) for u,i,t in rows}
forsale={r['item_id'] for r in csv.DictReader(open(fs))}
print(len(rows),dict(c),'true (customer,order,product)',len(good),'have',len(good&have),'missing though for sale',sum(g not in have and g[2] in forsale for g in good))
