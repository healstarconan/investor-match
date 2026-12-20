"""Offline shortlist demo. Reads curated JSON only and never contacts investors."""

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit


def source_ok(value):
    url = urlsplit(value or "")
    return url.scheme in ("http", "https") and bool(url.hostname)


def shortlist(data, internal=None):
    if "history" in data:
        from pipeline import run
        return run(data, internal)
    cutoff = date.fromisoformat(data["as_of"])
    since = cutoff - timedelta(days=730)
    project = data["project"]
    firms = {item["id"]: item for item in data["institutions"]}
    if len(firms) != len(data["institutions"]) or not all(firms):
        raise ValueError("Investor IDs must be unique and nonempty")
    if internal is not None and set(internal) - set(firms):
        raise ValueError("Unmatched investor ID in private review")
    cases = {key: {} for key in firms}
    activity = {key: set() for key in firms}
    details = {key: {} for key in firms}
    for row in data["rounds"]:
        if date.fromisoformat(row["published"]) > cutoff:
            continue
        if not since <= date.fromisoformat(row["date"]) <= cutoff:
            continue
        if not row["event_id"] or not source_ok(row.get("source")):
            continue
        activity[row["investor_id"]].add(row["event_id"])
        if not project.get("sector") or row["sector"] != project["sector"]:
            continue
        events = cases[row["investor_id"]]
        details[row["investor_id"]].setdefault(row["event_id"], row)
        events.setdefault(row["event_id"], set()).add(row["source"])

    result = {"demo": data.get("demo", False), "as_of": data["as_of"],
              "mode": "internal" if internal is not None else "public",
              "ranked": [], "review": [], "blocked": []}
    for key, firm in firms.items():
        item = {"id": key, "name": firm["name"]}
        status = "review"
        if (source_ok(firm.get("source")) and firm.get("verified_on")
                and date.fromisoformat(firm["verified_on"]) <= cutoff):
            status = firm.get("decision")
            item["source"] = firm["source"]
        if internal is not None and key in internal:
            check = internal[key]
            if check.get("decision") == "block":
                status = "block"
            elif status != "block" and not (
                check.get("decision") == "clear"
                and check.get("checked_on") and check.get("valid_until")
                and date.fromisoformat(check["checked_on"]) <= cutoff
                <= date.fromisoformat(check["valid_until"])
            ):
                status = "review"
        if status == "block":
            result["blocked"].append(item)
            continue
        hits = [field for field in ("sector", "stage", "region")
                if project.get(field) and project[field] in firm.get(field + "s", [])]
        events = cases[key]
        total = len(activity[key])
        related = "sector" in hits or bool(events)
        if status != "clear" or not (related or (total >= 2 and ("stage" in hits or "region" in hits))):
            result["review"].append(item)
            continue
        if firm.get("conflict") or firm.get("hard_mismatch"):
            item["reason"] = "竞争关系或硬条件需复核"
            result["review"].append(item)
            continue
        parts = {k: v for k, v in (("sector", 24), ("stage", 12), ("region", 6)) if k in hits}
        comparable = []
        for deal in details[key].values():
            same_stage = bool(project.get("stage") and deal.get("stage") == project["stage"])
            same_region = bool(project.get("region") and deal.get("region") == project["region"])
            age = (cutoff - date.fromisoformat(deal["date"])).days
            value = 10 + 14 * same_stage + 8 * same_region + round(12 * (1 - age / 730))
            comparable.append((value, deal["event_id"]))
        if comparable:
            parts["best_case"], item["best_event"] = max(comparable)
            parts["repeat"] = min(4, len(events) - 1) * 2
        target = project.get("ticket")
        if target and firm.get("ticket_range") and project.get("currency") and project["currency"] == firm.get("currency"):
            low, high = firm["ticket_range"]
            if not low <= target <= high:
                item["reason"] = "单笔金额超出披露范围"
                result["review"].append(item)
                continue
            parts["ticket"] = 6
        else:
            item["unknown"] = ["ticket"]
        item["basis"] = "行业相关" if related else "拓展线索，行业待核"
        item["activity"] = total
        item.update(matches=hits, recent_rounds=len(events), components=parts, score=sum(parts.values()),
                    evidence={event: sorted(urls) for event, urls in events.items()})
        result["ranked"].append(item)
    for item in result["ranked"]:
        item["priority"] = 20 * min(12, item["activity"]) + item["score"]
    result["ranked"].sort(key=lambda item: (-item["priority"], item["id"]))
    return result


def main():
    parser = argparse.ArgumentParser(description="Rank investors from verified structured evidence")
    parser.add_argument("input", type=Path)
    parser.add_argument("--internal", type=Path, help="Optional external file for an authorized private review")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    checks = json.loads(args.internal.read_text(encoding="utf-8")) if args.internal else None
    from report_language import localize
    print(json.dumps(localize(shortlist(data, checks), data["project"]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
