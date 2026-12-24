# Web research and scoring

English | [简体中文](web.zh-CN.md)

The assistant creates two UTF-8 files outside the skill directory. The host provides web search. Scoring uses Python's standard library and needs no database or search API key. The fictional URLs below intentionally fail source checks.

## project.json

```json
{
  "description": "Simulation and testing software for industrial robot manufacturers, with two paying customers",
  "language": "en",
  "market": "United States",
  "search_language": "en",
  "terms": ["industrial robot simulation", "virtual commissioning", "robot testing software"],
  "city": "Hangzhou",
  "stage": "Angel",
  "currency": "CNY",
  "round_total": 10000000,
  "tags": ["Robotics", "Industrial", "Software & IT"],
  "dims": {
    "product": ["simulation", "testing tools"],
    "value_chain": ["software"],
    "application": ["robot simulation", "industrial automation"],
    "customer": ["industrial robot manufacturers"]
  }
}
```

- **Report and search.** Set `language` to `en` or `zh-CN` for output labels. If omitted, the script infers it from the description. Set `market` to the target investor region in the search language. Use `search_language` to choose English or Simplified Chinese query suffixes. Extract `terms` as a nonempty array of public phrases in that market's language. Translate full queries as needed for other markets. Disclose only public terms, location and stage. Omit sensitive locations. A startup's `city` is separate from the target investor market.
- Optional `public_peers` and `public_firms` lists expand search queries only. Enter public names, never the target. They confer no points. Inspect `coverage_check` for concentration and stage gaps. Read each `match_proof` before reporting.
- **Scope.** `as_of` is inclusive and defaults to the local date. Use YYYY-MM-DD throughout. `limit` defaults to 5. Use the same `company_id` as the target's `company` in reports to exclude its own deals. Use a stable code for confidential names.
- **Financing.** Set `ticket` only for a single investor's target check and `seeking_lead` only for an explicit lead request. Use base currency units consistently. Historical deals do not establish current capacity.
- **Vocabulary.** Keep sector tags and dimensions consistent across target and deals. Reuse exactly the same terms for specialized concepts beyond the built-in vocabulary. Missing labels can trigger keyword extraction. Use an empty array for a dimension checked but unknown. A customer's product is distinct from the startup's product. Do not infer payment from a pilot.
- **Checks.** Put exclusions in `blocked`. Key `checks` by firm, e.g. `{"Example Fund":{"decision":"review","reason":"Ambiguous legal entity"}}`. Use `block` for confirmed exclusions or `conflict: true` for potential competition. If known, enter `ticket_range` as two numbers with a matching `currency`.
- **Identity.** An `aliases` entry can map a verified name to a brand, e.g. `{"Reported name":{"brand":"Example Fund","source":"https://example.invalid/identity"}}`. Keep unresolved names and distinct fund strategies separate.

## articles.jsonl

Use one JSON object per line. Set `verified` to true only after reading the source and confirming the relevant date, names, transaction and roles. Put uncertain identities under review in `checks`. Omit full articles, private contact information and unrelated page content.

```jsonl
{"event":"A-angel","company":"Example Robotics","stage":"Angel","published":"2026-02-03","description":"Virtual commissioning and testing software for industrial robots","tags":["Industrial","Robotics"],"dims":{"product":["simulation"],"application":["industrial automation"],"value_chain":["software"],"customer":[]},"investors":{"lead":["Example Fund"],"participated":["Example Ventures"],"FA":["Example Adviser"]},"source":"https://example.invalid/news","verified":true}
{"mandate":"Example Capital","sectors":["Industrial"],"source":"https://example.invalid/portfolio","published":"2026-03-02","verified":true}
```

- Supply `event`, `company`, `description`, `investors`, `published` and `source` for a deal. Use `date` for the transaction date and `date_source` for a separate source if needed. Otherwise the earliest eligible disclosure serves as a proxy. Reprints cannot make an old deal recent. Use only evidence known by the cutoff.
- Reuse the event, company, normalized stage and profile across articles about a round. List only the investors that each source confirms. Use distinct IDs and `separate_round: true` for verified independent closes at the same stage. Keep bundled rounds together with a combined label such as “Seed and Angel”. Hold unresolved duplicates out of scoring.
- Direct roles include `lead`, `co-lead`, `participated`, `follower`, `follow-on`, `sole` and `strategic`. Reserve `follow-on` for reinvestment by an existing investor. Use `participated` when involvement is certain but seniority is unknown. FA and LP roles do not count as direct investments. Set `direct_competitor: true` for direct or strongly suspected competition to move the investors to review.
- Use `mandate` for a firm strategy or official portfolio, with `sectors` aligned to project tags. For an undated website use the actual access date as `published` and add `date_basis` with “website access date”. Never backdate a current mandate. A mandate alone is a research lead.

## Follow-up records in articles.jsonl

After the initial run use public company names and the short list to research `followup_queries`. The host checks each original page. The offline script checks structure and consistency, so a URL alone cannot establish a claim. Append verified records, then rerun. These examples use rejected placeholder domains.

