import { AnimatePresence, motion } from 'framer-motion';
import { useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { Entry, Job, Move, SetCard } from '../lib/api';
import { itemIcon, pct, spriteStore, spriteUrls, STAT_LABEL, TYPE_COLORS, typeText, type SpriteKind } from '../lib/poke';

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ');

/* ---------------------------------------------------------------- sprites */
export function Sprite({ sprite, kind = 'home', size = 64, className, title, dim }: {
  sprite: { full: string; base: string }; kind?: SpriteKind; size?: number; className?: string; title?: string; dim?: boolean;
}) {
  const v = useSyncExternalStore(spriteStore.subscribe, spriteStore.get);
  const urls = useMemo(() => spriteUrls(sprite, kind), [sprite.full, sprite.base, kind, v]);
  const [i, setI] = useState(0);
  useEffect(() => setI(0), [urls]);
  if (i >= urls.length) return <div style={{ width: size, height: size }} className={cx('grid place-items-center text-dim text-xs', className)}>?</div>;
  return (
    <img src={urls[i]} alt={title || sprite.full} title={title} width={size} height={size} loading="lazy"
      onError={() => setI(x => x + 1)} draggable={false}
      className={cx('sprite select-none', urls[i].includes('/ani') || urls[i].includes('/gen5') ? 'pixel' : '', dim && 'grayscale opacity-35', className)}
      style={{ width: size, height: size }} />
  );
}

export function ItemIcon({ name }: { name: string }) {
  const [ok, setOk] = useState(true);
  if (!name || !ok) return null;
  return <img src={itemIcon(name)} alt="" width={24} height={24} onError={() => setOk(false)} className="pixel shrink-0" />;
}

export function TypeBadge({ type, small }: { type: string; small?: boolean }) {
  return (
    <span className={cx('inline-block rounded-md font-semibold uppercase tracking-wide', small ? 'text-[10px] px-1.5 py-px' : 'text-[11px] px-2 py-0.5')}
      style={{ background: TYPE_COLORS[type] || '#666', color: typeText(type) }}>{type}</span>
  );
}

/* ---------------------------------------------------------------- basics */
export function Button({ children, onClick, kind = 'ghost', disabled, className, title, type = 'button', size = 'md' }: {
  children: ReactNode; onClick?: () => void; kind?: 'primary' | 'ghost' | 'quiet' | 'danger'; disabled?: boolean; className?: string;
  title?: string; type?: 'button' | 'submit'; size?: 'sm' | 'md' | 'lg';
}) {
  const k = {
    primary: 'bg-accent text-white hover:bg-accent2 shadow-[0_6px_20px_-8px_#ef4136]',
    ghost: 'bg-raise text-ink hover:bg-[#303744] border border-line',
    quiet: 'text-mute hover:text-ink hover:bg-raise',
    danger: 'bg-[#3a1d1d] text-bad hover:bg-[#4a2222] border border-[#5a2a2a]',
  }[kind];
  const s = { sm: 'h-9 px-3 text-sm', md: 'h-11 px-4', lg: 'h-14 px-6 text-lg' }[size];
  return (
    <motion.button type={type} whileTap={disabled ? undefined : { scale: 0.96 }} onClick={onClick} disabled={disabled} title={title}
      className={cx('rounded-xl font-semibold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed', k, s, className)}>
      {children}
    </motion.button>
  );
}

export function Card({ children, className, onClick }: { children: ReactNode; className?: string; onClick?: () => void }) {
  return <div onClick={onClick} className={cx('bg-panel border border-line rounded-2xl', className)}>{children}</div>;
}

export function Kpi({ label, value, tone, hint }: { label: string; value: ReactNode; tone?: string; hint?: string }) {
  return (
    <div className="bg-panel2 rounded-xl px-3 py-2" title={hint}>
      <div className={cx('text-xl font-bold leading-tight', tone)}>{value}</div>
      <div className="text-[12px] text-mute">{label}</div>
    </div>
  );
}

export function Segmented<T extends string>({ value, onChange, options, className }: {
  value: T; onChange: (v: T) => void; options: { value: T; label: ReactNode }[]; className?: string;
}) {
  return (
    <div className={cx('inline-flex bg-panel2 border border-line rounded-xl p-1 gap-1', className)} role="tablist">
      {options.map(o => (
        <button key={o.value} role="tab" aria-selected={o.value === value} onClick={() => onChange(o.value)}
          className={cx('relative h-9 px-3 rounded-lg text-sm font-semibold cursor-pointer transition-colors', o.value === value ? 'text-ink' : 'text-mute hover:text-ink')}>
          {o.value === value && <motion.span layoutId={`seg-${options.map(x => x.value).join()}`} className="absolute inset-0 bg-raise rounded-lg" transition={{ type: 'spring', duration: 0.3 }} />}
          <span className="relative">{o.label}</span>
        </button>
      ))}
    </div>
  );
}

export function Toggle({ checked, onChange, label, id }: { checked: boolean; onChange: (v: boolean) => void; label: ReactNode; id: string }) {
  return (
    <label htmlFor={id} className="inline-flex items-center gap-2.5 cursor-pointer select-none text-sm min-h-11">
      <input id={id} type="checkbox" className="sr-only peer" checked={checked} onChange={e => onChange(e.target.checked)} />
      <span className={cx('w-10 h-6 rounded-full relative transition-colors peer-focus-visible:outline-2 peer-focus-visible:outline-accent2', checked ? 'bg-accent' : 'bg-raise border border-line')}>
        <span className={cx('absolute top-0.5 w-5 h-5 rounded-full bg-white transition-all', checked ? 'left-[18px]' : 'left-0.5')} />
      </span>
      {label}
    </label>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      <span className="text-mute font-medium">{label}</span>
      {children}
      {hint && <span className="text-[12px] text-dim">{hint}</span>}
    </label>
  );
}
export const inputCls = 'h-11 bg-panel2 border border-line rounded-xl px-3 text-[16px] text-ink placeholder:text-dim focus:border-accent2 outline-none';

export function Select<T extends string | number>({ value, onChange, options, id, className }: {
  value: T; onChange: (v: T) => void; options: { value: T; label: string }[]; id: string; className?: string;
}) {
  return (
    <select id={id} value={String(value)} className={cx(inputCls, 'pr-8 cursor-pointer', className)}
      onChange={e => { const o = options.find(x => String(x.value) === e.target.value); if (o) onChange(o.value); }}>
      {options.map(o => <option key={String(o.value)} value={String(o.value)}>{o.label}</option>)}
    </select>
  );
}

export function Tabs({ tabs, value, onChange }: { tabs: { id: string; label: string }[]; value: string; onChange: (id: string) => void }) {
  return (
    <div className="flex gap-1 overflow-x-auto border-b border-line" role="tablist">
      {tabs.map(t => (
        <button key={t.id} role="tab" aria-selected={t.id === value} onClick={() => onChange(t.id)}
          className={cx('relative h-12 px-4 whitespace-nowrap font-semibold cursor-pointer', t.id === value ? 'text-ink' : 'text-mute hover:text-ink')}>
          {t.label}
          {t.id === value && <motion.span layoutId="tab-underline" className="absolute left-2 right-2 -bottom-px h-[3px] rounded bg-accent" />}
        </button>
      ))}
    </div>
  );
}

export function PageHeader({ title, sub, right }: { title: ReactNode; sub?: ReactNode; right?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
      <div>
        <h1 className="text-[34px] sm:text-[40px] font-extrabold leading-[1.05] tracking-tight">{title}</h1>
        {sub && <div className="text-mute mt-2 max-w-3xl">{sub}</div>}
      </div>
      {right}
    </div>
  );
}

export function Thinking({ label = 'thinking' }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-mute text-sm">
      {label}<span className="dot">●</span><span className="dot" style={{ animationDelay: '.2s' }}>●</span><span className="dot" style={{ animationDelay: '.4s' }}>●</span>
    </span>
  );
}

