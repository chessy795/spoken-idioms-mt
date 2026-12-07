---
title: "Do machine translators take idioms literally? The most-heard spoken idioms in Chinese, Japanese, Korean and English, with a glossary test"
author: "Peter Pang, Independent Researcher, Hong Kong, ORCID 0009-0006-5503-0604"
date: "Preprint v1.1, December 2026, not peer reviewed. Correspondence through the ORCID profile above."
---

# Abstract

Idiom translation is usually tested on idioms sampled from dictionaries or written corpora. We test it on the idioms people most often say. We took the most-heard idioms in Mandarin Chinese, Japanese, Korean and English from YouTube speech-frequency norms, 70 per language. Each appears in a real manually captioned YouTube line (YODAS), giving 280 items.

We translated each line (zh/ja/ko→en, en→zh) with DeepL, with and without caption context and with a glossary of dictionary meanings, with Google Cloud Translation (NMT), with Claude Haiku 5.5 and with three small local translation models.

There are no reference translations. Two judges from different model families (Claude Haiku 5.5 and Gemini 4 Hydrogen), both pre-audited on minimal pairs, labelled every output for literalness and meaning loss. Claude Opus 5.5 adjudicated their disagreements.

Literal-and-wrong translations were rare, at 0 to 7 of 223 figurative uses per system. Meaning loss ranged from 3 of 223 (DeepL) to 29 of 223 (a 2B local model). Two local models lost meaning significantly more often than DeepL after Holm correction, and the 2B model lost more than its 8B sibling.

A DeepL glossary built automatically from dictionary entries repaired 3 of DeepL's 4 meaning errors but broke 12 correct translations (exact McNemar p ≈ 0.04–0.06). Without the four entries a mechanical check flags (domain tags, placeholders) it is 3 vs 10 (p = 0.09). The breakage came from definition-style entries pasted verbatim and from wrong-sense entries. The glossary also fired on literal uses of the same words.

We release item IDs, code, labels and numbers, but no caption text.

# 1. Introduction

Machine translation (MT) of idioms is a known weak point. Systems often render an idiom's component words in place of its meaning (Baziotis et al., 2023; Liu et al., 2023), and large language models (LLMs) do this even when they understand the idiom (Sun et al., 2026). Prior work has compared commercial MT engines with LLMs on idioms (Tang et al., 2024; Hidalgo-Ternero & Briva-Iglesias, 2026), shown that idioms are harder for systems that have seen them less (Liu et al., 2023) and that even the best systems err often (Yang et al., 2025), and injected idiom meanings into LLM prompts (Li et al., 2024).

Two practical questions remain open.
- **Which idioms should a benchmark use?** Existing sets sample idioms from dictionaries, written corpora or film subtitles. A viewer of online video meets the idioms people say most often.
- **Do glossaries help?** Commercial MT engines offer glossary APIs, and a user who knows an idiom's meaning can supply it. Glossary APIs have been studied on domain terminology (Scansani & Dugast, 2021), but not on idioms.

This paper makes the following claim and no wider one. To our knowledge, it is the first cross-lingual evaluation of commercial MT systems and an LLM on idioms selected by empirical spoken frequency (YouTube speech norms). It is also the first test of whether a commercial MT glossary API repairs literal idiom-translation errors in context.

We do not claim to be first to do any of the following.
- compare DeepL, Google and LLMs on idioms
- show frequency effects
- separate literal rendering from meaning loss
- inject idiom meanings into a translator.

The research questions are these.
- **RQ1.** How often do current systems translate the most-heard spoken idioms literally and lose their meaning?
- **RQ2.** Does a commercial MT glossary of idiom meanings repair these errors, and what does it do to correct translations and to literal uses of the same words?
- **RQ3.** Do small local translation models lose idiom meanings more often than commercial systems on the same items?

# 2. Related work

