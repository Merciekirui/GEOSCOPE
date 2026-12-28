# Which findings survived a second calculation?

I checked the sign of each gain, the observation counts and the dates shared by each pair. For USD/KES the hybrid beat ridge but lost to the median in every quarter of 2026. The [quarterly errors](../../data/kenya.csv) let you check both comparisons.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python -m unittest test_audit
```

The [audit methods](METHODS.md) separate rescoring from refitting. The [public guide](../../docs/REPRODUCE.md) covers the tests you can repeat without raw prices. To rebuild the full audit with authorised inputs, run `python run.py --out replay_full --sp /path/to/SP500.csv`. The expected SHA-256 is `bf73913b5dd34f084b86c4430410dca0f066621c5d7ac3f2ddbd3d309bb9f16c`. Omitting the index reuses its saved aggregate tests and skips additional delay fits.

For the separate human check, two readers need to pilot the labels and independently assess the blind items. Only then can `python src/agreement.py returns input/review_key.csv adjudication` compare the labels. No reader agreement is claimed here.
