import { useEffect, useState } from "react";
import { RiskBadge } from "../components/ui";
import { api } from "../services/api";
import { Alert } from "../types";

export default function Alerts() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Alert[]>("/alerts", { params: { limit: 100 } })
      .then((r) => setAlerts(r.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-slate-500">Loading alerts…</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Fraud Alerts</h1>
      {alerts.length === 0 && <p className="text-slate-500">No alerts raised yet.</p>}
      <div className="grid gap-3">
        {alerts.map((a) => (
          <div
            key={a.id}
            className="bg-white rounded-xl shadow-sm p-4 flex items-start justify-between"
          >
            <div>
              <div className="flex items-center gap-2">
                <RiskBadge level={a.level} />
                <h3 className="font-semibold">{a.title}</h3>
              </div>
              <p className="text-sm text-slate-500 mt-1">{a.description}</p>
              <p className="text-xs text-slate-400 mt-2">
                Transaction #{a.transaction_id} · {new Date(a.created_at).toLocaleString()}
              </p>
            </div>
            <span className="text-xs px-2 py-1 rounded-full bg-slate-100 text-slate-600">
              {a.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