**Idiom MT benchmarks.**
- **Liu et al. (2023)** compiled about 4,000 natural sentences with idioms in French, Finnish and Japanese. They described a tipping point in how often transformer MT models must see an idiom before defaulting to its idiomatic translation, and improved idiom accuracy with loss upweighting and retrieval.
- **Tang et al. (2024)** evaluated GPT-4 on East Asian idioms. They found prompting strategies that outperform the Google and DeepL engines on automatic faithfulness and creativity scores.
- **Yang et al. (2025)** annotated 900 Chinese→English translation pairs from nine systems across four written and online domains. The best system, GPT-4, erred on 28% of cases, and standard MT metrics correlated poorly with human idiom ratings.
- **Hidalgo-Ternero and Briva-Iglesias (2026)** compared ChatGPT, DeepL and Google Translate on multiword expressions with human evaluation.

None of these selects idioms by spoken frequency.

**Literal versus meaning.** Baziotis et al. (2023) proposed an automatic measure of literal translation errors that needs no human involvement. Sun et al. (2026) separate a Literal flag from a Meaning flag and define the Literal Translation Error (LTE) as Literal = 1 and Meaning = 0. We adopt the LTE definition.

**Meaning injection and glossaries.** Li et al. (2024) built IdiomKB, a multilingual idiom knowledge base, and showed that retrieving figurative meanings helps smaller models translate idioms. Scansani and Dugast (2021) examined the glossary functionality of commercial MT for a language service provider, on terminology. Glossary APIs have not been tested on idioms, where the same string can be idiomatic or literal.

**Judges.** LLM judges are now common for idiom MT. However, Marmonier et al. (2026) find that most quality-estimation metrics and LLM judges show a literality bias, rating literal renderings of idioms above idiomatic ones. This motivates our pre-audit on minimal pairs, two judge families, adjudication and a deterministic check.

# 3. Data

## 3.1 Idiom inventories

Idioms and their meanings come from open dictionaries.

| language | idiom types | source | inventory size |
|---|---|---|---|
| Chinese | 成语 chengyu, 惯用语 | CC-CEDICT, Wiktionary | 10,707 |
| Japanese | 四字熟語 yojijukugo, 慣用句 kan'yōku | JMdict | 2,843 |
| Korean | 사자성어 sajaseongeo, linked through hanja to Chinese chengyu | LiF-Lee idioms list | 548 |
| English | idioms | Wiktionary (via Kaikki); Chinese meanings from ECDICT | 4,400 |

## 3.2 Spoken frequency and selection

Spoken frequency comes from the Listed but Unspoken norms (Pang, 2026). They count the YouTube videos with manual captions in which an expression occurs. Of the inventory, 2,837 zh, 882 ja, 130 ko and 2,191 en idioms occur at least once.

We kept idioms with an English meaning gloss and at least two "image words" (one for Japanese 慣用句). An image word is an English word from the idiom's literal component senses that does not occur in its meaning gloss, and for English idioms the image words must not overlap the gloss at all. This filter keeps idioms whose literal rendering is detectable. Among the remaining idioms we took the 70 most-heard per language, ranked by videos with a hit, with ties broken by a fixed hash (seed `idioms_mt_pilot_v1`). We kept one occurrence per idiom and at most one item per video.

The median number of videos per selected idiom is zh 18, ja 17, ko 16 and en 810. The selection is "the most-heard among detectably literal idioms", which is narrower than the most-heard idioms overall.

## 3.3 Contexts

Each item is one line from the YODAS manual-caption subsets `zh000`, `ja000`, `ko000` and `en000` (Li et al., 2023; CC BY 3.0). The item also carries the two preceding lines and one following line from the same video. Auto-caption subsets are excluded. We release utterance IDs only.

# 4. Systems

All systems translated the same 280 lines on 2026-12-07, from zh/ja/ko into English and from English into Simplified Chinese.

