# Historical event dataset

`historical_events.json` is a list of curated past disruptions. CrisisPilot searches it for precedents and uses them as evidence, so every entry needs real sources.

## One entry

```json
{
  "id": "EVT-001",
  "name": "Short name of the event",
  "start_date": "2021-03-23",
  "location": "Where it happened",
  "chokepoint": "Suez",
  "type": ["maritime", "chokepoint blockage"],
  "day0_description": "What was known in the first 24 hours, 80 to 150 words, in English.",
  "actual_outcome": {
    "duration_days": 6,
    "observed_delay_days": null,
    "rerouting": null,
    "freight_rate_change": null,
    "mitigations_taken": [],
    "secondary_effects": []
  },
  "sources": ["https://example.com/report"],
  "curated_by": "Name",
  "checked_by": null
}
```

## Rules

- `day0_description` contains only what was known on the first day. Anything learned later belongs in `actual_outcome`. Otherwise the evaluation would give the answer away.
- Use `null` when no reliable source gives a value. Do not estimate.
- `sources` needs at least one link that supports the figures.
- `checked_by` is the person who compared the entry with its sources. Entries drafted with AI must be checked by a person. Use `null` until then.

## Commands

Run these from the `backend` directory.

```powershell
.\.venv\Scripts\python.exe -m scripts.load_historical_events --check
```

```powershell
.\.venv\Scripts\python.exe -m scripts.load_historical_events
```

The first only checks the file. The second also loads it into Elasticsearch and replaces the events loaded before.
