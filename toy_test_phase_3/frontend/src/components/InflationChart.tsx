import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { InflationPoint } from "../api";

export function InflationChart({ data }: { data: InflationPoint[] }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 16, right: 24, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#1e293b" />
        <XAxis dataKey="date" stroke="#94a3b8" minTickGap={32} />
        <YAxis stroke="#94a3b8" unit="%" />
        <Tooltip
          contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
          labelStyle={{ color: "#e2e8f0" }}
        />
        <Legend />
        <Line type="monotone" dataKey="cpi" stroke="#f97316" strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="core_cpi" stroke="#a78bfa" strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
