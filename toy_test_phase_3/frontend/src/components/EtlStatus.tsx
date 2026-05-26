import type { EtlStatus as EtlStatusT } from "../api";

export function EtlStatus({ data }: { data: EtlStatusT }) {
  const newest = data.files.reduce<string | null>(
    (acc, f) => (acc === null || f.last_modified > acc ? f.last_modified : acc),
    null
  );
  return (
    <div>
      <div style={{ display: "flex", gap: 24, marginBottom: 12, color: "#cbd5e1", fontSize: 13 }}>
        <span><strong>Files</strong>: {data.file_count}</span>
        <span><strong>Total rows</strong>: {data.total_rows.toLocaleString()}</span>
        <span><strong>Newest write</strong>: {newest ? new Date(newest).toLocaleString() : "—"}</span>
      </div>
      <div style={{ maxHeight: 240, overflowY: "auto", border: "1px solid #1e293b", borderRadius: 6 }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
          <thead style={{ position: "sticky", top: 0, background: "#0b1220" }}>
            <tr style={{ textAlign: "left", color: "#94a3b8" }}>
              <th style={th}>Source</th>
              <th style={th}>Series</th>
              <th style={th}>File</th>
              <th style={{ ...th, textAlign: "right" }}>Rows</th>
              <th style={th}>Last modified</th>
            </tr>
          </thead>
          <tbody>
            {data.files.map((f) => (
              <tr key={`${f.source}/${f.series}/${f.file}`} style={{ borderTop: "1px solid #1e293b" }}>
                <td style={td}>{f.source}</td>
                <td style={f.series ? td : { ...td, color: "#475569" }}>
                  {f.series || "—"}
                </td>
                <td style={{ ...td, color: "#64748b" }}>{f.file}</td>
                <td style={{ ...td, textAlign: "right" }}>{f.rows.toLocaleString()}</td>
                <td style={{ ...td, color: "#94a3b8" }}>{new Date(f.last_modified).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const th: React.CSSProperties = { padding: "6px 10px", fontWeight: 500 };
const td: React.CSSProperties = { padding: "6px 10px", color: "#e2e8f0" };
