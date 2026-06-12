import { FormEvent, useEffect, useState } from "react";
import { BANK } from "../config";
import { api } from "../services/api";
import { Account, Customer } from "../types";

const statusColor: Record<Account["status"], string> = {
  active: "text-green-600",
  frozen: "text-blue-600",
  closed: "text-slate-400",
};

export default function Accounts() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [form, setForm] = useState({ customer_id: "", account_type: "current", initial_deposit: "0" });
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);

  function load() {
    api.get<Account[]>("/accounts").then((r) => setAccounts(r.data));
  }
  useEffect(() => {
    load();
    api.get<Customer[]>("/customers", { params: { limit: 200 } }).then((r) => setCustomers(r.data));
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/accounts", {
        customer_id: Number(form.customer_id),
        account_type: form.account_type,
        initial_deposit: Number(form.initial_deposit),
      });
      setShowForm(false);
      setForm({ customer_id: "", account_type: "current", initial_deposit: "0" });
      load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create account");
    }
  }

  async function changeStatus(id: number, status: string) {
    await api.patch(`/accounts/${id}/status`, { status });
    load();
  }

  const customerName = (id: number) => customers.find((c) => c.id === id)?.full_name ?? `#${id}`;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Accounts</h1>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded-lg text-sm font-medium"
        >
          {showForm ? "Close" : "+ Open account"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={submit} className="bg-white rounded-xl shadow-sm p-5 grid grid-cols-3 gap-4">
          {error && <div className="col-span-3 text-sm text-red-600 bg-red-50 rounded-lg p-3">{error}</div>}
          <div>
            <label className="block text-sm font-medium mb-1">Customer</label>
            <select
              required
              value={form.customer_id}
              onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            >
              <option value="">Select…</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Type</label>
            <select
              value={form.account_type}
              onChange={(e) => setForm({ ...form, account_type: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            >
              <option value="current">Current</option>
              <option value="savings">Savings</option>
              <option value="business">Business</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Initial deposit</label>
            <input
              type="number"
              min="0"
              value={form.initial_deposit}
              onChange={(e) => setForm({ ...form, initial_deposit: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>
          <div className="col-span-3">
            <button className="bg-brand-600 hover:bg-brand-700 text-white px-5 py-2 rounded-lg font-medium">
              Open account
            </button>
          </div>
        </form>
      )}

      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-4 py-3">Account #</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Balance</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((a) => (
              <tr key={a.id} className="border-t hover:bg-slate-50">
                <td className="px-4 py-3 font-mono text-xs">{a.account_number}</td>
                <td className="px-4 py-3">{customerName(a.customer_id)}</td>
                <td className="px-4 py-3 capitalize">{a.account_type}</td>
                <td className="px-4 py-3">
                  {BANK.currency} {Number(a.balance).toLocaleString()}
                </td>
                <td className={`px-4 py-3 font-medium capitalize ${statusColor[a.status]}`}>{a.status}</td>
                <td className="px-4 py-3 space-x-2">
                  {a.status !== "frozen" && a.status !== "closed" && (
                    <button onClick={() => changeStatus(a.id, "frozen")} className="text-blue-600 text-xs hover:underline">
                      Freeze
                    </button>
                  )}
                  {a.status === "frozen" && (
                    <button onClick={() => changeStatus(a.id, "active")} className="text-green-600 text-xs hover:underline">
                      Activate
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
