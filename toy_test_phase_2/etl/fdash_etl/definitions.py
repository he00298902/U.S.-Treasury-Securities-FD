"""Dagster Definitions — entrypoint for `dagster dev` and CLI materialize."""
from dagster import (
    Definitions,
    ScheduleDefinition,
    define_asset_job,
    load_assets_from_modules,
)

from . import assets

all_assets = load_assets_from_modules([assets])

daily_etl = define_asset_job(name="daily_etl", selection="*")

# 16:00 UTC every weekday (after US close)
daily_schedule = ScheduleDefinition(job=daily_etl, cron_schedule="0 16 * * 1-5")

defs = Definitions(
    assets=all_assets,
    jobs=[daily_etl],
    schedules=[daily_schedule],
)
