import { useState } from 'react';
import { AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useApiData } from '@/hooks/useApiData';
import { useDataVersion } from '@/components/layout/Layout';
import { formatMoney } from '@/utils/format';
import type { Product, ProductUnit } from '@/types';

const UNITS: ProductUnit[] = ['kg', 'l', 'piece', 'packet'];
const uid = () => (typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : String(Date.now()));
const num = (s: string) => (s.trim() === '' ? undefined : Number(s));

export default function Inventory() {
  const { api } = useApi(); const { t } = useI18n(); const { version, bump } = useDataVersion();
  const { data, error, refresh } = useApiData(() => api.getProducts(), [api, version]);
  const [open, setOpen] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [f, setF] = useState({ name: '', unit: 'kg' as ProductUnit, opening: '', low: '', price: '' });
  const addProduct = async () => {
    const r = await api.createProduct({ name: f.name, unit: f.unit, openingQuantity: num(f.opening), lowStockThreshold: num(f.low), sellingPrice: num(f.price), requestId: uid() });
    if (!r.ok) { setMsg(r.error); return; }
    setMsg(null); setAdding(false); setF({ name: '', unit: 'kg', opening: '', low: '', price: '' }); bump(); void refresh();
  };

  if (error) return <p role="alert" className="text-red-700">{t('backendUnavailable')}</p>;
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between"><h1 className="text-2xl font-bold">{t('inventory')}</h1>
        <Button className="h-12" onClick={() => setAdding((a) => !a)}>{t('addProduct')}</Button></div>
      {msg && <p role="alert" className="text-red-700">{msg}</p>}
      {adding && (
        <div className="space-y-2 rounded-xl border bg-card p-3">
          <label className="block text-sm">{t('productName')}<Input className="mt-1 h-12" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></label>
          <label className="block text-sm">{t('unit')}
            <select className="mt-1 h-12 w-full rounded-md border bg-background px-2" value={f.unit} onChange={(e) => setF({ ...f, unit: e.target.value as ProductUnit })}>{UNITS.map((u) => <option key={u}>{u}</option>)}</select></label>
          <label className="block text-sm">{t('openingStock')}<Input className="mt-1 h-12" inputMode="decimal" value={f.opening} onChange={(e) => setF({ ...f, opening: e.target.value })} /></label>
          <label className="block text-sm">{t('lowStockLevel')}<Input className="mt-1 h-12" inputMode="decimal" value={f.low} onChange={(e) => setF({ ...f, low: e.target.value })} /></label>
          <label className="block text-sm">Selling price (₹ / {f.unit})<Input className="mt-1 h-12" type="number" min="0.01" step="0.01" value={f.price} onChange={(e) => setF({ ...f, price: e.target.value })} /></label>
          <Button className="h-12 w-full" disabled={!f.name.trim()} onClick={addProduct}>{t('save')}</Button>
        </div>)}
      {data?.length === 0 && !adding && <p className="py-8 text-center text-muted-foreground">{t('noProducts')}</p>}
      {[{ title: "Weight / volume", units: ["kg", "l"] }, { title: "Fixed-price items", units: ["piece", "packet"] }].map((group) => { const rows = data?.filter(p => group.units.includes(p.unit)) ?? []; return rows.length > 0 && <section key={group.title}><h2 className="mb-2 text-sm font-semibold">{group.title}</h2><ul className="space-y-2">{rows.map((p) => (
        <li key={p.id} className="rounded-xl border bg-card">
          <button className="flex min-h-[56px] w-full items-center justify-between p-3" aria-expanded={open === p.id} onClick={() => setOpen(open === p.id ? null : p.id)}>
            <span className="text-left"><span className="block font-semibold">{p.name}</span><span className="text-xs text-muted-foreground">{p.sellingPrice == null ? "Price not set" : `${formatMoney(p.sellingPrice)} / ${p.unit}`}</span></span>
            <span className="flex items-center gap-2">
              {p.isLow && <span className="flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-xs text-amber-900"><AlertTriangle className="h-4 w-4" aria-hidden />{t('lowStock')}</span>}
              <b>{p.level} {p.unit}</b>{open === p.id ? <ChevronUp aria-hidden /> : <ChevronDown aria-hidden />}
            </span>
          </button>
          {open === p.id && <ProductPanel product={p} onDone={() => { bump(); void refresh(); }} />}
        </li>))}</ul></section>; })}
    </div>
  );
}