export function Loading({ what = 'loading' }: { what?: string }) {
  return <div className="py-16 grid place-items-center"><Thinking label={what} /></div>;
}

export function ErrorBox({ error }: { error: string | null }) {
  if (!error) return null;
  return <div className="bg-[#2a1517] border border-[#5a2a2a] text-bad rounded-xl px-4 py-3 text-sm">{error}</div>;
}

export function Meter({ value, color = '#ef4136', className }: { value: number; color?: string; className?: string }) {
  return (
    <div className={cx('h-2 bg-raise rounded-full overflow-hidden', className)}>
      <motion.div className="h-full rounded-full" style={{ background: color }} initial={{ width: 0 }} animate={{ width: `${Math.max(0, Math.min(1, value)) * 100}%` }} transition={{ duration: 0.5 }} />
    </div>
  );
}

export function Markdown({ text }: { text: string }) {
  return <div className="md"><ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown></div>;
}

/* ---------------------------------------------------------------- moves and set cards */
export function MoveChip({ m, compact }: { m: Move; compact?: boolean }) {
  const cat = { Physical: 'phys', Special: 'spec', Status: 'status' }[m.category];
  return (
    <div title={`${m.name} · ${m.type} ${m.category}${m.bp ? ` ${m.bp} BP` : ''}${m.accuracy !== true ? ` · ${m.accuracy}% acc` : ''}\n${m.desc}`}
      className={cx('rounded-lg px-2 flex items-center gap-1 font-medium', compact ? 'text-[12px] py-0.5' : 'text-[13px] py-1')}
      style={{ background: TYPE_COLORS[m.type] || '#555', color: typeText(m.type) }}>
      <span className="truncate flex-1">{m.name}</span>
      <span className="opacity-70 text-[10.5px] shrink-0" aria-label={cat}>{m.bp ? m.bp : cat === 'status' ? '–' : ''}</span>
    </div>
  );
}

