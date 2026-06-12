export type RiskLevel = "low" | "medium" | "high" | "critical";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface FraudPrediction {
  fraud_probability: number;
  risk_score: number;
  risk_level: RiskLevel;
  is_fraud_predicted: boolean;
  model_name: string;
  model_version: string;
  explanation: string | null;
}

export interface Transaction {
  id: number;
  reference: string;
  amount: number;
  currency: string;
  transaction_type: string;
  status: string;
  merchant: string | null;
  location: string | null;
  country: string | null;
  account_id: number;
  timestamp: string;
  prediction: FraudPrediction | null;
}

export interface Alert {
  id: number;
  transaction_id: number;
  level: RiskLevel;
  status: string;
  title: string;
  description: string | null;
  assigned_to: number | null;
  created_at: string;
}

export interface DashboardStats {
  total_customers: number;
  total_accounts: number;
  total_transactions: number;
  fraudulent_transactions: number;
  fraud_rate: number;
  total_financial_exposure: number;
  open_alerts: number;
  open_investigations: number;
}

export interface TimeSeriesPoint {
  label: string;
  value: number;
}

export interface DashboardCharts {
  fraud_trend: TimeSeriesPoint[];
  transaction_volume: TimeSeriesPoint[];
  risk_distribution: { low: number; medium: number; high: number; critical: number };
  fraud_by_region: TimeSeriesPoint[];
}

export interface Customer {
  id: number;
  full_name: string;
  date_of_birth: string;
  email: string;
  phone: string;
  address: string;
  national_id: string;
  kyc_verified: boolean;
  created_at: string;
}

export interface Account {
  id: number;
  account_number: string;
  account_type: "savings" | "current" | "business";
  status: "active" | "frozen" | "closed";
  balance: number;
  currency: string;
  customer_id: number;
  created_at: string;
}