| system | access | context | notes |
|---|---|---|---|
| DeepL Classic / Next-gen | DeepL API Free, `model_type` `latency_optimized` / `quality_optimized` | 2 lines before, 1 after, in `context` | |
| DeepL Classic / Next-gen, line only | same, no `context` | none | context control |
| DeepL Classic / Next-gen + glossary | same, plus one multilingual glossary | as above | 256 entries |
| Google NMT | Cloud Translation v2, `model=nmt` | none | v3 (LLM, glossary) requires OAuth |
| Claude Haiku 5.5 | `claude-haiku-5-5` | as above | also a judge |
| hy-mt2-7b, plamo-8b, plamo-2b | Q4_K_M GGUF, llama.cpp (Vulkan) | none | prompts as in a companion small-model benchmark |

**Glossary.** It maps the idiom's surface form in the line to a short meaning. For zh/ja/ko→en the meaning is the first figurative segment of the English gloss, with part-of-speech tags, "lit." segments and "synonym of" pointers removed (16 of 280 targets changed by this cleaning). For en→zh it is the ECDICT Chinese gloss. That gives 70 entries each for zh, ja and ko→en and 46 for en→zh. The free DeepL plan allows one glossary, so we used one multilingual glossary with four dictionaries.

DeepL Classic and Next-gen produced string-identical outputs for 235 of 280 items (244 with the glossary). We treat them as one system and report Classic, with Next-gen as a sensitivity.

# 5. Evaluation

The captions are monolingual, so there are no reference translations, and all metrics are reference-free.

**Labels.** A judge sees the idiom, its dictionary meaning, the caption line with context, and all outputs of one batch under shuffled anonymous letters. It labels three things.
- the idiom's **use** in this line, as figurative, literal or not an idiom
- whether a word-for-word rendering would be understood (**transparent**)
- for each output, **L** (rendered word-for-word) and **M** (the meaning in this line is conveyed).

The literal translation error is LTE = L ∧ ¬M (Sun et al., 2026). Literal and not-idiom uses form a control set for the glossary.

**Judges.** We used Claude Haiku 5.5 and Gemini 4 Hydrogen (`gemini-4-hydrogen-high`, run as an Antigravity agent). For Gemini we checked each run log, which showed that it was the named model, that it never opened the system key or the other judge's labels, and that it wrote its labels by hand. Haiku ran as a Claude Code subagent with the same brief. Its log was not audited this way, and its first brief did not forbid opening other files. Outputs were judged in three batches with separate blinded keys.
1. the five DeepL and Haiku systems
2. Google NMT and the three local models
3. DeepL line only.

Before the main task, both judges were pre-audited on 80 minimal pairs (10 idioms per language), each contrasting a meaning rendering (L = 0, M = 1) with an image-word rendering (L = 1, M = 0). Haiku labelled both correctly on 88.7% of pairs, and Gemini on 97.5%. The minimal-pair file also contains the expected labels. Gemini's brief forbade reading them. Haiku's pre-audit was not blind to that field.

**Adjudication.** Where the judges disagreed on L or M, a fresh Claude Opus 5.5 instance (`claude-opus-5-5`) decided. It saw the case without the system key, the judges' labels or our hypotheses. Forty agreed cases per batch were mixed in as controls, and Opus matched the agreed labels on L and M in 39/40 and 40/40 (batch 1), 39/40 and 39/40 (batch 2), and 40/40 and 39/40 (batch 3).

Opus gave meaning one of three values, which were kept, kept but broken insertion (the right sense pasted in as a definition that breaks the sentence), or lost. Our main "meaning lost" count treats broken insertion as kept (lenient). A strict count that treats it as lost is exploratory, because only adjudicated strings were coded this way.

**Use labels.** The final use label is the judges' shared label, or Opus's where they differed. This gives 223 figurative, 19 literal and 25 not-idiom uses. Thirteen items without an adjudicated use are dropped.

**Deterministic check.** In the style of LitTER (Baziotis et al., 2023), an output is flagged as literal when it contains at least two of the idiom's image words (all of them if there are fewer), or their CC-CEDICT equivalents for Chinese output. It agrees poorly with the judges on which outputs are literal (kappa 0.12–0.55), so we use it only as a check.