export function SetCardView({ s, highlight, badge }: { s: SetCard; highlight?: boolean; badge?: ReactNode }) {
  const evs = Object.entries(s.evs).map(([k, v]) => `${v} ${STAT_LABEL[k] || k}`).join(' / ');
  return (
    <div className={cx('bg-panel border rounded-2xl p-3 flex flex-col gap-2', s.mega ? 'border-[#8b6cf0] shadow-[0_0_0_1px_#8b6cf055]' : 'border-line', highlight && 'ring-2 ring-accent/60')}>
      <div className="flex items-center gap-3">
        <Sprite sprite={s.sprite} size={72} />
        <div className="min-w-0">
          <div className="font-bold text-[16px] leading-tight truncate">{s.name} {badge}</div>
          <div className="text-[12px] text-mute">{s.points} pts · {s.speed} Spe · BST {s.bst}</div>
          <div className="flex gap-1 mt-1 flex-wrap">{s.types.map(t => <TypeBadge key={t} type={t} small />)}</div>
        </div>
      </div>
      <div className="flex items-center gap-1.5 text-[13px]" title={s.itemDesc}><ItemIcon name={s.item} /><b className="truncate">{s.item || 'no item'}</b></div>
      <div className="text-[13px]" title={s.abilityDesc}><span className="text-mute">Ability </span><b>{s.ability}</b></div>
      <div className="grid grid-cols-2 gap-1">{s.moves.map(m => <MoveChip key={m.id} m={m} />)}</div>
      <div className="text-[11.5px] text-dim">{s.nature} · {evs}</div>
    </div>
  );
}

export function MonRow({ entries, size = 44, core }: { entries: Entry[]; size?: number; core?: string[] }) {
  return (
    <div className="flex flex-wrap items-end">
      {entries.map(e => (
        <Sprite key={e.name} sprite={e.sprite} title={e.name} size={core && !core.includes(e.name) ? size * 0.72 : size}
          className={core && !core.includes(e.name) ? 'opacity-55' : ''} />
      ))}
    </div>
  );
}

