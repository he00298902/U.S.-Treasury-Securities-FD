import { useCallback, useEffect, useState, type ReactNode } from "react";
import {
  api,
  type EtlStatus as EtlStatusT,
  type FOMCLatest,
  type Health,
  type InflationPoint,
  type NewsItem,
  type PMIPoint,
  type YieldPoint,
} from "./api";
import { YieldCurve } from "./components/YieldCurve";
import { InflationChart } from "./components/InflationChart";
import { EtlStatus } from "./components/EtlStatus";
import { PMIChart } from "./components/PMIChart";
import { FOMCPanel } from "./components/FOMCPanel";
import { NewsPanel } from "./components/NewsPanel";

type State<T> = { loading: boolean; data: T | null; error: string | null };

const initial = <T,>(): State<T> => ({ loading: true, data: null, error: null });

export default function App() {
  const [health, setHealth] = useState<State<Health>>(initial());
  const [curve, setCurve] = useState<State<YieldPoint[]>>(initial());
  const [infl, setInfl] = useState<State<InflationPoint[]>>(initial());
  const [pmiState, setPmi] = useState<State<PMIPoint[]>>(initial());
  const [fomcState, setFomc] = useState<State<FOMCLatest>>(initial());
  const [newsState, setNews] = useState<State<NewsItem[]>>(initial());
  const [etl, setEtl] = useState<State<EtlStatusT>>(initial());

  const load = useCallback(async () => {
    setHealth(initial());
    setCurve(initial());
    setInfl(initial());
    setPmi(initial());
    setFomc(initial());
    setNews(initial());
    setEtl(initial());

    api.health()
      .then((d) => setHealth({ loading: false, data: d, error: null }))
      .catch((e) => setHealth({ loading: false, data: null, error: String(e) }));
    api.yieldCurve()
      .then((d) => setCurve({ loading: false, data: d, error: null }))
      .catch((e) => setCurve({ loading: false, data: null, error: String(e) }));
    api.inflation(5)
      .then((d) => setInfl({ loading: false, data: d, error: null }))
      .catch((e) => setInfl({ loading: false, data: null, error: String(e) }));
    api.pmi(36)
      .then((d) => setPmi({ loading: false, data: d, error: null }))
      .catch((e) => setPmi({ loading: false, data: null, error: String(e) }));
    api.fomcLatest()
      .then((d) => setFomc({ loading: false, data: d, error: null }))
      .catch((e) => setFomc({ loading: false, data: null, error: String(e) }));
    api.news(14)
      .then((d) => setNews({ loading: false, data: d, error: null }))
      .catch((e) => setNews({ loading: false, data: null, error: String(e) }));
    api.etlStatus()
      .then((d) => setEtl({ loading: false, data: d, error: null }))
      .catch((e) => setEtl({ loading: false, data: null, error: String(e) }));
  }, []);

  useEffect(() => { load(); }, [load]);

  // 503 = "no parquet yet, materialize the asset" — already shown inline as "No data".
  // Only surface non-503 errors (real backend bugs, fetch failures) in the global banner.
  const isRealError = (e: string | null): e is string => e !== null && !e.includes("503");
  const realErrors = [curve.error, infl.error, pmiState.error, fomcState.error, newsState.error, etl.error]
    .filter(isRealError);
  const anyError = realErrors[0] ?? null;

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
          <h1 style={{ margin: 0, fontSize: 22 }}>FDASH — Phase 3 toy test</h1>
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
          API error: {anyError}
        </div>
      )}

      <Section title="ETL freshness (parquet under data/)">
        <Chart state={etl}>{(d) => <EtlStatus data={d} />}</Chart>
      </Section>

      <Section title="Yield curve (SELECT latest per series from parquet)">
        <Chart state={curve}>{(d) => <YieldCurve data={d} />}</Chart>
      </Section>

      <Section title="CPI vs Core CPI (YoY computed by DuckDB)">
        <Chart state={infl}>{(d) => <InflationChart data={d} />}</Chart>
      </Section>

      <Section title="ISM PMI — Manufacturing / Services (50 = expansion/contraction)">
        <Chart state={pmiState}>{(d) => <PMIChart data={d} />}</Chart>
      </Section>

      <Section title="Latest FOMC statement (vLLM Chinese summary)">
        <Chart state={fomcState}>{(d) => <FOMCPanel data={d} />}</Chart>
      </Section>

      <Section title="Fed press releases — last 14 days">
        <Chart state={newsState}>{(d) => <NewsPanel data={d} />}</Chart>
      </Section>
    </div>
  );
}

function HealthBadge({ state }: { state: State<Health> }) {
  if (state.loading) return <Dot color="#64748b" label="checking…" />;
  if (state.error || !state.data) return <Dot color="#ef4444" label="down" />;
  const d = state.data;
  const label = `ok · ${d.mode}` + (d.data_dir_exists ? "" : " · NO DATA DIR");
  return <Dot color={d.data_dir_exists ? "#22c55e" : "#f59e0b"} label={label} />;
}

function Dot({ color, label }: { color: string; label: string }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}>
      <span style={{ width: 10, height: 10, borderRadius: "50%", background: color, display: "inline-block" }} />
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

function Chart<T>({ state, children }: { state: State<T>; children: (data: T) => ReactNode }) {
  if (state.loading) return <Placeholder text="Loading…" />;
  if (state.error || !state.data) return <Placeholder text="No data" />;
  return <>{children(state.data)}</>;
}

function Placeholder({ text }: { text: string }) {
  return (
    <div
      style={{
        height: 200,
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
