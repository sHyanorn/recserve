"""Three shop exports of the same real purchases, with the truth beside them. usage: make.py PARQUET OUT
Real: who bought which product on which day, how many, the product's title as it stood at the order.
Made: time of day, order numbers, e-mails and names, SKUs' gaps, refunds, cancellations, tests, guests, tills, shared addresses. Dates +1484 days."""
import csv,datetime as D,random,re,sys,uuid,os,collections
from zoneinfo import ZoneInfo
import duckdb
src,out=sys.argv[1:]; os.makedirs(out,exist_ok=True)
R=random.Random(20261224); q=duckdb.sql
CATS="('PET_FOOD','PET_SUPPLIES','PET_TOY','ANIMAL_LITTER','ANIMAL_NUTRITIONAL_SUPPLEMENT','PET_PEST_CONTROL','PET_FEEDER','ANIMAL_COLLAR','PET_ACTIVITY_STRUCTURE','PET_BED_MAT','ANIMAL_HARNESS','PET_APPAREL','ANIMAL_WATER_DISPENSER','ANIMAL_FUR_CLEANER_CONDITIONER','ANIMAL_CARRIER','PET_HEALTH_CARE','ANIMAL_VITAMIN')"
q(f"create view p as select * from '{src}' where category in {CATS} and order_date between '2019-12-01' and '2022-11-30' and title is not null and asin is not null and quantity>0")
rows=q("""select survey_id u,order_date d,asin a,any_value(title) t,cast(sum(quantity) as int) n,max(price) p from p
 where asin in (select asin from p group by 1 having count(distinct survey_id)>=3) group by all order by d,u,a""").fetchall()
NY=ZoneInfo('America/New_York'); BE=ZoneInfo('Europe/Berlin'); UTC=D.UTC; SHIFT=D.timedelta(days=1484)
users={u:i for i,u in enumerate(sorted({r[0] for r in rows}))}
titles=collections.defaultdict(collections.Counter)
for r in rows: titles[r[2]][r[3]]+=1
last={}                                             # the title and price of today, for the product list
for r in rows: last[r[2]]=(r[3],r[5])
words=lambda t:re.findall(r"[a-z0-9']+",t.lower())
group={a:'-'.join(words(last[a][0])[:5]) for a in last}   # variants of one product: the same first five words (a rule of mine)
size=collections.Counter(group.values())
def split_title(a,t):                               # Shopify: "Product title - Variant"
    if size[group[a]]<2: return t
    parts=t.split(); return ' '.join(parts[:5]).rstrip(',-')+' - '+' '.join(parts[5:]).lstrip('-, ') if len(parts)>5 else t+' - Default'
orders=collections.OrderedDict()
for u,d,a,t,n,p in rows: orders.setdefault((u,d),[]).append((a,t,n,p))
cust=sorted(users); share={}
pick=R.sample(cust,int(len(cust)*.02))              # 1% of the addresses are used by two people
for x,y in zip(pick[::2],pick[1::2]): share[x]=y
mail=lambda u:f"customer{users[share.get(u,u)]:04d}@example.com"
hours=[1,1,0,0,0,0,1,2,4,6,7,7,7,6,6,6,6,6,7,9,10,9,6,3]
nosku=set(R.sample(sorted(last),int(len(last)*.08))); deleted=set(R.sample(sorted(last),int(len(last)*.03)))
O=[]
for (u,d),lines in orders.items():
    local=D.datetime.combine(d+SHIFT,D.time(R.choices(range(24),hours)[0],R.randrange(60),R.randrange(60)))
    x=R.random(); state='ok'
    for s,share_ in (('refunded',.04),('partial',.03),('cancelled',.02),('pending',.01)):
        if x<share_: state=s; break
        x-=share_
    if state=='partial' and len(lines)<2: state='refunded' if R.random()<.3 else 'ok'
    O.append(dict(u=u,local=local,lines=lines,state=state,back=R.randrange(len(lines)),till=R.random()<.05,guest=R.random()<.30,caps=R.random()<.02,route=R.random()<.08))
