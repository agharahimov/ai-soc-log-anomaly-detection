type StatCardProps = {
  label: string;
  value: string | number;
  helper?: string;
};

export function StatCard({ label, value, helper }: StatCardProps) {
  return (
    <section className="card stat-card">
      <p className="eyebrow">{label}</p>
      <h3>{value}</h3>
      {helper ? <p className="muted">{helper}</p> : null}
    </section>
  );
}
