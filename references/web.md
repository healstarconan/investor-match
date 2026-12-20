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
- **Scope.** `as_of` is inclusive and defaults to the local date. Use YYYY-MM-DD throughout. `limit` defaults to 5. Use the same `company_id` as the target's `company` in reports to exclude its own deals. Use a stable code for confidential names.
- **Financing.** Set `ticket` only for a single investor's target check and `seeking_lead` only for an explicit lead request. Use base currency units consistently. Historical deals do not establish current capacity.
- **Vocabulary.** Keep sector tags and dimensions consistent across target and deals. Reuse exactly the same terms for specialized concepts beyond the built-in vocabulary. Missing labels can trigger keyword extraction. Use an empty array for a dimension checked but unknown. A customer's product is distinct from the startup's product. Do not infer payment from a pilot.
- **Checks.** Put exclusions in `blocked`. Key `checks` by firm, e.g. `{"Example Fund":{"decision":"review","reason":"Ambiguous legal entity"}}`. Use `block` for confirmed exclusions or `conflict: true` for potential competition. If known, enter `ticket_range` as two numbers with a matching `currency`.
- **Identity.** An `aliases` entry can map a verified name to a brand, e.g. `{"Reported name":{"brand":"Example Fund","source":"https://example.invalid/identity"}}`. Keep unresolved names and distinct fund strategies separate.

## articles.jsonl

Use one JSON object per line. Set `verified` to true only after reading the source and confirming the relevant date, names, transaction and roles. Put uncertain identities under review in `checks`. Omit full articles, contacts and unrelated page content.

```jsonl
{"event":"A-angel","company":"Example Robotics","stage":"Angel","published":"2026-02-03","description":"Virtual commissioning and testing software for industrial robots","tags":["Industrial","Robotics"],"dims":{"product":["simulation"],"application":["industrial automation"],"value_chain":["software"],"customer":[]},"investors":{"lead":["Example Fund"],"participated":["Example Ventures"],"FA":["Example Adviser"]},"source":"https://example.invalid/news","verified":true}
{"mandate":"Example Capital","sectors":["Industrial"],"source":"https://example.invalid/portfolio","published":"2026-03-02","verified":true}
```

- Supply `event`, `company`, `description`, `investors`, `published` and `source` for a deal. Use `date` for the transaction date and `date_source` for a separate source if needed. Otherwise the earliest eligible disclosure serves as a proxy. Reprints cannot make an old deal recent. Use only evidence known by the cutoff.
- Reuse the event, company, normalized stage and profile across articles about a round. List only the investors that each source confirms. Use distinct IDs and `separate_round: true` for verified independent closes at the same stage. Keep bundled rounds together with a combined label such as “Seed and Angel”. Hold unresolved duplicates out of scoring.
- Direct roles include `lead`, `co-lead`, `participated`, `follower`, `follow-on`, `sole` and `strategic`. Reserve `follow-on` for reinvestment by an existing investor. Use `participated` when involvement is certain but seniority is unknown. FA and LP roles do not count as direct investments. Set `direct_competitor: true` for direct or strongly suspected competition to move the investors to review.
- Use `mandate` for a firm strategy or official portfolio, with `sectors` aligned to project tags. For an undated website use the actual access date as `published` and add `date_basis` with “website access date”. Never backdate a current mandate. A mandate alone is a research lead.

## Read the scores

Web and structured history modes use `pipeline.run` version `product-decay-lead-v2`. The legacy `discover.py` is a linear benchmark. Compare scores within the same sample.

1. **Base per deal.** For each eligible event in 730 days, activity adds 1, sector overlap 3, matching stage 2, same city 0 and a combined sector and stage match another 5. Activity within 180 days adds 1. Shared value chain, application and paying customer type add 1, 2 and 1. Age is measured from the day after the cutoff.
2. **Product.** Deduplicate concrete labels, dropping broad terms such as software, platform and robot. For a common sector or recognized supply-chain link, the score is 16 × twice the number of shared labels divided by the sum of both label counts, rounded to two decimals. Missing concrete labels on either side give zero. One shared label out of two on each side gives 8. Normalize synonyms using evidence.
3. **Diminishing returns.** Sort each firm's deals by descending `base`, breaking ties by event ID. Weights start at 100% and halve each time, summing to less than 2. Reprints add no weight. Independent rounds may count separately.
4. **Firm bonuses.** Supply-chain links add 6, same-sector application overlap 3 and same-sector customer overlap 2. The latest deal adds 2 within 90 days or 1 within 91–365 days. Each applies once without decay.
5. **Leadership.** In the same sector with overlapping products, applications or linked supply chains, a lead adds 4 and a co-lead 2. A sector match alone earns 1 or 0.5. Other sectors, follow-ons, sole participation and unspecified roles earn zero. Double these values for an explicit lead request. Use only the strongest signal. Keep `first_published` for earliest participation and the clearest eligible source for the role. Resolve conflicting evidence first.

`counts` records raw hits, `points` their weighted contributions and `bonus_detail` firm bonuses. `evidence` shows up to three top cases with `weight` and `contribution`. `lead_example` stores the strongest lead evidence and `events` the deals and sources. Save the inputs and `result.json` together outside the skill for reproducibility.
