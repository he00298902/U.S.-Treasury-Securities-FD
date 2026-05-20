export type Health = {
  status: string;
  mode: "mock" | "real";
  data_dir: string;
  data_dir_exists: boolean;
};
export type YieldPoint = { tenor: string; years: number; yield: number };
export type InflationPoint = { date: string; cpi: number; core_cpi: number };

export type EtlFile = {
  source: string;
  series: string;
  file: string;
  rows: number;
  last_modified: string;
};
export type EtlStatus = {
  data_dir: string;
  file_count: number;
  total_rows: number;
  files: EtlFile[];
};

async function getJson<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json() as Promise<T>;
}

export const api = {
  health: () => getJson<Health>("/health"),
  yieldCurve: () => getJson<YieldPoint[]>("/api/yields/curve"),
  inflation: (years = 5) => getJson<InflationPoint[]>(`/api/inflation?years=${years}`),
  etlStatus: () => getJson<EtlStatus>("/api/etl/status"),
};