O.sort(key=lambda o:o['local'])
for t in range(12):                                 # the owner's tests of the checkout
    base=O[(t+1)*len(O)//13]; O.append(dict(base,u='test',local=base['local']+D.timedelta(seconds=7),lines=[O[t]['lines'][0]],state='test',back=0,till=False,guest=False,caps=False,route=False))
O.sort(key=lambda o:o['local'])
for i,o in enumerate(O): o['no']=1001+i
CUT=D.datetime(2026,12,16)
week2=[a for a,n in collections.Counter(l[0] for o in O if o['local']>=CUT and o['state']=='ok' and not o['till'] for l in o['lines']).items() if n>1]
NEWSKU,_=collections.Counter(l[0] for o in O if o['local']>D.datetime(2026,6,1) for l in o['lines'] if l[0] in week2 and l[0] not in nosku|deleted).most_common(1)[0]
late=[o for o in O if D.datetime(2026,12,1)<o['local']<CUT and o['state']=='ok' and not o['till'] and len(o['lines'])>1][:3]
print('new SKU:',NEWSKU,'| refunded in week 2: orders',[o['no'] for o in late])
hexid=lambda s:uuid.uuid5(uuid.NAMESPACE_OID,s).hex
def esc(o): return o['u']!='test'
FULL="Name,Email,Financial Status,Paid at,Fulfillment Status,Fulfilled at,Accepts Marketing,Currency,Subtotal,Shipping,Taxes,Total,Discount Code,Discount Amount,Shipping Method,Created at,Lineitem quantity,Lineitem name,Lineitem price,Lineitem compare at price,Lineitem sku,Lineitem requires shipping,Lineitem taxable,Lineitem fulfillment status,Billing Name,Billing Street,Billing Address1,Billing Address2,Billing Company,Billing City,Billing Zip,Billing Province,Billing Country,Billing Phone,Shipping Name,Shipping Street,Shipping Address1,Shipping Address2,Shipping Company,Shipping City,Shipping Zip,Shipping Province,Shipping Country,Shipping Phone,Notes,Note Attributes,Cancelled at,Payment Method,Payment Reference,Refunded Amount,Vendor,Outstanding Balance,Employee,Location,Device ID,Id,Tags,Risk Level,Source,Lineitem discount,Tax 1 Name,Tax 1 Value,Tax 2 Name,Tax 2 Value,Tax 3 Name,Tax 3 Value,Tax 4 Name,Tax 4 Value,Tax 5 Name,Tax 5 Value,Phone,Receipt Number,Duties,Billing Province Name,Shipping Province Name,Payment ID,Payment Terms Name,Next Payment Due At,Payment References".split(',')
WOO="Order Number,Order Status,Order Date,Customer Note,First Name (Billing),Last Name (Billing),Company (Billing),Address 1&2 (Billing),City (Billing),State Code (Billing),Postcode (Billing),Country Code (Billing),Email (Billing),Phone (Billing),First Name (Shipping),Last Name (Shipping),Address 1&2 (Shipping),City (Shipping),State Code (Shipping),Postcode (Shipping),Country Code (Shipping),Payment Method Title,Cart Discount Amount,Order Subtotal Amount,Shipping Method Title,Order Shipping Amount,Order Refund Amount,Order Total Amount,Order Total Tax Amount,SKU,Item #,Item Name,Quantity (- Refund),Item Cost,Coupon Code,Discount Amount,Discount Amount Tax".split(',')
WOOX=WOO+['Customer User ID','Product Id','Variation Id','Quantity']
num={a:20000+i for i,a in enumerate(sorted(last))}; gnum={g:10000+i for i,g in enumerate(sorted(size))}
def emit(week):
    end=CUT if week==1 else D.datetime(2027,1,1)
    now=[dict(o,state='refunded') if week==2 and o in late else o for o in O if o['local']<end]
    with open(f'{out}/truth{week}.csv','w',newline='') as f:
        w=csv.writer(f); w.writerow('order,line,person,email,guest,till,state,line_state,product,sku,name,qty,utc_shopify,utc_woo,utc_shopware,id_name,id_sku,id_pid,id_hex,id_woosku'.split(','))
        for o in now:
            for i,(a,t,n,p) in enumerate(o['lines']):
                ls={'ok':'purchase','pending':'purchase','partial':'refunded' if i==o['back'] else 'purchase'}.get(o['state'],o['state'])
                ts=lambda z:o['local'].replace(tzinfo=z).astimezone(UTC)
                w.writerow([o['no'],i,o['u'],mail(o['u']) if esc(o) else 'owner@example.com',int(o['guest']),int(o['till']),o['state'],ls,group[a],a,t,n,ts(NY).isoformat(),ts(BE).replace(second=0).isoformat(),ts(BE).isoformat(),split_title(a,t),'' if a in nosku else a+'-N' if a==NEWSKU and o['local']>=CUT else a,gnum[group[a]],hexid(a),'' if a in nosku or a in deleted else a])
    f=open(f'{out}/shopify_orders_export_{week}.csv','w',newline='',encoding='utf-8'); w=csv.DictWriter(f,FULL,restval=''); w.writeheader()
    for o in reversed(now):                         # newest first, as Shopify writes them
        at=o['local'].replace(tzinfo=NY).strftime('%Y-%m-%d %H:%M:%S %z'); em='owner@example.com' if not esc(o) else '' if o['till'] else mail(o['u'])
        L=[(t,a,n,p) for a,t,n,p in o['lines']]; sub=sum((p or 0)*n for *_,n,p in L); s=o['state']
        who=f"Customer {users.get(o['u'],0):04d}"
        head={'Name':f"#{o['no']}",'Email':em,'Financial Status':{'ok':'paid','test':'paid','partial':'partially_refunded','cancelled':'voided' if o['no']%2 else 'refunded'}.get(s,s),'Paid at':'' if s=='pending' else at,'Fulfillment Status':'unfulfilled' if s in('cancelled','pending','test') else 'fulfilled','Fulfilled at':'' if s in('cancelled','pending','test') else at,'Accepts Marketing':'no','Currency':'USD','Subtotal':f'{sub:.2f}','Shipping':'5.95','Taxes':'0.00','Total':f'{sub+5.95:.2f}','Discount Amount':'0.00','Shipping Method':'Standard','Billing Name':who,'Billing Country':'US','Shipping Name':who,'Shipping Country':'US','Cancelled at':at if s=='cancelled' else '','Payment Method':'bogus' if s=='test' else 'Shopify Payments','Refunded Amount':f'{sub:.2f}' if s in('refunded','cancelled') else f"{(L[o['back']][3] or 0):.2f}" if s=='partial' else '0.00','Outstanding Balance':'0.00','Location':'Shop' if o['till'] else '','Id':5500000000000+o['no'],'Risk Level':'Low','Source':'pos' if o['till'] else 'web'}
        items=[(split_title(a,t),'' if a in nosku else a+'-N' if a==NEWSKU and o['local']>=CUT else a,n,p) for t,a,n,p in L]
        if o['route']: items.append(('Shipping Protection by Route - $1.15','ROUTEINS10',1,1.15))
        for i,(t,a,n,p) in enumerate(items):
            w.writerow({**(head if i==0 else {'Name':head['Name'],'Email':em}),'Created at':at,'Lineitem quantity':n,'Lineitem name':t,'Lineitem price':f'{p or 0:.2f}','Lineitem sku':a,'Lineitem requires shipping':'true','Lineitem taxable':'true','Lineitem fulfillment status':'pending' if s in('cancelled','pending','test') else 'fulfilled','Vendor':t.split()[0],'Lineitem discount':'0.00'})
    f.close()
    for name,cols,allst in (('woo_default',WOO,0),('woo_allstatus',WOOX,1),('woo_onecell',WOOX,0)):
        f=open(f'{out}/{name}_{week}.csv','w',newline='',encoding='utf-8'); w=csv.DictWriter(f,cols,restval='',extrasaction='ignore',lineterminator='\r\n'); w.writeheader()
        for o in reversed(now):
            s=o['state']; st={'refunded':'Refunded','cancelled':'Cancelled','pending':'Pending payment','partial':'Completed','test':'Completed'}.get(s,'Completed')
            if not allst and st in('Refunded','Cancelled'): continue
            em=mail(o['u']) if esc(o) else 'owner@example.com'; em=em.capitalize() if o['caps'] else em
            sub=sum((p or 0)*n for *_,n,p in o['lines']); back=(o['lines'][o['back']][3] or 0) if s=='partial' else sub if s in('refunded',) else 0
            head={'Order Number':o['no'],'Order Status':st,'Order Date':o['local'].strftime('%Y-%m-%d %H:%M'),'First Name (Billing)':'Customer','Last Name (Billing)':f"{users.get(o['u'],0):04d}",'Country Code (Billing)':'DE','Email (Billing)':em,'Payment Method Title':'Cash on delivery' if s=='test' else 'PayPal','Order Subtotal Amount':f'{sub:.2f}','Order Refund Amount':f'{back:.2f}','Order Total Amount':f'{sub:.2f}','Customer User ID':0 if o['guest'] else (users[o['u']]+2 if esc(o) else 1)}
            L=[]
            for i,(a,t,n,p) in enumerate(o['lines']):
                sku='' if a in nosku or a in deleted else a+'-N' if a==NEWSKU and week==2 else a
                zero=s=='partial' and i==o['back'] or s=='refunded' and o['no']%4!=0       # every fourth refund is given as an amount only
                L.append({'SKU':sku,'Item #':i+1,'Item Name':split_title(a,t) ,'Quantity (- Refund)':0 if zero else n,'Quantity':n,'Item Cost':f'{p or 0:.2f}','Product Id':gnum[group[a]],'Variation Id':num[a] if size[group[a]]>1 else 0})
            if name=='woo_onecell': w.writerow({**head,**{k:'\n'.join(str(x[k]) for x in L) for k in L[0]}})
            else:
                for x in L: w.writerow({**head,**x})
        f.close()
    f=open(f'{out}/shopware_{week}.csv','w',newline='',encoding='utf-8'); w=csv.writer(f,delimiter=';'); w.writerow('id;salesChannelId;stateId;orderNumber;orderDateTime;customerNumber;email;guest;state;amountTotal;lineItems'.split(';'))
    for o in now:
        s=o['state']; em=mail(o['u']) if esc(o) else 'owner@example.com'; st='cancelled' if s=='cancelled' else 'open' if s in('pending','test') else 'completed'
        w.writerow([hexid(f"o{o['no']}"),hexid('sales'),hexid(st),o['no'],o['local'].replace(tzinfo=BE).astimezone(UTC).isoformat(timespec='milliseconds'),20000+(o['no']+50000 if o['guest'] else users.get(o['u'],0)),em,int(o['guest']),st,f"{sum((p or 0)*n for *_,n,p in o['lines']):.2f}",'|'.join(f'{n}x {hexid(a)}' for a,t,n,p in o['lines'])])
    f.close()
    H=['Title','URL handle','Description','Vendor','Product category','Type','Tags','Published on online store','Status','SKU','Barcode','Option1 name','Option1 value','Price','Inventory quantity']
    f=open(f'{out}/shopify_products_export_{week}.csv','w',newline='',encoding='utf-8'); w=csv.DictWriter(f,H,restval=''); w.writeheader(); done=set()
    fresh={l[0] for o in now for l in o['lines']}
    for a in sorted(last,key=lambda a:group[a]):
        if a in deleted or a not in fresh: continue
        t=split_title(a,last[a][0]); g=group[a]; title,_,var=t.partition(' - ') if size[g]>1 else (t,'','')
        w.writerow({'Title':'' if g in done else title,'URL handle':g,'Status':'' if g in done else 'Active','SKU':'' if a in nosku else a+'-N' if a==NEWSKU and week==2 else a,'Option1 name':'' if g in done else 'Variant' if size[g]>1 else 'Title','Option1 value':var or 'Default Title','Price':f'{last[a][1] or 0:.2f}','Inventory quantity':20}); done.add(g)
    w.writerow({'Title':'Shipping Protection by Route','URL handle':'routeins','Status':'Active','SKU':'ROUTEINS10','Option1 name':'Price','Option1 value':'$1.15'}); f.close()
    print(week,len(now),'orders',sum(len(o['lines']) for o in now),'lines',len({o['u'] for o in now}),'people',collections.Counter(o['state'] for o in now),'till',sum(o['till'] for o in now),'guest',sum(o['guest'] for o in now))
emit(1); emit(2)
print('variants',len(last),'products',len(size),'without SKU',len(nosku),'deleted',len(deleted),'renamed SKUs',sum(len(c)>1 for c in titles.values()))
