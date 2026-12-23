import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '../utils/cn';

export function Panel({ title, children, className }: { title?: string; children: ReactNode; className?: string }) {
  return (
    <section className={cn('min-w-0 rounded-xl border border-slate-800 bg-slate-900 p-4', className)}>
      {title && <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</h2>}
      {children}
    </section>
  );
}

export function Button({
  active,
  primary,
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { active?: boolean; primary?: boolean }) {
  return (
    <button
      type="button"
      aria-pressed={active}
      className={cn(
        'rounded-lg border px-3 py-1.5 text-sm font-medium transition disabled:cursor-wait disabled:opacity-50',
        active
          ? 'border-emerald-400 bg-emerald-400/15 text-emerald-200'
          : 'border-slate-700 bg-slate-800 text-slate-200 hover:border-slate-500',
        primary && 'border-emerald-500 bg-emerald-500 font-semibold text-slate-950 hover:border-emerald-300 hover:bg-emerald-400',
        className,
      )}
      {...props}
    />
  );
}

export type Notify = (message: string) => void;