/* ---------------------------------------------------------------- pokemon picker */
export function PokemonPicker({ pool, value, onChange, max, placeholder = 'Add a Pokémon…', id }: {
  pool: Entry[]; value: string[]; onChange: (v: string[]) => void; max?: number; placeholder?: string; id: string;
}) {
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const [hi, setHi] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const by = useMemo(() => new Map(pool.map(e => [e.name, e])), [pool]);
  const matches = useMemo(() => {
    const s = q.toLowerCase();
    return pool.filter(e => !value.includes(e.name) && (!s || e.name.toLowerCase().includes(s) || e.types.some(t => t.toLowerCase().startsWith(s)))).slice(0, 40);
  }, [q, pool, value]);
  useEffect(() => {
    const f = (ev: MouseEvent) => { if (box.current && !box.current.contains(ev.target as Node)) setOpen(false); };
    document.addEventListener('mousedown', f); return () => document.removeEventListener('mousedown', f);
  }, []);
  const add = (n: string) => { if (!max || value.length < max) onChange([...value, n]); setQ(''); setHi(0); };
  return (
    <div ref={box} className="relative">
      <div className="flex flex-wrap gap-1.5 items-center bg-panel2 border border-line rounded-xl p-1.5 min-h-11">
        {value.map(n => {
          const e = by.get(n);
          return (
            <span key={n} className="inline-flex items-center gap-1 bg-raise rounded-lg pl-1 pr-1.5 h-8 text-sm">
              {e && <Sprite sprite={e.sprite} size={28} />}{n}
              <button aria-label={`remove ${n}`} className="text-mute hover:text-bad ml-0.5 cursor-pointer w-5" onClick={() => onChange(value.filter(x => x !== n))}>×</button>
            </span>
          );
        })}
        {(!max || value.length < max) && (
          <input id={id} value={q} placeholder={value.length ? '' : placeholder} onFocus={() => setOpen(true)}
            onChange={e => { setQ(e.target.value); setOpen(true); setHi(0); }}
            onKeyDown={e => {
              if (e.key === 'ArrowDown') { setHi(h => Math.min(h + 1, matches.length - 1)); e.preventDefault(); }
              if (e.key === 'ArrowUp') { setHi(h => Math.max(h - 1, 0)); e.preventDefault(); }
              if (e.key === 'Enter' && matches[hi]) { add(matches[hi].name); e.preventDefault(); }
              if (e.key === 'Backspace' && !q && value.length) onChange(value.slice(0, -1));
              if (e.key === 'Escape') setOpen(false);
            }}
            className="flex-1 min-w-[140px] bg-transparent outline-none h-8 px-2 text-[16px]" />
        )}
      </div>
      <AnimatePresence>
        {open && matches.length > 0 && (!max || value.length < max) && (
          <motion.ul initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }}
            className="absolute z-30 mt-1 w-full max-h-80 overflow-auto bg-panel2 border border-line rounded-xl shadow-2xl py-1">
            {matches.map((e, i) => (
              <li key={e.name}>
                <button onMouseDown={ev => { ev.preventDefault(); add(e.name); }} onMouseEnter={() => setHi(i)}
                  className={cx('w-full flex items-center gap-2 px-2 py-1 text-left cursor-pointer', i === hi && 'bg-raise')}>
                  <Sprite sprite={e.sprite} size={34} />
                  <span className="flex-1 truncate">{e.name}</span>
                  <span className="flex gap-1">{e.types.map(t => <TypeBadge key={t} type={t} small />)}</span>
                  <span className="text-mute text-sm w-12 text-right">{e.points} pts</span>
                </button>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ---------------------------------------------------------------- job progress */
export function JobPanel({ job, log, error, title }: { job: Job | null; log: string[]; error: string | null; title: string }) {
  if (!job && !error) return null;
  const p = job?.progress;
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between gap-3 mb-2">
        <b>{title}</b>
        {job?.status === 'running' ? <Thinking label={p ? `${p[0]}/${p[1]}` : 'working'} /> : job?.status === 'done' ? <span className="text-good text-sm font-semibold">done in {job.elapsed.toFixed(0)}s</span> : null}
      </div>
      {p && <Meter value={p[0] / Math.max(1, p[1])} />}
      <ErrorBox error={error} />
      {log.length > 0 && <pre className="mt-2 text-[12px] text-mute max-h-40 overflow-auto whitespace-pre-wrap">{log.slice(-12).join('\n')}</pre>}
    </Card>
  );
}

export { pct };
