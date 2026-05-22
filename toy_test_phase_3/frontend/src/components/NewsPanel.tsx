import type { NewsItem } from "../api";

export function NewsPanel({ data }: { data: NewsItem[] }) {
  if (data.length === 0) {
    return <div style={{ color: "#64748b", padding: 16 }}>沒有近期新聞</div>;
  }
  return (
    <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "flex", flexDirection: "column", gap: 10 }}>
      {data.map((n) => {
        const date = n.published_at ? new Date(n.published_at).toLocaleDateString() : "";
        return (
          <li
            key={n.id}
            style={{
              background: "#0f172a",
              border: "1px solid #1e293b",
              borderRadius: 6,
              padding: "10px 12px",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
              <a
                href={n.url}
                target="_blank"
                rel="noreferrer noopener"
                style={{ color: "#e2e8f0", fontSize: 14, fontWeight: 600, textDecoration: "none" }}
              >
                {n.title}
              </a>
              <span style={{ color: "#64748b", fontSize: 12, whiteSpace: "nowrap" }}>{date}</span>
            </div>
            <div style={{ color: "#64748b", fontSize: 11, marginTop: 2 }}>{n.source}</div>
            {n.summary_zh ? (
              <div style={{ color: "#cbd5e1", fontSize: 13, marginTop: 8, lineHeight: 1.5 }}>
                {n.summary_zh}
              </div>
            ) : n.summary_en ? (
              <div style={{ color: "#94a3b8", fontSize: 12, marginTop: 6, lineHeight: 1.5, fontStyle: "italic" }}>
                {n.summary_en}
              </div>
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}
