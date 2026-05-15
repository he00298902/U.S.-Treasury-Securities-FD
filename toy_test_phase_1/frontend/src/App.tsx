import { useCallback, useEffect, useState, type ReactNode } from "react";
import { api, type Health, type InflationPoint, type YieldPoint } from "./api";
import { YieldCurve } from "./components/YieldCurve";
import { InflationChart } from "./components/InflationChart";

type State<T> = { loading: boolean; data: T | null; error: string | null };

const initial = <T,>(): State<T> => ({ loading: true, data: null, error: null });

export default function App() {
  const [health, setHealth] = useState<State<Health>>(initial());
  const [curve, setCurve] = useState<State<YieldPoint[]>>(initial());
  const [infl, setInfl] = useState<State<InflationPoint[]>>(initial());

  const load = useCallback(async () => {
    setHealth(initial());
    setCurve(initial());
    setInfl(initial());

    api
      .health()
      .then((d) => setHealth({ loading: false, data: d, error: null }))
      .catch((e) => setHealth({ loading: false, data: null, error: String(e) }));
    api
      .yieldCurve()
      .then((d) => setCurve({ loading: false, data: d, error: null }))
      .catch((e) => setCurve({ loading: false, data: null, error: String(e) }));
    api
      .inflation(5)
      .then((d) => setInfl({ loading: false, data: d, error: null }))
      .catch((e) => setInfl({ loading: false, data: null, error: String(e) }));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const anyError = health.error || curve.error || infl.error;

  return (
    <div style={{ maxWidth: 1080, margin: "0 auto", padding: 24 }}>
      <header
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 16,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <h1 style={{ margin: 0, fontSize: 22 }}>FDASH — Phase 1 toy test</h1>
          <HealthBadge state={health} />
        </div>
        <button
          onClick={load}
          style={{
            background: "#1e293b",
            color: "#e2e8f0",
            border: "1px solid #334155",
            padding: "8px 16px",
            borderRadius: 6,
            cursor: "pointer",
          }}
        >
          Refresh
        </button>
      </header>

      {anyError && (
        <div
          role="alert"
          style={{
            background: "#450a0a",
            border: "1px solid #ef4444",
            color: "#fecaca",
            padding: "10px 14px",
            borderRadius: 6,
            marginBottom: 16,
          }}
        >
          Backend unreachable: {anyError}
        </div>
      )}

      <Section title="Yield curve (latest)">
        <Chart state={curve}>{(d) => <YieldCurve data={d} />}</Chart>
      </Section>

      <Section title="CPI vs Core CPI (YoY %, 5y)">
        <Chart state={infl}>{(d) => <InflationChart data={d} />}</Chart>
      </Section>
    </div>
  );
}

function HealthBadge({ state }: { state: State<Health> }) {
  if (state.loading) return <Dot color="#64748b" label="checking…" />;
  if (state.error || !state.data) return <Dot color="#ef4444" label="down" />;
  return <Dot color="#22c55e" label={`ok · ${state.data.mode}`} />;
}

function Dot({ color, label }: { color: string; label: string }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}>
      <span
        style={{
          width: 10,
          height: 10,
          borderRadius: "50%",
          background: color,
          display: "inline-block",
        }}
      />
      {label}
    </span>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section
      style={{
        background: "#0b1220",
        border: "1px solid #1e293b",
        borderRadius: 8,
        padding: 16,
        marginBottom: 16,
      }}
    >
      <h2 style={{ margin: "0 0 12px", fontSize: 15, color: "#cbd5e1" }}>{title}</h2>
      {children}
    </section>
  );
}

function Chart<T>({
  state,
  children,
}: {
  state: State<T>;
  children: (data: T) => ReactNode;
}) {
  if (state.loading) return <Placeholder text="Loading…" />;
  if (state.error || !state.data) return <Placeholder text="No data" />;
  return <>{children(state.data)}</>;
}

function Placeholder({ text }: { text: string }) {
  return (
    <div
      style={{
        height: 280,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "#64748b",
      }}
    >
      {text}
    </div>
  );
}