function ProductPanel({ product, onDone }: { product: Product; onDone: () => void }) {
  const { api } = useApi(); const { t } = useI18n();
  const [price, setPrice] = useState(product.sellingPrice?.toString() ?? '');
  const [buy, setBuy] = useState({ qty: '', cost: '' }); const [adj, setAdj] = useState({ qty: '', note: '' }); const [err, setErr] = useState<string | null>(null);
  const history = useApiData(() => api.getStockMovements(product.id), [api, product.id, product.level]);
  const send = async (p: Parameters<typeof api.addStockMovement>[0]) => { const r = await api.addStockMovement(p); if (!r.ok) setErr(r.error); else { setErr(null); onDone(); } };
  return (
    <div className="space-y-3 border-t p-3">
      <div className="grid grid-cols-2 gap-2 items-end"><label className="text-sm">Selling price (₹ / {product.unit})<Input type="number" step="0.01" min="0.01" value={price} onChange={e => setPrice(e.target.value)} /></label><Button variant="outline" onClick={async () => { const r = await api.updateProductPrice(product.id, price.trim() ? Number(price) : null); if (!r.ok) setErr(r.error); else { setErr(null); onDone(); } }}>Save price</Button></div>
      <p className="text-xs text-muted-foreground">Latest purchase cost: {product.purchasePrice == null ? "Not recorded" : `${formatMoney(product.purchasePrice)} / ${product.unit}`}</p>
      <div className="grid grid-cols-2 gap-2">
        <label className="text-sm">{t('quantity')} ({product.unit})<Input className="mt-1 h-11" inputMode="decimal" value={buy.qty} onChange={(e) => setBuy({ ...buy, qty: e.target.value })} /></label>
        <label className="text-sm">{t('cost')} (₹)<Input className="mt-1 h-11" inputMode="decimal" value={buy.cost} onChange={(e) => setBuy({ ...buy, cost: e.target.value })} /></label>
      </div>
      <Button className="h-11 w-full" disabled={!(Number(buy.qty) > 0 && Number(buy.cost) > 0)} onClick={() => send({ productId: product.id, kind: 'purchase', quantity: Number(buy.qty), cost: Number(buy.cost), requestId: uid() })}>{t('boughtStock')}</Button>
      <div className="grid grid-cols-2 gap-2">
        <label className="text-sm">± {t('quantity')}<Input className="mt-1 h-11" inputMode="decimal" value={adj.qty} onChange={(e) => setAdj({ ...adj, qty: e.target.value })} /></label>
        <label className="text-sm">{t('reason')}<Input className="mt-1 h-11" value={adj.note} onChange={(e) => setAdj({ ...adj, note: e.target.value })} /></label>
      </div>
      <Button variant="outline" className="h-11 w-full" disabled={!Number(adj.qty)} onClick={() => send({ productId: product.id, kind: 'adjustment', quantity: Number(adj.qty), note: adj.note || undefined, requestId: uid() })}>{t('adjustStock')}</Button>
      {err && <p role="alert" className="text-sm text-red-700">{err}</p>}
      <h3 className="text-sm font-semibold">{t('history')}</h3>
      <ul className="space-y-1 text-sm">{history.data?.map((m) => (
        <li key={m.id} className={`flex justify-between ${m.voided ? 'text-muted-foreground line-through' : ''}`}>
          <span>{m.kind}{m.note ? ` · ${m.note}` : ''} · {new Date(m.created_at).toLocaleDateString()}</span>
          <span>{m.quantity > 0 ? '+' : ''}{m.quantity} {product.unit}{m.totalCost ? ` · ${formatMoney(m.totalCost)}` : ''}</span></li>))}</ul>
    </div>
  );
}
