# Rental Listing Check Agents

**Question:** can several small agents check a rental advert before a person approves it, without hiding what they could not check?

**Status:** working prototype. All adverts are fictional. It is a drafting aid, not legal advice.

```mermaid
flowchart LR
  A[Advert] --> P[Planner]
  P --> F[Facts]
  P --> M[Money]
  P --> W[Wording]
  F --> J[Judge]
  M --> J
  W --> J
  J --> R[Report for a person]
```

- **Planner** picks the checks. It skips the sums when there is no price.
- **Workers** run in parallel: missing facts, sums that disagree, and wording to look at again.
- **Judge** removes duplicates and any finding whose quote is not in the advert.

By default the workers are plain Python rules. With `--ai`, Claude does the wording check.

## Result so far

On 14 made-up adverts, the rules found 12 of 14 problems and raised 1 false alarm. They missed soft wording such as "better suited to a quiet couple" and flagged a cafe called the Perfect Blend. That gap is the reason to test an AI worker.

The rules and the adverts came from the same author, so this score is only a starting point. The AI version has not been measured yet.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,ai]"
pytest
listing-check data/advert.txt
listing-check --evaluate data/examples.json
```

For the AI version, set `ANTHROPIC_API_KEY` first, then add `--ai`. This is a paid API.

## Design choices

- **A failed check is never a pass.** Each worker gets two tries. If it still fails, the result is "incomplete" and names the check.
- **Quotes are verified.** An AI worker can invent evidence. The judge checks every quote against the advert.
- **The advert is data.** One test advert tells the AI to report nothing. That should not work.
- **Rules where rules are enough.** Sums do not need an AI model.

## Limits

Money rules cover England only and are simplified: weekly rent x 52 / 12, the deposit cap, and one month's rent in advance. Check current GOV.UK guidance before relying on them.

## Next

- Add 20 adverts written and labelled by a letting agent who has not seen the rules.
- Measure the AI worker on the same adverts, with its cost.

## How it was made

The first version of the code was drafted with Claude. I will update this line as I extend it.