**Statistics.**
- Rates carry Wilson 95% intervals (Wilson, 1927).
- Paired system comparisons use the exact two-sided McNemar test on discordant items (McNemar, 1947), with Holm correction within the family of system comparisons.
- Agreement is reported as raw agreement, Cohen's kappa and Gwet's AC1 (Gwet, 2008), because the error classes are rare.
- Each idiom appears once, so item rates are idiom macro-averages.

# 6. Results

## 6.1 Judge reliability

**Table 1.** Agreement between Haiku and Gemini, by batch.

| batch | labels | L raw / kappa / AC1 | M raw / kappa / AC1 | same use label |
|---|---|---|---|---|
| 1: DeepL ×4, Haiku | 1,400 | 0.94 / 0.50 / 0.93 | 0.92 / 0.34 / 0.91 | 259 / 280 |
| 2: Google, 3 local models | 1,120 | 0.84 / 0.24 / 0.79 | 0.94 / 0.58 / 0.93 | 263 / 280 |
| 3: DeepL line only | 560 | 0.87 / 0.17 / 0.84 | 0.98 / 0.26 / 0.98 | 239 / 280 |

Raw agreement is high, but kappa is low because literal renderings and meaning loss are rare. Disagreements, which go to adjudication, were 81, 234 and 47 unique strings.

The judges differed most on transparency, since Haiku called 65% of idioms transparent and Gemini 36%. We report an "opaque" subset that both judges call non-transparent (n = 79) and do not adjudicate transparency.

Two further consistency checks were run.
- **Retest.** When Haiku re-judged 56 items, it repeated its L label 88.7% of the time and its M label 96.4%.
- **Across batches.** Identical strings for the same item, judged in different batches, received the same final label in 53 of 55 cases.

## 6.2 Literal errors and meaning loss (RQ1, RQ3)

**Table 2.** Adjudicated labels on 223 figurative uses, with Wilson 95% intervals. Systems marked "line" saw the caption line only.

| system | LTE, opaque (n = 79) | LTE, all | meaning lost |
|---|---|---|---|
| DeepL Classic, line | 0 [0, 4.6%] | 0 [0, 1.7%] | 3 [0.5, 3.9%] |
| DeepL Classic, context | 0 [0, 4.6%] | 1 [0.1, 2.5%] | 4 [0.7, 4.5%] |
| DeepL Next-gen, line / context | 0 / 0 | 0 / 1 | 4 / 4 |
| Claude Haiku 5.5, context | 1 [0.2, 6.8%] | 1 | 5 [1.0, 5.1%] |
| Google NMT, line | 2 [0.7, 8.8%] | 2 | 7 [1.5, 6.3%] |
| hy-mt2-7b, line | 1 | 3 | 11 [2.8, 8.6%] |
| plamo-8b, line | 2 | 2 | 14 [3.8, 10.3%] |
| plamo-2b, line | 4 [2.0, 12.3%] | 7 | 29 [9.2, 18.1%] |

**RQ1. Literal-and-wrong translations of the most-heard idioms are rare.** No system exceeds 7 of 223, and DeepL has none on the opaque subset. Where meaning is lost, it is usually through mistranslation and seldom through word-for-word rendering.

**No detectable effect of context for DeepL.** With and without the caption context, DeepL loses 4 and 3 meanings, on different items (discordant 4 vs 3, p = 1.0). We compare the line-only systems with DeepL line only.

**Table 3.** Meaning loss for RQ3, compared pairwise on the same items. Holm correction over a family of six comparisons (these five plus DeepL with vs without context).

| comparison | discordant items | p | Holm p |
|---|---|---|---|
| Google NMT vs DeepL | 6 vs 2 | 0.29 | 0.58 |
| hy-mt2-7b vs DeepL | 9 vs 1 | 0.02 | 0.06 |
| plamo-8b vs DeepL | 13 vs 2 | 0.007 | 0.03 |
| plamo-2b vs DeepL | 27 vs 1 | < 0.001 | < 0.001 |
| plamo-2b vs plamo-8b | 21 vs 6 | 0.006 | 0.03 |

