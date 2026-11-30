# Eval report: qwen2.5:7b-instruct

- Mode: `live`  |  Itineraries: 15  |  Sources: 30
- Tokens: 30515  |  LLM latency total: 1801.6s

| Metric | Score | Target | Status |
|---|---|---|---|
| Extraction F1 | 0.972 | 0.85 | met |
| Extraction precision | 0.960 |  |  |
| Extraction recall | 0.984 |  |  |
| Geocode accuracy (within 500 m) | 0.868 | 0.85 | met |
| Geocode needs-review rate | 0.058 |  |  |
| Merge pairwise F1 | 0.915 | 0.85 | met |
| Merge pairwise precision | 1.000 |  |  |
| Merge pairwise recall | 0.844 |  |  |
| Schema-valid rate | 1.000 | 0.98 | met |
| First-try valid rate | 1.000 |  |  |

## Error analysis

- paris/b: extra Montmartre
- paris/b: geocode Louvre Museum -> needs_review
- kyoto/a: geocode Nishiki Market -> not_found
- kyoto/b: geocode Nishiki Market -> ok (11102.2 km off)
- kyoto/b: geocode Gion -> needs_review
- rome/b: extra Sistine Chapel
- seoul/a: geocode N Seoul Tower -> needs_review
- seoul/b: missed Changdeokgung
- seoul/b: extra Changdeokgung secret garden
- barcelona/a: geocode La Boqueria -> not_found
- barcelona/a: geocode Sagrada Familia -> needs_review
- barcelona/b: geocode Camp Nou -> ok (0.6 km off)
- london/b: extra Westminster
- london/b: geocode Big Ben -> needs_review
- singapore/a: missed Chinatown
- singapore/a: extra Chinatown food street
- singapore/a: geocode Marina Bay Sands -> not_found
- singapore/b: geocode Merlion Park -> ok (8.8 km off)
- istanbul/b: geocode Hagia Sophia -> needs_review
- bali/a: geocode Seminyak Beach -> ok (1.0 km off)
- bali/b: geocode Ubud Monkey Forest -> needs_review
- hanoi/b: geocode West Lake -> ok (1759.1 km off)
- hanoi/b: geocode Train Street -> not_found

## Run context and limitations (2026-11-29)

- Evaluated local Ollama `qwen2.5:7b-instruct` with live Nominatim. The interrupted earlier run was stopped before restarting; existing LLM and geocoder caches were reused, not cleared.
- The 1801.6s is summed LLM-call latency, not full elapsed time or a cold-run benchmark. Cached calls contribute zero latency; the token total includes replayed responses. Local Ollama has no per-token API charge; electricity and hardware costs were not measured.
- All four configured aggregate targets were met, but this does not certify individual results: Nishiki Market and West Lake were marked `ok` despite being thousands of kilometres from the gold coordinates.
- Some extraction errors need label review, not automatic prompt tuning: Montmartre, Sistine Chapel and Westminster are present in the input but absent from its gold place lists. Name matching also treats some longer names as missed/extra pairs.
- Gold coordinates are author-estimated and still need spot-checking. Geocode accuracy and merge pairwise F1 are scored on extraction-matched entries, not every expected place.
- Human Pipeline checkpoint review, a second-model comparison and a browser walkthrough remain pending. No prompts, thresholds or gold labels were changed for this run.
