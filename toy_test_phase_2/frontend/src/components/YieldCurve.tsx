import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { YieldPoint } from "../api";

export function YieldCurve({ data }: { data: YieldPoint[] }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 16, right: 24, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#1e293b" />
        <XAxis dataKey="tenor" stroke="#94a3b8" />
        <YAxis stroke="#94a3b8" domain={["auto", "auto"]} unit="%" />
        <Tooltip
          contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
          labelStyle={{ color: "#e2e8f0" }}
        />
        <Line type="monotone" dataKey="yield" stroke="#38bdf8" strokeWidth={2} dot />
      </LineChart>
    </ResponsiveContainer>
  );
}
