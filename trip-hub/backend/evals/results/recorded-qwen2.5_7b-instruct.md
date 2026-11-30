# Eval report: qwen2.5:7b-instruct

- Mode: `recorded`  |  Itineraries: 15  |  Sources: 30
- Tokens: 30515  |  LLM latency total: 0.0s

| Metric | Score | Target | Status |
|---|---|---|---|
| Extraction F1 | 0.972 | 0.85 | met |
| Extraction precision | 0.960 |  |  |
| Extraction recall | 0.984 |  |  |
| Geocode accuracy (within 500 m) | 0.868 | 0.85 | met |
| Geocode needs-review rate | 0.074 |  |  |
| Merge pairwise F1 | 0.915 | 0.85 | met |
| Merge pairwise precision | 1.000 |  |  |
| Merge pairwise recall | 0.844 |  |  |
| Schema-valid rate | 1.000 | 0.98 | met |
| First-try valid rate | 1.000 |  |  |

## Error analysis

- paris/b: extra Montmartre
- paris/b: geocode Louvre Museum -> needs_review
- kyoto/a: geocode Nishiki Market -> not_found
- kyoto/b: geocode Nishiki Market -> needs_review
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
- hanoi/b: geocode West Lake -> needs_review
- hanoi/b: geocode Train Street -> not_found
