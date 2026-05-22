export type Health = {
  status: string;
  mode: "mock" | "real";
  data_dir: string;
  data_dir_exists: boolean;
};
export type YieldPoint = { tenor: string; years: number; yield: number };
export type InflationPoint = { date: string; cpi: number; core_cpi: number };
export type PMIPoint = { date: string; manufacturing: number | null; services: number | null };
export type FOMCLatest = {
  id: string;
  published_at: string;
  title: string;
  url: string;
  text: string;
  summary_zh: string | null;
  model: string | null;
  generated_at: string | null;
};
export type NewsItem = {
  id: string;
  published_at: string;
  title: string;
  url: string;
  summary_en: string | null;
  source: string;
  summary_zh: string | null;
};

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
  pmi: (months = 24) => getJson<PMIPoint[]>(`/api/pmi?months=${months}`),
  fomcLatest: () => getJson<FOMCLatest>("/api/fomc/latest"),
  news: (days = 7) => getJson<NewsItem[]>(`/api/news?days=${days}`),
  etlStatus: () => getJson<EtlStatus>("/api/etl/status"),
};
