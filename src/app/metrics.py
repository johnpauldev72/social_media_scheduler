import json
import os
from datetime import datetime, timezone, timedelta

from app.config import InitAppSettings

PHT = timezone(timedelta(hours=8))
METRICS_PATH = InitAppSettings.METRIC_PATH / "docs/data.json"


def log_event(brand: str, platform: str, title: str, status: str, detail: str = ""):
    os.makedirs(os.path.dirname(METRICS_PATH), exist_ok=True)
    data = {"last_run": None, "totals": {"success": 0, "failed": 0}, "logs": []}

    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

    now_pht = datetime.now(PHT).strftime("%Y-%m-%d %I:%M %p PHT")
    data["last_run"] = now_pht

    if status == "success":
        data["totals"]["success"] += 1
    elif status == "failed":
        data["totals"]["failed"] += 1

    data["logs"].insert(0, {
        "time": now_pht,
        "brand": brand,
        "platform": platform,
        "title": title,
        "status": status,
        "detail": detail,
    })
    data["logs"] = data["logs"][:100]  # Keep latest 100 logs lang para manatiling magaan

    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
