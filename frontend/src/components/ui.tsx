import { RiskLevel } from "../types";

const riskStyles: Record<RiskLevel, string> = {
  low: "bg-green-100 text-green-700",
  medium: "bg-yellow-100 text-yellow-700",
  high: "bg-orange-100 text-orange-700",
  critical: "bg-red-100 text-red-700",
};

export function RiskBadge({ level }: { level: RiskLevel }) {
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${riskStyles[level]}`}>
      {level.toUpperCase()}
    </span>
  );
}

export function StatCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string | number;
  accent?: string;
}) {
  return (
    <div className="bg-white rounded-xl shadow-sm p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${accent ?? "text-slate-800"}`}>{value}</p>
    </div>
  );
}
