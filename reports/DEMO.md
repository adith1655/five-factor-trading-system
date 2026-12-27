# Demo

The video is `public/demo.mp4` (2 minutes 34 seconds, ElevenLabs narration). The script is `demo/script.json`; rebuild with `python -m demo.make_video`.

| Scene | Shows |
|---|---|
| 1 | Verdict: the system lost money on unseen data |
| 2 | The five factors |
| 3 | One day's decisions with reasons (30 June 2023, development period) |
| 4 | Risk rules |
| 5 | Test-period equity against benchmarks |
| 6 | Ablation: did each factor help |
| 7 | What was not changed, and the AI log |

For the live call: `python -m pytest -q`, then `python run.py --demo 2023-06-30`.
