"""Auditable shortlist from a single project and its sourced transaction history."""
from datetime import date, timedelta
from collections import defaultdict
from urllib.parse import urlsplit

from discover import WEIGHTS
from language import normalize_role, normalize_tags
import history
from signals import GENERIC, annotate as profile, compare


def valid_url(value):
    url = urlsplit(value or "")
    return url.scheme in ("http", "https") and bool(url.hostname)


def dated(value, cutoff):
    return bool(value) and date.fromisoformat(value) <= cutoff


def decision(firm, project, internal, cutoff):
    if firm.get("decision") == "block" or firm.get("hard_mismatch") or internal.get("decision") == "block":
        return "blocked", "触发排除条件"
    if firm.get("conflict"):
        return "review", "请核实是否存在直接竞争关系"
    if internal and not (internal.get("decision") == "clear" and dated(internal.get("checked_on"), cutoff)
                         and internal.get("valid_until") and date.fromisoformat(internal["valid_until"]) >= cutoff):
        return "review", "内部确认缺失或已过期"
    if (firm.get("decision") != "clear" or not valid_url(firm.get("source"))
            or not dated(firm.get("verified_on"), cutoff)):
        return "review", "核实机构主体、策略原文及核验时间"
    if project.get("ticket") and firm.get("ticket_range") and project.get("currency") and project["currency"] == firm.get("currency"):
        low, high = firm["ticket_range"]
        if not low <= project["ticket"] <= high:
            return "review", "单家出资目标与已披露区间不符"
        return "eligible", "金额区间吻合"
    return "eligible", "确认单家出资区间和币种"


# Explicit graph: Pre-B lies between A and B, but ordinary A and B are
# also neighbours. There is no assumed ordering for hybrids or strategic deals.
SERIES = "ABCDEFGH"
NEIGHBORS = {frozenset(pair) for pair in (
    ("种子前","种子"), ("种子","天使"), ("天使","PREA"), ("PREA","A"),
    *zip(SERIES,SERIES[1:]),
    *((a,"PRE"+b) for a,b in zip(SERIES,SERIES[1:])),
    *(("PRE"+b,b) for b in SERIES[1:]),
)}


def evidence_quality(cases):
    """Coverage of sourced participation, independent of the fit score."""
    companies = set()
    primary, corroborated = [], []
    for c in cases:
        companies.add(c["company_id"])
        origins = set()
        for ref in c["references"]:
            origin = ref.get("original_source") or ref["url"]
            host = urlsplit(origin).hostname.lower().removeprefix("www.")
            origins.add(host)
            if ref.get("source_type") in ("issuer","investor","filing"):
                primary.append(ref["url"])
        if len(origins) > 1:
            corroborated.append(c["event"])
    score = int(bool(companies)) + int(len(companies)>1) + int(bool(primary)) + int(bool(corroborated))
    return dict(score=score, level=["待补证","基础","中等","较充分","较充分"][score],
                companies=len(companies), primary_sources=sorted(set(primary)),
                multi_source_events=sorted(corroborated))


def case_score(case, target, day):
    # Generic product words are already removed by compare(). Match specific
    # terms symmetrically so adding unrelated tags cannot improve precision.
    shared = case["overlap"]
    sector = bool(case["sectors"])
    equal = case["stage"] == target["stage"] and target["stage"] not in ("","多阶段","债权或混合","战略")
    age = (day-date.fromisoformat(case["date"])).days
    product = len(shared.get("产品",[]))
    total = len(set(target["dims"]["产品"])-GENERIC) + len(case["products"])
    similarity = 2*product/total if product else 0
    flags = [True, sector, equal, bool(case["city"] and case["city"]==target["city"]),
             sector and equal, age<=180, *(key in shared for key in history.DIMENSIONS)]
    fields = ["活跃","行业","同阶段","同城","同行业同阶段","半年内",*history.DIMENSIONS]
    raw = dict(zip(fields,map(int,flags)))
    parts = {key:raw[key]*weight for key,weight in zip(fields,WEIGHTS)}
    adjacent = frozenset((case["stage"],target["stage"])) in NEIGHBORS
    raw["相邻轮次"] = int(adjacent)
    parts["相邻轮次"] = (3.5 if sector else 1) if adjacent else 0
    case["adjacent_stage"] = adjacent
    parts["产品"] = round(16*similarity,2) if sector or case["chain"] else 0
    lead = {"领投":4, "联合领投":2}.get(case["role"],0)
    if not sector:
        lead = 0
    elif not (product or "场景" in shared or case["chain"]):
        lead /= 4
    case.update(base=round(sum(parts.values()),2), product_similarity=round(similarity,4),
                lead_signal=lead*(2 if target.get("seeking_lead") else 1))
    return raw, parts