```jsonl
{"kind":"round_link","earlier":"A-seed","later":"A-angel","consecutive":true,"source":"https://example.invalid/timeline","published":"2026-02-03","verified":true}
{"kind":"person","firm":"Example Fund","name":"Alex Example","title":"Principal","current":true,"position_source":"https://example.invalid/team","tags":["Robotics"],"connection":"deal_team","event":"A-angel","deal_role":"participated","reason":"Named on the industrial robotics deal team","source":"https://example.invalid/deal","published":"2026-02-03","checked_on":"2026-05-01","verified":true}
{"kind":"bp","firm":"Example Fund","channel":"form","value":"https://example.invalid/apply","label":"Submit your pitch","official":true,"accepts_bp":true,"source":"https://example.invalid/ventures","published":"2026-05-01","checked_on":"2026-05-01","verified":true}
```

- `round_link` references two existing deal IDs for the same issuer. Use `consecutive` only with an explicit statement or verified timeline. Date order alone yields `earlier_only`. Same-day, bundled or ambiguous stages cannot establish a pair. Only investors named in the earlier deal qualify. A false `also_in_later` means no disclosure in this sample.
- `person` needs a role page, relevant tags or dimensions, a reason and its source. Use `connection: focus` for sector coverage. For `commentary` or `deal_team`, supply the relevant event. The latter also needs explicit individual responsibility, `deal_role` of `led` or `participated`. A firm's lead role cannot establish a person's role.
- `bp` needs the official page as `source`, the displayed submission label and the exact destination in `value` (email or HTTPS form). A destination on another domain must be linked explicitly by the firm. Omit private emails, general enquiries and unresolved conflicting directions.
- For people and BP routes use `checked_on` equal to the run's `as_of`. Use the original publication date for dated evidence and the access date for undated live pages. Do not backdate a check. Only ranked firms can have outreach entries.

## Read the scores

Web and structured history modes use `pipeline.run` version `company-decay-v4`. The legacy `discover.py` is a linear benchmark. Compare scores within the same sample.

1. **Base per deal.** For each eligible event in 730 days, activity adds 1, sector overlap 3, matching stage 2, same city 0 and a combined sector and stage match another 5. Activity within 180 days adds 1. Shared value chain, application and paying customer type add 1, 2 and 1. Age is measured from the day after the cutoff.
2. **Product.** Deduplicate concrete labels, dropping broad terms such as software, platform and robot. For a common sector or recognized supply-chain link, the score is 16 × twice the number of shared labels divided by the sum of both label counts, rounded to two decimals. Missing concrete labels on either side give zero. One shared label out of two on each side gives 8. Normalize synonyms using evidence.
3. **Diminishing returns.** For each firm, order each portfolio company's distinct rounds by descending `base`, breaking ties by event ID. The first gets `company_weight` 1, the next 1/5, then 1/25, and so on. Reorder all the firm's cases by descending `base × company_weight`, preferring the larger company weight, then event ID on ties. At position j, starting at 0, apply `weight = company_weight × 0.5^j` to each component. A company's second and third matches therefore carry at most 10% and 1%. Roles, dates, firm bonuses and source coverage retain all eligible rounds. Reprints add no weight.
4. **Firm bonuses.** Supply-chain links add 6, same-sector application overlap 3 and same-sector customer overlap 2. The latest deal adds 2 within 90 days or 1 within 91–365 days. Each applies once without decay.
5. **Leadership.** In the same sector with overlapping products, applications or linked supply chains, a lead adds 4 and a co-lead 2. A sector match alone earns 1 or 0.5. Other sectors, follow-ons, sole participation and unspecified roles earn zero. Double these values for an explicit lead request. Use only the strongest signal. Keep `first_published` for earliest participation and the clearest eligible source for the role. Resolve conflicting evidence first.

`counts` records raw hits, `points` their weighted contributions and `bonus_detail` firm bonuses. `evidence` shows up to three top cases after discounting with `company_weight`, final `weight` and `contribution`. `lead_example` stores the strongest lead evidence and `events` the deals and sources. Save the inputs and `result.json` together outside the skill for reproducibility.

## Relevance, stage and evidence

Only deals sharing a sector or a recognized value-chain link count toward fit, activity, leadership, latest deal or recency. All disclosed deals within scope remain available for audit through events, overall_activity and overall_latest. Conflicts still require review.

Use half the exact-stage credit for adjacent stages before the repeat-deal discount. This is 3.5 points for same-sector deals and 1 for value-chain-only deals. Neighbors include pre-seed → seed → angel → Pre-A → A → B through H. Pre-B is adjacent to both A and B, likewise for later pre-series. Unknown, strategic, mixed and combined stages get no stage credit. This never overrides a hard exclusion.

Show evidence_quality separately from fit. Award one point each for a sourced relevant participation, at least two distinct relevant companies, corroborating source hosts naming the same investor in one round, and at least one explicitly verified primary deal disclosure. Set source_type to issuer, investor or filing only when verified. Leave unspecified otherwise. For syndicated pieces, set original_source to the source URL of the original so mirrors count once. Host diversity alone does not prove independence. Portfolio or mandate pages and date-only references do not count as deal corroboration. Levels are Missing (0), Basic (1), Moderate (2) and Substantial (3–4). No contribution to scoring, sorting or tie-breaking.
