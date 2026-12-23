export const PALETTE = ['#5b8def', '#2fbf9f', '#a78bfa', '#f2a93b', '#ec6f93', '#38bdf8', '#94a3b8'];
export const CLOUDS = { AWS: '#f59e0b', GCP: '#34d399', Azure: '#38a3f8' };
export const CLOUD_NAMES = { AWS: 'AWS', GCP: 'Google Cloud', Azure: 'Azure' };

export function formatters(currency) {
  const full = new Intl.NumberFormat('en-US', { style: 'currency', currency, minimumFractionDigits: 2 });
  const short = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 });
  return {
    money: v => (v == null ? '—' : full.format(v)),
    compact: v => (v == null ? '—' : short.format(v)),
  };
}

export const signed = (v, money) => (v == null ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + money(Math.abs(v)));
