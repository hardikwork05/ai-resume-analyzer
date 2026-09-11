import { Check, X } from 'lucide-react';

export function SkillChip({ name, state }: { name: string; state: 'have' | 'missing' }) {
  const have = state === 'have';
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-[5px] border px-2.5 py-[5px] text-[12.5px]"
      style={{
        color: have ? 'var(--signal)' : 'var(--warn)',
        borderColor: have ? 'rgba(0,194,168,0.32)' : 'rgba(230,184,77,0.3)',
        background: have ? 'rgba(0,194,168,0.08)' : 'rgba(230,184,77,0.07)',
      }}
    >
      {have ? <Check size={12.5} strokeWidth={2.4} /> : <X size={12.5} strokeWidth={2.4} />}
      {name}
    </span>
  );
}