"DeepL" in this table is DeepL Classic, line only.

**RQ3. Two of three small local models lose idiom meanings more often, and size matters within a family.** The ranking is the same under each judge alone. Haiku counts DeepL line only 0, Google 6, hy-mt2-7b 7, plamo-8b 16 and plamo-2b 19 lost meanings. Gemini counts 4, 15, 20, 24 and 40.

## 6.3 Glossary repair (RQ2)

**Table 4.** DeepL Classic with versus without the glossary, paired on the same items.

| population | n | repaired | broken | exact McNemar p |
|---|---|---|---|---|
| figurative uses | 223 | 3 | 12 | 0.035 |
| figurative, broken insertion counted as lost (exploratory) | 223 | 3 | 26 | < 0.001 |
| literal uses | 19 | 0 | 3 | 0.25 |
| literal, broken insertion counted as lost (exploratory) | 19 | 0 | 6 | 0.03 |
| not-idiom matches | 13ᵃ | 0 | 2 | 0.50 |

15 of the 223 figurative items have no glossary entry (the en→zh dictionary lacked a Chinese gloss), so for them the glossary could not fire, and 14 of the 15 outputs are identical to the base.

ᵃ 12 of the 25 not-idiom items lack a label for one of the two outputs. Judge disagreements on items that neither judge called figurative or literal were not adjudicated.

**There was little to repair.** Without the glossary, DeepL lost the meaning of 4 figurative uses, and the glossary repaired 3 of them.

**It broke more than it fixed.** It turned 12 correct translations into wrong ones. Next-gen gives 3 vs 11 (p = 0.057). The two DeepL models share most outputs, so this is one test, not a replication, and we read it as p ≈ 0.04–0.06.

**The direction holds across raters, and significance does not.** Haiku alone finds 6 repaired vs 10 broken (not significant), Gemini alone 6 vs 21 (p = 0.006), and adjudication 3 vs 12. The adjudicator shares a model family with Haiku.

**DeepL followed the glossary.** In a check that needs no judge, the glossary target appears verbatim in 139 of 256 outputs with an entry, against 17 without the glossary.

The breakage has two sources.
- **Definition-style English targets** (an infinitive "to …", four or more words, or placeholders such as "one's"). These usually kept the meaning, but as a pasted definition that broke the sentence, in 13 of 123 under the strict count and 4 of 123 under the lenient count. Short English targets broke 1 of 47 (5 under the strict count).
- **Wrong-sense dictionary entries.** In English→Chinese, 7 of 38 figurative uses lost their meaning with the glossary, and at least 3 of those entries carry a wrong sense in the source dictionary. Examples are "nowhere near" → 离...很近 ("very close to"), "comfort zone" → a medical term, and "let alone" → 不管 ("regardless").

**The result depends on entry quality.** Excluding the four entries flagged mechanically (blind to outcome) leaves 3 repaired vs 10 broken (p = 0.09). Also excluding the entries read as wrong-sense leaves 3 vs 9 (p = 0.15), but those were found by reading broken items, so this second figure is biased toward fewer breaks. The flags were as follows.
- three carry a domain tag such as [医] or [计]
- one has a '...' placeholder
- three were read as wrong-sense.

These sets overlap, and the audit is in `glossary_entry_audit.json`. The direction stays, but significance does not. The finding is about a glossary built automatically from the first dictionary sense, not about curated glossaries.

