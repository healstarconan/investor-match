# Public sources and report export

English | [简体中文](web.zh-CN.md)

The assistant creates two UTF-8 files outside the skill directory. The host provides web search. The skill uses Python's standard library and needs no database or search API key. The fictional URLs below intentionally fail source checks.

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
- Optional `public_peers` and `public_firms` lists expand search queries only. Enter public names, never the target. Inspect `coverage_check` for concentration and stage gaps. Read each `match_proof` before reporting.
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

For requested follow-up, use public company names and the short list to research `followup_queries`. The host checks each original page. The offline script checks structure and consistency, so a URL alone cannot establish a claim. Append verified records, then rerun. These examples use rejected placeholder domains.

```jsonl
{"kind":"round_link","earlier":"A-seed","later":"A-angel","consecutive":true,"source":"https://example.invalid/timeline","published":"2026-02-03","verified":true}
{"kind":"person","firm":"Example Fund","name":"Alex Example","title":"Principal","current":true,"position_source":"https://example.invalid/team","tags":["Robotics"],"connection":"deal_team","event":"A-angel","deal_role":"participated","reason":"Named on the industrial robotics deal team","source":"https://example.invalid/deal","published":"2026-02-03","checked_on":"2026-05-01","verified":true}
{"kind":"bp","firm":"Example Fund","channel":"form","value":"https://example.invalid/apply","label":"Submit your pitch","official":true,"accepts_bp":true,"source":"https://example.invalid/ventures","published":"2026-05-01","checked_on":"2026-05-01","verified":true}
```

- `round_link` references two existing deal IDs for the same issuer. Use `consecutive` only with an explicit statement or verified timeline. Date order alone yields `earlier_only`. Same-day, bundled or ambiguous stages cannot establish a pair. Only investors named in the earlier deal qualify. A false `also_in_later` means no disclosure in this sample.
- `person` needs a role page, relevant tags or dimensions, a reason and its source. Use `connection: focus` for sector coverage. For `commentary` or `deal_team`, supply the relevant event. The latter also needs explicit individual responsibility, `deal_role` of `led` or `participated`. A firm's lead role cannot establish a person's role.
- `bp` needs the official page as `source`, the displayed submission label and the exact destination in `value` (email or HTTPS form). A destination on another domain must be linked explicitly by the firm. Omit private emails, general enquiries and unresolved conflicting directions.
- For people and BP routes use `checked_on` equal to the run's `as_of`. Use the original publication date for dated evidence and the access date for undated live pages. Do not backdate a check. Only ranked firms can have outreach entries.

## Export a shortlist

Set `WORK` to the directory holding your UTF-8 input files. From the skill directory, run the first command to plan searches. The host reads the sources and prepares the verified records. The next two commands run offline.

```sh
python3 -B scripts/web_match.py "$WORK/project.json"
python3 -B scripts/web_match.py "$WORK/project.json" "$WORK/articles.jsonl" > "$WORK/result.json"
python3 -B scripts/shortlist.py "$WORK/result.json" > "$WORK/shortlist.md"
```

The Markdown report follows the language of the saved results. It links each case to the disclosure naming that investor and uses the publication date of that source. Record `source_type` as `issuer`, `investor` or `filing` only when verified. For reprints, use `original_source` to identify the original article.

Keep the JSON file private. It can contain project details, diagnostics and follow-up research. Review each recommendation before sharing the report. The existing `web_match.py` JSON interface and the separate `match.py` command remain available.

To check the installation, run `for f in test_*.py; do python3 -B "$f" || exit 1; done` from the skill directory. The tests use fictional examples.
