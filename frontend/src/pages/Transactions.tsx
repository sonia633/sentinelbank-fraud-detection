import { FormEvent, useEffect, useState } from "react";
import { RiskBadge } from "../components/ui";
import { BANK } from "../config";
import { api } from "../services/api";
import { Account, Transaction } from "../types";

const emptyTx = {
  account_id: "",
  amount: "",
  transaction_type: "card_payment",
  merchant: "",
  country: "US",
  device_info: "",
};

export default function Transactions() {
  const [txns, setTxns] = useState<Transaction[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(emptyTx);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");
  const [lastResult, setLastResult] = useState<Transaction | null>(null);

  function load() {
    api
      .get<Transaction[]>("/transactions", { params: { limit: 100 } })
      .then((r) => setTxns(r.data))
      .finally(() => setLoading(false));
  }
  useEffect(() => {
    load();
    api.get<Account[]>("/accounts").then((r) => setAccounts(r.data));
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post<Transaction>("/transactions", {
        account_id: Number(form.account_id),
        amount: Number(form.amount),
        transaction_type: form.transaction_type,
        merchant: form.merchant || null,
        country: form.country || null,
        device_info: form.device_info || null,
      });
      setLastResult(data);
      setForm(emptyTx);
      load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create transaction");
    }
  }

  if (loading) return <p className="text-slate-500">Loading transactions…</p>;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Transactions</h1>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded-lg text-sm font-medium"
        >
          {showForm ? "Close" : "+ New transaction"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={submit} className="bg-white rounded-xl shadow-sm p-5 grid grid-cols-3 gap-4">
          {error && <div className="col-span-3 text-sm text-red-600 bg-red-50 rounded-lg p-3">{error}</div>}
          <div>
            <label className="block text-sm font-medium mb-1">Account</label>
            <select
              required
              value={form.account_id}
              onChange={(e) => setForm({ ...form, account_id: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            >
              <option value="">Select…</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.account_number} ({BANK.currency} {Number(a.balance).toLocaleString()})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Amount</label>
            <input
              type="number"
              min="0.01"
              step="0.01"
              required
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Type</label>
            <select
              value={form.transaction_type}
              onChange={(e) => setForm({ ...form, transaction_type: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            >
              <option value="card_payment">Card payment</option>
              <option value="deposit">Deposit</option>
              <option value="withdrawal">Withdrawal</option>
              <option value="transfer">Transfer</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Merchant</label>
            <input
              value={form.merchant}
              onChange={(e) => setForm({ ...form, merchant: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Country (2-letter)</label>
            <input
              maxLength={2}
              value={form.country}
              onChange={(e) => setForm({ ...form, country: e.target.value.toUpperCase() })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Device info</label>
            <input
              value={form.device_info}
              onChange={(e) => setForm({ ...form, device_info: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>
          <div className="col-span-3">
            <button className="bg-brand-600 hover:bg-brand-700 text-white px-5 py-2 rounded-lg font-medium">
              Submit & score
            </button>
          </div>
        </form>
      )}

      {lastResult?.prediction && (
        <div className="bg-white rounded-xl shadow-sm p-5 border-l-4 border-brand-600">
          <div className="flex items-center gap-3 mb-2">
            <span className="font-semibold">AI scoring result</span>
            <RiskBadge level={lastResult.prediction.risk_level} />
            <span className="text-sm text-slate-500">
              probability {(lastResult.prediction.fraud_probability * 100).toFixed(1)}% · model{" "}
              {lastResult.prediction.model_name} v{lastResult.prediction.model_version}
            </span>
          </div>
          <p className="text-sm text-slate-600">{lastResult.prediction.explanation}</p>
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-4 py-3">Reference</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Amount</th>
              <th className="px-4 py-3">Country</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Risk</th>
              <th className="px-4 py-3">Probability</th>
            </tr>
          </thead>
          <tbody>
            {txns.map((t) => (
              <tr key={t.id} className="border-t hover:bg-slate-50">
                <td className="px-4 py-3 font-mono text-xs">{t.reference.slice(0, 8)}</td>
                <td className="px-4 py-3">{t.transaction_type}</td>
                <td className="px-4 py-3">
                  {t.currency} {Number(t.amount).toLocaleString()}
                </td>
                <td className="px-4 py-3">{t.country ?? "—"}</td>
                <td className="px-4 py-3">{t.status}</td>
                <td className="px-4 py-3">
                  {t.prediction ? <RiskBadge level={t.prediction.risk_level} /> : "—"}
                </td>
                <td className="px-4 py-3">
                  {t.prediction ? `${(t.prediction.fraud_probability * 100).toFixed(1)}%` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
