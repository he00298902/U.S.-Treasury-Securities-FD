"""Dagster assets that fetch + write parquet partitioned by year."""
from datetime import datetime, timezone

import pandas as pd
from dagster import AssetExecutionContext, MetadataValue, Output, asset

from .config import settings
from .crawlers.fomc import fetch_fomc_documents
from .crawlers.news_rss import fetch_news_items
from .fetchers import (
    INFLATION_SERIES,
    PMI_SERIES,
    YIELD_SERIES,
    fetch_inflation,
    fetch_pmi,
    fetch_yield,
)
from .io import existing_doc_ids, merge_doc_table, merge_partitioned
from .llm.summarize import is_llm_up, summarize_zh


@asset(
    group_name="fred",
    description="Daily UST yields (DGS1MO..DGS30). One parquet file per series per year.",
)
def yield_series_parquet(context: AssetExecutionContext) -> Output[dict]:
    written: dict[str, int] = {}
    files: list[str] = []
    for sid in YIELD_SERIES:
        df = fetch_yield(sid)
        paths = merge_partitioned("fred", sid, df)
        written[sid] = len(df)
        files.extend(str(p) for p in paths)
        context.log.info(f"{sid}: wrote {len(df)} rows to {len(paths)} file(s)")
    return Output(
        value=written,
        metadata={
            "total_rows": sum(written.values()),
            "series_count": len(written),
            "files": MetadataValue.json(files),
        },
    )


@asset(
    group_name="fred",
    description="Monthly CPI levels (CPIAUCSL, CPILFESL). YoY is computed on query.",
)
def inflation_series_parquet(context: AssetExecutionContext) -> Output[dict]:
    written: dict[str, int] = {}
    files: list[str] = []
    for sid in INFLATION_SERIES:
        df = fetch_inflation(sid)
        paths = merge_partitioned("fred", sid, df)
        written[sid] = len(df)
        files.extend(str(p) for p in paths)
        context.log.info(f"{sid}: wrote {len(df)} rows to {len(paths)} file(s)")
    return Output(
        value=written,
        metadata={
            "total_rows": sum(written.values()),
            "series_count": len(written),
            "files": MetadataValue.json(files),
        },
    )


@asset(
    group_name="fred",
    description="Monthly ISM PMI (NAPMPI manufacturing, NAPMNMI services). Values 0-100.",
)
def pmi_series_parquet(context: AssetExecutionContext) -> Output[dict]:
    written: dict[str, int] = {}
    files: list[str] = []
    for sid in PMI_SERIES:
        df = fetch_pmi(sid)
        paths = merge_partitioned("fred", sid, df)
        written[sid] = len(df)
        files.extend(str(p) for p in paths)
        context.log.info(f"{sid}: wrote {len(df)} rows to {len(paths)} file(s)")
    return Output(
        value=written,
        metadata={
            "total_rows": sum(written.values()),
            "series_count": len(written),
            "files": MetadataValue.json(files),
        },
    )


@asset(
    group_name="crawl",
    description="FOMC statements discovered via Fed monetary RSS; HTML body extracted to text.",
)
def fomc_documents(context: AssetExecutionContext) -> Output[dict]:
    df = fetch_fomc_documents()
    if df.empty:
        context.log.info("No FOMC entries found in RSS feed")
        return Output(value={"new": 0}, metadata={"new": 0})
    seen = existing_doc_ids("fomc")
    fresh = df[~df["id"].isin(seen)].copy()
    paths = merge_doc_table("fomc", df)
    context.log.info(f"FOMC: {len(fresh)} new of {len(df)} fetched -> {len(paths)} file(s)")
    return Output(
        value={"total": len(df), "new": len(fresh)},
        metadata={
            "total": len(df),
            "new": len(fresh),
            "files": MetadataValue.json([str(p) for p in paths]),
        },
    )


@asset(
    group_name="crawl",
    description="Financial news items from configured RSS feeds; dedup by URL hash.",
)
def news_items(context: AssetExecutionContext) -> Output[dict]:
    df = fetch_news_items()
    if df.empty:
        context.log.info("No news entries found")
        return Output(value={"new": 0}, metadata={"new": 0})
    seen = existing_doc_ids("news")
    fresh = df[~df["id"].isin(seen)].copy()
    paths = merge_doc_table("news", df)
    context.log.info(f"News: {len(fresh)} new of {len(df)} fetched -> {len(paths)} file(s)")
    return Output(
        value={"total": len(df), "new": len(fresh)},
        metadata={
            "total": len(df),
            "new": len(fresh),
            "files": MetadataValue.json([str(p) for p in paths]),
        },
    )


def _build_summary_rows(docs: pd.DataFrame, source_kind: str, text_col: str, already: set[str]) -> pd.DataFrame:
    """Run LLM on each unseen doc; return rows ready for merge_doc_table('summaries')."""
    rows: list[dict] = []
    for _, doc in docs.iterrows():
        if doc["id"] in already:
            continue
        text = doc.get(text_col) or doc.get("summary_en") or doc.get("title") or ""
        if not text:
            continue
        try:
            summary = summarize_zh(text)
        except Exception as e:
            summary = f"[summary failed] {e}"
        rows.append({
            "id": doc["id"],
            "source_kind": source_kind,
            "source_date": doc["published_at"],
            "title": doc["title"],
            "url": doc["url"],
            "summary_zh": summary,
            "model": settings.llm_model,
            "generated_at": pd.Timestamp(datetime.now(timezone.utc)),
            "published_at": doc["published_at"],
        })
    return pd.DataFrame(rows)


@asset(
    group_name="llm",
    deps=[fomc_documents, news_items],
    description="Chinese summaries via Ollama qwen2.5:7b for unseen fomc + news entries.",
)
def news_summaries(context: AssetExecutionContext) -> Output[dict]:
    if not is_llm_up():
        context.log.warning(
            f"LLM endpoint {settings.llm_base_url} not reachable; skipping summary generation. "
            "Start vLLM (or any OpenAI-compatible server) first."
        )
        return Output(value={"generated": 0}, metadata={"generated": 0, "skipped": True})

    already = existing_doc_ids("summaries")
    generated_rows: list[pd.DataFrame] = []

    fomc_dir = settings.data_dir / "fomc"
    if fomc_dir.exists():
        fomc_df = pd.concat(
            [pd.read_parquet(p) for p in fomc_dir.glob("*.parquet")],
            ignore_index=True,
        ) if any(fomc_dir.glob("*.parquet")) else pd.DataFrame()
        if not fomc_df.empty:
            generated_rows.append(_build_summary_rows(fomc_df, "fomc", "text", already))

    news_dir = settings.data_dir / "news"
    if news_dir.exists():
        news_df = pd.concat(
            [pd.read_parquet(p) for p in news_dir.glob("*.parquet")],
            ignore_index=True,
        ) if any(news_dir.glob("*.parquet")) else pd.DataFrame()
        if not news_df.empty:
            generated_rows.append(_build_summary_rows(news_df, "news", "summary_en", already))

    if not generated_rows:
        return Output(value={"generated": 0}, metadata={"generated": 0})

    out = pd.concat(generated_rows, ignore_index=True)
    if out.empty:
        return Output(value={"generated": 0}, metadata={"generated": 0})
    paths = merge_doc_table("summaries", out)
    context.log.info(f"Summaries: generated {len(out)} -> {len(paths)} file(s)")
    return Output(
        value={"generated": len(out)},
        metadata={
            "generated": len(out),
            "files": MetadataValue.json([str(p) for p in paths]),
        },
    )
