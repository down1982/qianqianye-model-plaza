# Official API pricing
Edit only `official-prices.json` for manufacturer list prices. Station billing values remain in the station sources and are not derived from this file.
- `exact`: manufacturer, exact case-sensitive public model ID, modality, currency/unit, model-specific official HTTPS source and check date. Add only explicitly verified seller identifiers under aliases. Do not strip unknown prefixes/suffixes or use name similarity.
- `models` / `sources`: carried-forward official and documented base-model references. Legacy notes and sources are preserved so that a variant is not silently relabeled as exact.
- The renderer prefers an exact manufacturer match; a station-published reference remains marked as such when no exact quote is available. A missing price is shown as —, never zero or an estimated number.
- The Google examples use the Gemini Developer API Standard tier; Vertex, Batch, Flex, Priority and promotional tiers are not substituted automatically.
- Before deployment: `python assemble.py && cp index.html ../../index.html`, run `python -m unittest -q test_token_scope test_collect_aihubmix test_collect_relay_public test_collect_requesty_novita test_collect_together test_collect_deepinfra test_official_registry` then `MP_CHROMIUM=/path/to/chromium python verify.py`. The pinned build baseline is `1f8b4648ef837fb7ec086de261364ccd2b37ce93:index.html`.
