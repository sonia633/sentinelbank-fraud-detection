import { FormEvent, useEffect, useState } from "react";
import { api } from "../services/api";
import { Customer } from "../types";

const empty = {
  full_name: "",
  date_of_birth: "1990-01-01",
  email: "",
  phone: "",
  address: "",
  national_id: "",
};

export default function Customers() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);

  function load() {
    api.get<Customer[]>("/customers", { params: { limit: 200 } }).then((r) => setCustomers(r.data));
  }
  useEffect(load, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await api.post("/customers", form);
      setForm(empty);
      setShowForm(false);
      load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create customer");
    } finally {
      setSaving(false);
    }
  }

  function field(name: keyof typeof empty, label: string, type = "text") {
    return (
      <div>
        <label className="block text-sm font-medium mb-1">{label}</label>
        <input
          type={type}
          required
          value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })}
          className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-brand-600 outline-none"
        />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Customers</h1>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded-lg text-sm font-medium"
        >
          {showForm ? "Close" : "+ Add customer"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={submit} className="bg-white rounded-xl shadow-sm p-5 grid grid-cols-2 gap-4">
          {error && (
            <div className="col-span-2 text-sm text-red-600 bg-red-50 rounded-lg p-3">{error}</div>
          )}
          {field("full_name", "Full name")}
          {field("email", "Email", "email")}
          {field("date_of_birth", "Date of birth", "date")}
          {field("phone", "Phone")}
          {field("national_id", "National ID")}
          {field("address", "Address")}
          <div className="col-span-2">
            <button
              type="submit"
              disabled={saving}
              className="bg-brand-600 hover:bg-brand-700 text-white px-5 py-2 rounded-lg font-medium disabled:opacity-60"
            >
              {saving ? "Saving…" : "Create customer"}
            </button>
          </div>
        </form>
      )}

      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Phone</th>
              <th className="px-4 py-3">National ID</th>
              <th className="px-4 py-3">KYC</th>
            </tr>
          </thead>
          <tbody>
            {customers.map((c) => (
              <tr key={c.id} className="border-t hover:bg-slate-50">
                <td className="px-4 py-3 font-medium">{c.full_name}</td>
                <td className="px-4 py-3">{c.email}</td>
                <td className="px-4 py-3">{c.phone}</td>
                <td className="px-4 py-3">{c.national_id}</td>
                <td className="px-4 py-3">
                  {c.kyc_verified ? (
                    <span className="text-green-600 text-xs font-semibold">VERIFIED</span>
                  ) : (
                    <span className="text-slate-400 text-xs">pending</span>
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
