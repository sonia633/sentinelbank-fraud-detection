import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from "chart.js";
import { useEffect, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import { StatCard } from "../components/ui";
import { api } from "../services/api";
import { DashboardCharts, DashboardStats } from "../types";

ChartJS.register(
  CategoryScale, LinearScale, BarElement, LineElement, PointElement,
  ArcElement, Title, Tooltip, Legend
);

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [charts, setCharts] = useState<DashboardCharts | null>(null);

  useEffect(() => {
    api.get<DashboardStats>("/dashboard/stats").then((r) => setStats(r.data));
    api.get<DashboardCharts>("/dashboard/charts").then((r) => setCharts(r.data));
  }, []);

  if (!stats || !charts) return <p className="text-slate-500">Loading dashboard…</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Executive Dashboard</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Customers" value={stats.total_customers} />
        <StatCard label="Total Accounts" value={stats.total_accounts} />
        <StatCard label="Total Transactions" value={stats.total_transactions} />
        <StatCard
          label="Fraudulent Transactions"
          value={stats.fraudulent_transactions}
          accent="text-red-600"
        />
        <StatCard label="Fraud Rate" value={`${stats.fraud_rate}%`} accent="text-orange-600" />
        <StatCard
          label="Financial Exposure"
          value={`$${stats.total_financial_exposure.toLocaleString()}`}
          accent="text-red-600"
        />
        <StatCard label="Open Alerts" value={stats.open_alerts} accent="text-orange-600" />
        <StatCard label="Open Investigations" value={stats.open_investigations} />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl shadow-sm p-5">
          <h2 className="font-semibold mb-4">Fraud Trend</h2>
          <Line
            data={{
              labels: charts.fraud_trend.map((p) => p.label),
              datasets: [
                {
                  label: "Fraudulent transactions",
                  data: charts.fraud_trend.map((p) => p.value),
                  borderColor: "#dc2626",
                  backgroundColor: "rgba(220,38,38,0.1)",
                  tension: 0.3,
                  fill: true,
                },
              ],
            }}
          />
        </div>

        <div className="bg-white rounded-xl shadow-sm p-5">
          <h2 className="font-semibold mb-4">Transaction Volume</h2>
          <Bar
            data={{
              labels: charts.transaction_volume.map((p) => p.label),
              datasets: [
                {
                  label: "Transactions",
                  data: charts.transaction_volume.map((p) => p.value),
                  backgroundColor: "#2563eb",
                },
              ],
            }}
          />
        </div>

        <div className="bg-white rounded-xl shadow-sm p-5">
          <h2 className="font-semibold mb-4">Risk Distribution</h2>
          <div className="max-w-xs mx-auto">
            <Doughnut
              data={{
                labels: ["Low", "Medium", "High", "Critical"],
                datasets: [
                  {
                    data: [
                      charts.risk_distribution.low,
                      charts.risk_distribution.medium,
                      charts.risk_distribution.high,
                      charts.risk_distribution.critical,
                    ],
                    backgroundColor: ["#16a34a", "#eab308", "#f97316", "#dc2626"],
                  },
                ],
              }}
            />
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm p-5">
          <h2 className="font-semibold mb-4">Fraud by Region</h2>
          <Bar
            data={{
              labels: charts.fraud_by_region.map((p) => p.label),
              datasets: [
                {
                  label: "Fraud count",
                  data: charts.fraud_by_region.map((p) => p.value),
                  backgroundColor: "#f97316",
                },
              ],
            }}
            options={{ indexAxis: "y" as const }}
          />
        </div>
      </div>
    </div>
  );
}