**The glossary also fires on literal uses.** DeepL glossaries match strings, not senses. On 15 literal uses with an entry (Haiku's use labels), the glossary meaning newly appeared in 10. Under the strict count it broke 6 of 19 literal uses (p = 0.03), and 3 under the lenient count (p = 0.25).

# 7. Discussion

**The most-heard idioms are a low-error zone.** Liu et al. (2023) show that models need enough exposure to an idiom before they translate it idiomatically, and our items are the most exposed kind. Yang et al. (2025) found high error rates in written Chinese text. For DeepL, Haiku and Google NMT, word-for-word errors on the idioms people actually say are rare, and so is meaning loss.

**Small models are where the risk is.** Local translation models are attractive for on-device subtitle translation. On these idioms, two of them lost the meaning roughly five to ten times as often as DeepL, and model size mattered within one family. For caption-translation tools aimed at learners, idiom handling is a concrete failure point to test before deployment.

**Glossaries need sense, not strings.** A user who builds a glossary from an idiom dictionary gains little, because the engine already handles most of these idioms. The user risks three things.
- the definition is inserted verbatim and may not fit the sentence
- a dictionary entry with the wrong sense is applied faithfully
- the entry fires even where the words are meant literally.

Glossaries of short target-language equivalents, curated for sense, are the obvious next test.

# 8. Limitations

1. **Only the most-heard idioms.** The selection is 70 idioms per language among detectably literal ones, with one context each. Rare idioms, where errors are known to rise, are out of scope, and a mid-frequency stratum is planned.
2. **No references and no human ratings.** All labels come from models, namely two judge families pre-audited on minimal pairs, adjudication by a third model, and a weak deterministic check. Agreement on transparency is low.
3. **Shared model family.** Claude Haiku 5.5 is both a system and a judge, and the adjudicator (Claude Opus 5.5) is from the same family. The Gemini-only counts point the same way for every main comparison.
4. **Batches.** Systems were judged in three batches. Identical strings received the same final label across batches in 53 of 55 cases, but batch effects cannot be fully excluded.
5. **Shared dictionary meanings.** The judges were shown the same dictionary meaning the glossary was built from, including the flawed entries. A judge could accept a glossary rendering because it matches a wrong dictionary meaning.
6. **Multiple comparisons.** Holm correction is applied within the system comparisons (Table 3), but not across the glossary tests.
7. **DeepL run-to-run variation.** Rebuilding the glossary changed about 10% of glossary outputs on items whose entry was unchanged.
8. **Glossary design.** We tested one glossary built from dictionary entries, on one engine. The Google glossary API (v3) and the Google Translation LLM were not tested, because they require OAuth credentials.
9. **Languages.** We cover four of the twelve languages in the speech norms.

# 9. Conclusion

On the idioms people say most, DeepL, Google NMT and Claude Haiku 5.5 rarely translate word-for-word and lose the meaning. Two of three small local translation models lose idiom meanings significantly more often, and size matters within a family.

A commercial MT glossary built automatically from dictionary entries is not a fix. It repairs the few errors that exist but tends to break more correct translations, by pasting definitions verbatim, applying wrong-sense entries, and firing on literal uses.

# Data and code availability

**Released.**
- item IDs (YODAS utterance IDs and context ranges)
- idiom metadata (dictionary strings only)
- glossary entries
- code, namely `build_pilot.py`, `translate_*.py`, `judge_prep.py`, `batch_prep.py`, `aggregate.py`, `adjudicate.py`, `analysis_extra.py` and `run_all.py`, which rebuilds every number from the saved labels
- labels and numbers in `results.json`, `results_final.json`, `results_extra.json`.

Caption text and raw system outputs are not redistributed. They can be rebuilt from the YODAS IDs and the scripts. The release is at https://github.com/chessy795/spoken-idioms-mt, archived at https://doi.org/10.5281/zenodo.24925490.

**Dictionary resources.**
- CC-CEDICT (CC BY-SA 4.0)
- JMdict (EDRDG licence, CC BY-SA 4.0)
- English Wiktionary via Kaikki (CC BY-SA 4.0)
- Open English WordNet (CC BY 4.0), for some English glosses
- ECDICT (MIT)
- the LiF-Lee Korean idioms list (MIT).

# AI-use statement

This study evaluates AI systems and uses AI systems as instruments:
- **Judges:** Claude Haiku 5.5 and Gemini 4 Hydrogen labelled the translations, and Claude Opus 5.5 adjudicated their disagreements.
- **Translator:** Claude Haiku 5.5 is also one of the systems evaluated.
- **Research assistance:** Claude Opus 5.5 (Claude Code) helped write the pipeline code, run the analyses and draft this manuscript, under the author's direction.

The author designed the study, chose the systems, and is responsible for all claims. No human annotators were used.

# References

Baziotis, C., Mathur, P., & Hasler, E. (2023). Automatic evaluation and analysis of idioms in neural machine translation. In *Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics* (pp. 3682–3700). https://doi.org/10.18653/v1/2023.eacl-main.267

Gwet, K. L. (2008). Computing inter-rater reliability and its variance in the presence of high agreement. *British Journal of Mathematical and Statistical Psychology*, 61(1), 29–48. https://doi.org/10.1348/000711006X126600

Hidalgo-Ternero, C. M., & Briva-Iglesias, V. (2026). ChatGPT vs. DeepL vs. Google Translate: A human evaluation of multiword expressions' machine translation quality. *MonTI: Monografías de Traducción e Interpretación*, 18. https://doi.org/10.6035/MonTI.2026.18.04

Li, S., Chen, J., Yuan, S., Wu, X., Yang, H., Tao, S., & Xiao, Y. (2024). Translate meanings, not just words: IdiomKB's role in optimizing idiomatic translation with language models. In *Proceedings of the AAAI Conference on Artificial Intelligence*, 38(17), 18554–18563. https://doi.org/10.1609/aaai.v38i17.29817

Li, X., Takamichi, S., Saeki, T., Chen, W., Shiota, S., & Watanabe, S. (2023). YODAS: YouTube-oriented dataset for audio and speech. In *2023 IEEE Automatic Speech Recognition and Understanding Workshop (ASRU)* (pp. 1–8). https://doi.org/10.1109/ASRU57964.2023.10389689

Liu, E., Chaudhary, A., & Neubig, G. (2023). Crossing the threshold: Idiomatic machine translation through retrieval augmentation and loss weighting. In *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing* (pp. 15095–15111). https://doi.org/10.18653/v1/2023.emnlp-main.933

Marmonier, M., Sagot, B., & Bawden, R. (2026). The lay of the land in idiom-translation quality estimation. arXiv:2610.35261. https://arxiv.org/abs/2610.35261

McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157. https://doi.org/10.1007/BF02295996

Pang, P. (2026). *Listed but Unspoken: Spoken frequency norms for 133,302 dictionary phrases in twelve languages (data and code)* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24886482

Scansani, R., & Dugast, L. (2021). Glossary functionality in commercial machine translation: Does it help? A first step to identify best practices for a language service provider. In *Proceedings of Machine Translation Summit XVIII: Users and Providers Track* (pp. 78–88). https://aclanthology.org/2021.mtsummit-up.8/

Sun, Y., Zhan, R., Chao, Y., Ma, J., Wang, S., Chao, L. S., & Wong, D. F. (2026). Idioms understood, yet translated literally: Diagnosing literal translation bias in multilingual LLMs. In *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing* (pp. 59506–59529). https://aclanthology.org/2026.emnlp-main.2619/

Tang, K., Song, P., Qin, Y., & Yan, X. (2024). Creative and context-aware translation of East Asian idioms with GPT-4. In *Findings of the Association for Computational Linguistics: EMNLP 2024* (pp. 9285–9305). https://doi.org/10.18653/v1/2024.findings-emnlp.544

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212. https://doi.org/10.1080/01621459.1927.10502953

Yang, C., Dou, Y., Heineman, D., Wu, X., & Xu, W. (2025). Evaluating LLMs on Chinese idiom translation. In *Conference on Language Modeling (COLM 2025)*. https://arxiv.org/abs/2508.10421
