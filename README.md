# Do machine translators take idioms literally?

Code, item identifiers, glossary and results for: Peter Pang (2026). *Do machine translators take idioms literally? The most-heard spoken idioms in Chinese, Japanese, Korean and English, with a glossary test.*

**Links**
- Preprint (Zenodo): https://doi.org/10.5281/zenodo.24925496
- Archived release (Zenodo): https://doi.org/10.5281/zenodo.24925490
- Spoken norms used for selection: [Listed but Unspoken](https://doi.org/10.5281/zenodo.24886482)
- Author: Peter Pang, Independent Researcher, Hong Kong, ORCID [0009-0006-5503-0604](https://orcid.org/0009-0006-5503-0604)

The study takes the 70 most-heard idioms in Mandarin, Japanese, Korean and English from YouTube speech norms, each in one manually captioned YouTube line (280 items), translates the lines with DeepL, Google Cloud Translation, Claude Haiku 5.5 and three small local models, and has two model families label every output for literalness and meaning loss. No human coders were used.

## Contents

- `paper/` holds the preprint (Markdown and PDF) and the citation check.
- `data/pilot_items.csv` lists the 280 items by YODAS utterance ID with their context range. It holds no caption text.
- `data/idioms_meta.jsonl` holds the idioms with their dictionary glosses and image words.
- `data/glossary_entries.json` is the DeepL glossary, and `data/glossary_entry_audit.json` is the audit of its entries.
- `results/` holds every number in the paper (`results.json`, `results_final.json`, `results_extra.json`, `results_table.csv`) and the deterministic check (`scores_det.csv`).
- `code/` holds the scripts. `run_all.py` rebuilds the numbers from the saved labels.

Caption text, raw system outputs and per-output judge labels are not redistributed, because they contain caption text. They can be rebuilt from the YODAS IDs with the scripts, which expect the inputs under `inputs/` and write working files to `private/`. The translation scripts read API keys from local files that are not part of this repository.

## Licences

Code is MIT. Data and results are CC BY-SA 4.0. Dictionary strings come from CC-CEDICT (CC BY-SA 4.0), JMdict (EDRDG licence, CC BY-SA 4.0), English Wiktionary via Kaikki (CC BY-SA 4.0), Open English WordNet (CC BY 4.0), ECDICT (MIT) and the LiF-Lee Korean idioms list (MIT). YODAS is CC BY 3.0.