def score_cases(cases, target, day):
    counts, parts = {}, {}
    for case in cases:
        raw, parts[case["event"]] = case_score(case,target,day)
        for key,n in raw.items():
            counts[key] = counts.get(key,0) + n
    # Keep the strongest relevant round per company, irrespective of chronology.
    seen = defaultdict(int)
    for case in sorted(cases, key=lambda c:(-c["base"], c["event"])):
        company = case["company_id"]
        case["company_weight"] = 1 / (5 ** seen[company])
        seen[company] += 1
    # Apply portfolio-wide decay only after discounting repeated companies.
    cases.sort(key=lambda c:(-c["base"] * c["company_weight"], -c["company_weight"], c["event"]))
    earned = {}
    for index,case in enumerate(cases):
        weight = case["company_weight"] * 0.5**index
        case.update(weight=weight, contribution=round(case["base"]*weight,4))
        for key,n in parts[case["event"]].items():
            earned[key] = earned.get(key,0) + n*weight
    common = [c for c in cases if c["sectors"]]
    age = min(((day-date.fromisoformat(c["date"])).days for c in cases), default=731)
    bonus = {
        "上下游": 6*any(c["chain"] for c in cases),
        "应用场景": 3*any("场景" in c["overlap"] for c in common),
        "客户类型": 2*any("客户" in c["overlap"] for c in common),
        "领投经历": max((c["lead_signal"] for c in cases),default=0),
        "近期出手": 2 if age<=90 else 1 if age<=365 else 0,
    }
    earned.update({"加分·"+k:v for k,v in bonus.items()})
    points = {k:round(v,4) for k,v in earned.items() if round(v,4)}
    return dict(score=round(sum(points.values()),4), points=points, counts=counts,
                bonus_detail=bonus, bonus=sum(bonus.values()))


