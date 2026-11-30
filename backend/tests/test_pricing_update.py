import uuid
import pytest
from app import conversation as C, finance as F, inventory as INV
from app.parser import Parsed, parse
from app.db import Product
from sqlalchemy import select


def turn(db, sid, p): return C.handle(db, sid, '', p)
def sid(db, biz=1): return C.new_session(db, biz, 'en').id
def create(client, name, unit, qty, price):
    r=client.post('/api/v1/products',json=dict(name=name,unit=unit,opening_quantity=qty,selling_price=price)); assert r.status_code==201,r.text; return r.json()

def test_prices_and_fixed_item_validation(client):
    p=create(client,'Rice','kg',5,10)
    assert p['sellingPrice']==10 and p['purchasePrice'] is None
    assert client.patch(f"/api/v1/products/{p['id']}",json={'selling_price':12.5}).json()['sellingPrice']==12.5
    assert client.patch(f"/api/v1/products/{p['id']}",json={'selling_price':-1}).status_code==400
    assert client.post('/api/v1/products',json={'name':'Paste','unit':'piece','opening_quantity':1.5}).status_code==400

def test_price_query_uses_real_catalogue_and_does_not_write(client, db):
    create(client,'Rice','kg',5,10); s=sid(db)
    for text,amount in [('how much is 1 kg of rice cost?',10),('how much is 3 kg of rice cost?',30)]:
        p=parse(text); assert p.intent=='GET_PRICE',p
        r=turn(db,s,p); assert f'costs {amount} rupees' in r['assistant_text']; assert not r['requires_confirmation']
    assert client.get('/api/v1/dashboard').json()['todaySales']==0

def test_cash_default_partial_and_stock_block(client,db):
    create(client,'Rice','kg',5,10); s=sid(db)
    r=C.handle(db,s,'Customer bought 2kg rice for 20rs'); assert r['requires_confirmation'],r
    assert r['transaction_preview']['received']==2000
    assert turn(db,s,Parsed('CONFIRM'))['state']=='COMPLETED'
    r=C.handle(db,s,'Ramesh bought 2kg rice, total is 200, paid 20'); assert r['requires_confirmation'],r
    assert r['transaction_preview']['total']==20000 and r['transaction_preview']['received']==2000
    r=turn(db,s,Parsed('CONFIRM')); assert '180 rupees remaining' in r['assistant_text']
    r=C.handle(db,s,'Customer bought 2kg rice for 20rs'); assert not r['requires_confirmation'] and 'only have' in r['assistant_text']
    assert client.get('/api/v1/products').json()[0]['level']==1
    d=client.get('/api/v1/dashboard').json(); assert d['todaySales']==220 and d['todayMoneyReceived']==40 and d['outstandingCredit']==180

def test_batch_stock_purchase_and_replay(client,db):
    s=sid(db); p=parse('I bought to fill stock with 1kg tomato-20rs/kg, 3kg rice - 9rs/kg')
    assert p.intent=='STOCK_BATCH',p
    r=turn(db,s,p); assert r['transaction_preview']['cost']==4700,r
    saved=turn(db,s,Parsed('CONFIRM')); assert saved['state']=='COMPLETED'
    turn(db,s,Parsed('CONFIRM'))
    rows={x['name']:x for x in client.get('/api/v1/products').json()}; assert rows['rice']['level']==3 and rows['tomato']['purchasePrice']==20 and rows['rice']['sellingPrice'] is None
    assert client.get('/api/v1/dashboard').json()['todayExpenses']==47

def test_batch_atomic_rollback(db):
    INV.create_product(db,1,'Rice','kg')
    with pytest.raises(F.StockError): INV.purchase_batch(db,1,'batch',[dict(name='Tomato',qty_milli=1000,unit='kg',line_paise=2000),dict(name='Rice',qty_milli=1000,unit='l',line_paise=2000)])
    assert INV.find_product(db,1,'Tomato') is None
    assert F.summary(db,1,*F.period('day'))['expenses_paise']==0

def test_itemized_bill_catalogue_and_historical_price(client, db):
    rice=create(client,'Rice','kg',10,20); create(client,'Toothpaste','piece',5,30); s=sid(db)
    items=[dict(name='rice',qty_milli=2000,unit='kg'),dict(name='toothpaste',qty_milli=1000,unit='piece')]
    r=turn(db,s,Parsed('GET_PRICE',items=items)); assert '70 rupees' in r['assistant_text'] and not r['requires_confirmation']
    r=turn(db,s,Parsed('RECORD_SALE',items=items)); assert r['transaction_preview']['total']==7000 and r['transaction_preview']['received']==7000
    assert turn(db,s,Parsed('CONFIRM'))['state']=='COMPLETED'
    client.patch(f"/api/v1/products/{rice['id']}",json={'selling_price':99})
    sale=next(t for t in client.get('/api/v1/transactions').json() if t['type']=='sale'); assert sale['amount']==70 and sorted(i['lineTotal'] for i in sale['items'])==[30,40]

def test_groq_batch_and_null_array_support(mock_providers,client,db):
    import asyncio
    from app.services.intent_engine import understand
    mock_providers['groq']={'intent':'RECORD_EXPENSE','amount':500,'items':None,'missing_fields':None,'ambiguities':None,'credit':None}
    r=asyncio.run(understand('I spent 500 rupees','en',None)); assert r.source=='groq'
    mock_providers['groq']={'intent':'RECORD_STOCK_PURCHASE','items':[{'name':'tomato','quantity':1,'unit':'kg','unit_price':20},{'name':'rice','quantity':3,'unit':'kg','unit_price':9}]}
    r=asyncio.run(understand('I bought 1kg tomato 20 per kg and 3kg rice 9 per kg','en',None)); assert r.source=='groq' and r.parsed.intent=='STOCK_BATCH'

def test_query_tenant_isolation(client, client_b, db):
    create(client,'Rice','kg',5,10); F.record_sale(db,1,'s1',10000,0,'Ramesh')
    from app.db import User
    biz=db.scalar(select(User.business_id).where(User.phone=='9123456780'))
    r=turn(db,sid(db,biz),Parsed('BUSINESS_QUERY',query_kind='outstanding')); assert 'Ramesh' not in r['assistant_text'] and '0 rupees' in r['assistant_text']

def test_keyless_full_http_bill(client):
    create(client,'Rice','kg',5,10); create(client,'Toothpaste','piece',3,30)
    assert client.get('/api/v1/ready').json()['llm']['status']=='not_configured'
    s=client.post('/api/v1/voice/sessions').json()['session_id']; url=f'/api/v1/voice/sessions/{s}/turn'
    r=client.post(url,data={'request_id':'quote','text_hint':'Bill: 2 kg rice, 1 piece toothpaste'}).json()
    assert '50 rupees' in r['assistant_text'] and not r['requires_confirmation']
    r=client.post(url,data={'request_id':'sale','text_hint':'Sell: 2 kg rice, 1 piece toothpaste'}).json()
    assert r['transaction_preview']['amount']==50 and r['transaction_preview']['amountReceived']==50
    r=client.post(url,data={'request_id':'confirm','control':'confirm'}).json(); assert r['state']=='success'
    again=client.post(url,data={'request_id':'confirm','control':'confirm'}).json(); assert again['committed_transaction_id']==r['committed_transaction_id']
    assert client.get('/api/v1/dashboard').json()['todaySales']==50
