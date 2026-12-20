# Investor Match

**English** · [简体中文](README.zh-CN.md)

Give your AI assistant a short company description. Get a shortlist of investors, the deals that make each one relevant, and a question to ask before sending your pitch.

[Download investor-match.zip](https://github.com/healstarconan/investor-match/releases/latest/download/investor-match.zip) · [Releases](https://github.com/healstarconan/investor-match/releases) · [Report an issue](https://github.com/healstarconan/investor-match/issues)

## Try it

Use an assistant that supports Agent Skills, web search, and Python 3.9 or later. The skill uses the assistant’s own search tools and the Python standard library. You don’t need an investor database or a separate search API key.

1. Download the ZIP above. If your assistant supports importing a skill archive, import it directly.
2. For Codex, extract the `investor-match` folder to `~/.agents/skills/`. Check that `~/.agents/skills/investor-match/SKILL.md` exists, then start a new session.
3. Describe your product, customers, and fundraising plans. A sentence is enough to start.

> $investor-match We build simulation software for industrial robot manufacturers. Two customers are paying, and we’re raising a $1.5M seed round. Find three US investors who might lead. Show the deals behind each match and flag competitive overlap.

**Example result · fictional**

| Investor | Relevant deal | Question for the first call |
| --- | --- | --- |
| Example Fund A | Led a seed round for a factory simulation startup in May 2026. Its customers are systems integrators. | Do you also back standalone testing tools sold directly to robot manufacturers? |

Live results link to the underlying disclosures. The report follows your language unless you request another. You can ask in Chinese for a US investor search and get a Chinese report based on English sources.

## How the shortlist is built

- The assistant searches for comparable financings, adjacent products, and published investment mandates in the target market. It reads the sources and records investor roles.
- The scorer merges duplicate reports of a round and checks the last 730 days of deals. It compares products, stages, use cases, and customer types. Each additional deal carries half the weight of the preceding one, starting with the closest match.
- A documented lead gets more credit than a co-lead. If you explicitly want a lead, that bonus doubles. A possible competitor investment or ambiguous identity goes to review.

Scores rank the evidence found in one search. Public disclosures vary by market and may omit a fund’s current mandate, check size, or capital available. The skill does not contact investors. Use a public-safe description and leave confidential details out of public issues.

## Reproduce a run

The assistant creates the files. To inspect a saved run, execute these commands from the skill directory with the paths to that run’s inputs.

```sh
python3 -B scripts/web_match.py /path/to/project.json
python3 -B scripts/web_match.py /path/to/project.json /path/to/articles.jsonl > result.json
```

The first command prints search queries. The second scores the saved evidence offline. In `project.json`, `language` sets the report language (`en` or `zh-CN`), `market` selects the target region, and `terms` contains public search phrases in the market’s language. See the [input and scoring guide](references/web.md) for bilingual labels, funding stages, and evidence rules.

<details>
<summary>Offline examples, compatibility, and tests</summary>

For a curated `history` file, try `python3 -B scripts/match.py assets/verified.en.json`. The legacy `rounds` interface remains available through `python3 -B scripts/match.py assets/demo.json` and uses its original scoring rules. Both fixtures are fictional. Keep any authorized internal checks outside the skill folder and omit `--internal` for public results.

```sh
python3 -B test_language.py
python3 -B test_web_match.py
python3 -B test_ranking.py
python3 -B test_pipeline.py
```

</details>

[MIT License](LICENSE) · Maintained by [Healstar Capital](https://capital.healstar.online/)
