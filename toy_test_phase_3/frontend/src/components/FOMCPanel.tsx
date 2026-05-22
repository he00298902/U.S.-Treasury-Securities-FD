import type { FOMCLatest } from "../api";

export function FOMCPanel({ data }: { data: FOMCLatest }) {
  const date = data.published_at ? new Date(data.published_at).toLocaleDateString() : "";
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
        <a
          href={data.url}
          target="_blank"
          rel="noreferrer noopener"
          style={{ color: "#e2e8f0", fontSize: 16, fontWeight: 600, textDecoration: "none" }}
        >
          {data.title}
        </a>
        <span style={{ color: "#64748b", fontSize: 13, whiteSpace: "nowrap" }}>{date}</span>
      </div>

      {data.summary_zh ? (
        <div
          style={{
            background: "#0f172a",
            border: "1px solid #334155",
            borderRadius: 6,
            padding: "10px 12px",
            color: "#e2e8f0",
            fontSize: 14,
            lineHeight: 1.6,
          }}
        >
          <div style={{ color: "#94a3b8", fontSize: 12, marginBottom: 6 }}>
            中文摘要 · {data.model ?? "LLM"}
          </div>
          {data.summary_zh}
        </div>
      ) : (
        <div style={{ color: "#64748b", fontSize: 13, fontStyle: "italic" }}>
          摘要未生成 — 啟動 vLLM 並 materialize `news_summaries` asset
        </div>
      )}

      <details style={{ color: "#94a3b8", fontSize: 13 }}>
        <summary style={{ cursor: "pointer" }}>原文 (英文)</summary>
        <pre
          style={{
            whiteSpace: "pre-wrap",
            background: "#020617",
            border: "1px solid #1e293b",
            borderRadius: 6,
            padding: 12,
            marginTop: 8,
            maxHeight: 360,
            overflow: "auto",
            fontSize: 12,
            color: "#cbd5e1",
          }}
        >
          {data.text}
        </pre>
      </details>
    </div>
  );
}
