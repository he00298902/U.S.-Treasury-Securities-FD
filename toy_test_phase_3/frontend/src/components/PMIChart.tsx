import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PMIPoint } from "../api";

export function PMIChart({ data }: { data: PMIPoint[] }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 16, right: 24, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#1e293b" />
        <XAxis dataKey="date" stroke="#94a3b8" minTickGap={32} />
        <YAxis stroke="#94a3b8" domain={[40, 65]} />
        <ReferenceLine y={50} stroke="#475569" strokeDasharray="4 4" />
        <Tooltip
          contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
          labelStyle={{ color: "#e2e8f0" }}
        />
        <Legend />
        <Line type="monotone" dataKey="manufacturing" stroke="#38bdf8" strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="services" stroke="#34d399" strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