def run(data, internal=None):
    target = profile(data["project"])
    day = date.fromisoformat(target["date"])
    cutoff = day - timedelta(days=1)
    firms = {f["id"]: f for f in data.get("institutions", [])}
    if len(firms) != len(data.get("institutions", [])) or not all(firms):
        raise ValueError("Investor IDs must be unique and nonempty")
    if internal is not None and set(internal) - firms.keys():
        raise ValueError("Unknown investor in private review")
    if not target.get("company_id"):
        raise ValueError("Missing target company identifier")
    out = dict(scoring="company-decay-v4", as_of=str(cutoff), demo=data.get("demo", False),
               mode="internal" if internal is not None else "public",
               profile={k:target[k] for k in ("tags","stage","dims")},
               ranked=[], leads=[], review=[], blocked=[], research_order=[], excluded=0)
    seen, conflicts = set(), set()
    evidence = defaultdict(list)
    all_activity = defaultdict(list)
    for raw in data["history"]:
        if not raw.get("event") or not raw.get("company_id"):
            raise ValueError("Missing event or company identifier")
        if raw["event"] in seen:
            raise ValueError("Merge duplicate event IDs before scoring")
        seen.add(raw["event"])
        if (not valid_url(raw.get("source")) or raw["company_id"] == target["company_id"]
                or not dated(raw.get("published"),cutoff) or not dated(raw.get("date"),cutoff)
                or (day-date.fromisoformat(raw["date"])).days > 730):
            out["excluded"] += 1
            continue
        r = profile(raw)
        sectors,shared,links = compare(target,r)
        for i in sorted(set(raw["investors"])):
            proof = raw.get("proofs",{}).get(i, {})
            when = proof.get("published",raw["published"])
            link = proof.get("source",raw["source"])
            role = normalize_role(proof.get("role") or "未披露")
            if not dated(when,cutoff) or not valid_url(link) or role in ("财务顾问","顾问","FA","基金出资人","LP"):
                continue
            if "proofs" in raw and i not in raw["proofs"]:
                continue
            if not i:
                raise ValueError("Missing investor ID")
            if raw.get("direct_competitor"):
                conflicts.add(i)
            all_activity[i].append(r["date"])
            if not sectors and not links:
                # Retain unrelated events for audit, never for fit or recency.
                evidence.setdefault(i, [])
                continue
            refs = proof.get("references") or [dict(url=link,published=when,
                        source_type=proof.get("source_type",raw.get("source_type","unspecified")))]
            refs = [ref for ref in refs if valid_url(ref.get("url")) and dated(ref.get("published"),cutoff)
                    and (not ref.get("original_source") or valid_url(ref["original_source"]))]
            commercial = raw.get("commercial") or {}
            if not dated(commercial.get("published"),cutoff) or not valid_url(commercial.get("source")):
                commercial = {}
            evidence[i].append(dict(commercial=commercial, company_id=r["company_id"], references=refs, event=r["event"], company=r.get("name") or r["company_id"],
                date=r["date"], published=when, source=link, sectors=sectors, chain=links,
                role=role, overlap=shared, stage=r["stage"], raw_stage=raw.get("stage"),
                products=sorted(set(r["dims"]["产品"])-GENERIC), city=r["city"]))
    # Include current mandates without a transaction as unscored leads.
    for i,f in firms.items():
        if (set(normalize_tags(f.get("sectors",[]))).intersection(target["tags"]) and dated(f.get("verified_on"),cutoff)
                and valid_url(f.get("source"))):
            evidence.setdefault(i,[])
    metrics = {i:score_cases(cases,target,day) for i,cases in evidence.items()}
    for i in sorted(metrics,key=lambda k:(-metrics[k]["score"],k)):
        firm = firms.get(i, {})
        check = (internal or {}).get(i, None)
        if internal is not None and i in internal and not check:
            check = {"decision":"review"}
        bucket, why = decision(firm,target,check or {},cutoff)
        if i in conflicts and bucket!="blocked":
            bucket,why="review","所投项目存在直接竞争线索，需复核"
        if i in data.get("blocked", []):
            bucket, why = "blocked", "项目排除名单"
        item = dict(id=i,name=firm.get("name") or i,check=why)
        if bucket == "blocked":
            out[bucket].append(item)
            continue
        cases = evidence[i]
        linked = any(r["chain"] for r in cases)
        product = any(r["sectors"] and "产品" in r["overlap"] for r in cases)
        scene = any(r["sectors"] and "场景" in r["overlap"] for r in cases)
        if bucket == "eligible":
            bucket = "ranked"
        basis = ("同类交易" if product else "上下游线索" if linked else "场景相近" if scene
                 else "行业相关" if any(r["sectors"] for r in cases) else "拓展线索")
        if not cases and set(normalize_tags(firm.get("sectors",[]))).intersection(target["tags"]):
            basis="仅有公开偏好"
        leads = [r for r in cases if r["role"] in ("领投","联合领投")]
        item.update(**metrics[i], basis=basis, evidence=cases[:3], activity=len(cases),
                    evidence_quality=evidence_quality(cases), overall_activity=len(all_activity[i]),
                    overall_latest=max(all_activity[i],default=None),
                    latest=max((r["date"] for r in cases),default=None), lead_count=len(leads),
                    lead_example=max(leads,key=lambda r:(r["lead_signal"],r["date"])) if leads else None)
        if valid_url(firm.get("source")) and dated(firm.get("verified_on"),cutoff):
            item["institution_source"]=firm["source"]
        if bucket=="ranked":
            out["research_order"].append(dict(id=i,name=item["name"],basis=basis))
            if basis in ("拓展线索","仅有公开偏好"):
                out["leads"].append(item)
        out[bucket].append(item)
    return out
