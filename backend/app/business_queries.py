"""Read-only, tenant-scoped answers. The LLM chooses an allowed query; Python supplies all figures."""
from sqlalchemy import select, func
from . import finance as F, inventory as INV
from .db import Customer, Expense, Sale, Product, StockMovement, Payment
from .services.localization import money, msg, PERIOD
from .units import fmt


def answer(db, biz, p, lang):
    start, end = F.period(p.period)
    kind = p.query_kind or 'summary'
    m = lambda x: money(x, lang)
    sales = select(Sale).where(Sale.business_id == biz, Sale.voided_at.is_(None), Sale.transaction_date.between(start, end))
    expenses = select(Expense).where(Expense.business_id == biz, Expense.voided_at.is_(None), Expense.transaction_date.between(start, end))
    title = PERIOD[p.period][lang]
    if kind == 'customer_history':
        if not p.customer: return msg('didnt_catch_name', lang)
        cs = F.find_customers(db, biz, p.customer)
        if not cs: return msg('customer_unknown', lang)
        c = cs[0]; rows = list(db.scalars(sales.where(Sale.customer_id == c.id).order_by(Sale.transaction_date.desc(), Sale.id.desc())))
        return f'{c.name}, {title}: {len(rows)} sales; {m(sum(x.total_amount_paise for x in rows))}. ' + msg('balance', lang, who=c.name, owed=m(F.outstanding(db,c.id))) + ('\n' + '; '.join(f'{x.transaction_date}: {x.description or "sale"} {m(x.total_amount_paise)}' for x in rows[:8]) if rows else '')
    if kind == 'outstanding':
        rows = [(c.name,F.outstanding(db,c.id)) for c in db.scalars(select(Customer).where(Customer.business_id==biz))]
        rows = sorted([(n,v) for n,v in rows if v>0],key=lambda x:-x[1]); return f'Outstanding: {m(sum(v for _,v in rows))}. ' + '; '.join(f'{n}: {m(v)}' for n,v in rows[:10])
    if kind == 'top_customers':
        q = select(Customer.name,func.sum(Sale.total_amount_paise)).join(Sale,Sale.customer_id==Customer.id).where(Customer.business_id==biz,Sale.business_id==biz,Sale.voided_at.is_(None),Sale.transaction_date.between(start,end)).group_by(Customer.id,Customer.name).order_by(func.sum(Sale.total_amount_paise).desc()).limit(10)
        return f'Top customers by sales, {title}: ' + ('; '.join(f'{n}: {m(v)}' for n,v in db.execute(q)) or msg('no_records_query',lang))
    if kind == 'top_products':
        q = select(Product.name,Product.unit,func.sum(-StockMovement.quantity_milli)).join(StockMovement,StockMovement.product_id==Product.id).join(Sale,Sale.id==StockMovement.sale_id).where(Product.business_id==biz,StockMovement.business_id==biz,Sale.business_id==biz,StockMovement.voided_at.is_(None),Sale.voided_at.is_(None),Sale.transaction_date.between(start,end)).group_by(Product.id,Product.name,Product.unit)
        rows=list(db.execute(q)); return f'Quantities sold, {title} (different units are not comparable): ' + ('; '.join(f'{n}: {fmt(v,u)}' for n,u,v in sorted(rows,key=lambda r:(r[1],-r[2]))[:15]) or msg('no_records_query',lang))
    if kind == 'expenses':
        rows = list(db.scalars(expenses)); groups={}
        for x in rows:
            label=x.category or x.description or 'Other'; groups[label]=groups.get(label,0)+x.amount_paise
        return f'Expenses, {title}: {m(sum(groups.values()))}. ' + '; '.join(f'{n}: {m(v)}' for n,v in sorted(groups.items(),key=lambda r:-r[1])[:10])
    if kind == 'stock_value':
        known=0; missing=0
        for r in INV.products_with_levels(db,biz):
            if not r['level_milli']: continue
            if not r['selling_price_paise']: missing+=1; continue
            known+=INV.price_total(r['level_milli'],r['selling_price_paise'])
        return f'Estimated retail value of priced stock: {m(known)}. Products without prices: {missing}. Not profit or purchase cost.'
    if kind == 'transactions':
        rows=[(x.transaction_date, 'Sale', x.description or '',x.total_amount_paise) for x in db.scalars(sales)] + [(x.transaction_date,'Expense',x.description or '',x.amount_paise) for x in db.scalars(expenses)] + [(x.payment_date,'Payment','',x.amount_paise) for x in db.scalars(select(Payment).where(Payment.business_id==biz,Payment.voided_at.is_(None),Payment.payment_date.between(start,end))) if not x.idempotency_key.endswith(':p')]
        return f'{len(rows)} transactions, {title}: ' + ('; '.join(f'{d} {k} {n}: {m(v)}' for d,k,n,v in sorted(rows,reverse=True)[:10]) or msg('no_records_query',lang))
    d=F.summary(db,biz,start,end)
    return msg('summary',lang,period=title,sales=m(d['sales_paise']),recv=m(d['received_paise']),spent=m(d['expenses_paise']),surplus=m(d['recorded_cash_surplus_paise']))
