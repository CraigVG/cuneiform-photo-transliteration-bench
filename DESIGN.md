# Evaluation design

The primary task reads a physical object's photographs into ordered lines of ATF. A second task sends the reading to a fixed text search and asks where an independently labelled partner ranks.

## Sampling and editions

The main track requires a dated or attributed published ATF edition and an eligible museum photograph. Tier A draws on the Yale SAT 2 Ur III administrative volume. Tier B contains Old Babylonian letters and legal documents. Tier C requires a literary or lexical edition, explicit damage in the text, and evidence of physical fragmentation from the catalogue, an edition's account of missing lines, or visual inspection of a broken edge cutting through the writing. The item provenance records that evidence. Enclosed tablets and seal legends can carry additional texts. Scoring covers the numbered main-face lines retained by the parser.

The Hittite extension uses TLHdig editions published as AO XML. Its renderer preserves reported readings, determinatives and damage brackets. Combined lines on joined pieces are excluded when the edition cannot assign them to one component. These converted labels have a separate track. The core also includes an ORACC edition reconstructed from the archived original grapheme strings produced from its ATF. The core falls short of the requested fragment count. The available administrative or unidentified fragments cannot fill that stratum.

Candidates are ordered by a fixed hash of their catalogue ID. The first qualifying 100 are retained when available. The Ur III source pool uses the first 10,000 records of a broader CDLI catalogue query and an exact volume filter. This is a convenience sample. The development split takes approximately one fifth of each tier. Known composite IDs, repeated physical IDs, and identical reference text are grouped within the core. Across tracks the verifier also checks that a photographed tablet and any identical JPEG stay in one split. Some tablets and editions are already public. Museum captions can identify an object to an agent with catalogue access. Use image-only inputs and disable external search to interpret scores as reading performance.

Yale's institutional manifests must confirm the exact Peabody catalogue number, explicitly grant CC0 or CC BY, and identify the selected view as a photograph. The staged inputs come from IIIF requests bounded to 2,048 pixels and are re-encoded without EXIF. The opposite-face task uses an isolated crop. Its source plate is registered to the historical plate by aspect ratio and whole-image colour agreement before the crop is transferred. The full museum plate is excluded from that task's inference prompt. Photograph availability is checked by decoding every input. Face visibility, sign variants and line divisions have not received independent Assyriological adjudication. [Yale collection description](https://cdli.earth/collections/6) · [CDLI data archive](https://github.com/cdli-gh/data) · [DCCLT](https://oracc.museum.upenn.edu/dcclt/) · [TLHdig release](https://doi.org/10.5281/zenodo.24373727)

## Reading metrics

The scorer first aligns signs within candidate line pairs, then selects a minimum-edit, monotone alignment of physical lines within each face. An edition with only unplaced lines accepts the concatenated faces in obverse, reverse, unplaced order. Missing reference readings incur deletions. Additional readings incur insertions. Normalize case, Unicode subscripts and common ASCII transliteration equivalents; since scorer 1.3 also accented vowels as homophone indices (ú = u2, ù = u3), superscript determinatives as braces (ᵈutu = {d}utu) and the ⸢⸣, ⌈⌉ and ˹˺ half brackets. Preserve numeral units, homophone indices and compound signs. The endpoint is agreement with an edition's chosen reading. Several legitimate readings of the same cuneiform sign can differ.

| Reported field | Interpretation |
| --- | --- |
| Sign accuracy | Exact matches divided by unmasked alignment columns, including insertions and deletions. |
| Line SER | Micro-average sign edits divided by readable reference signs after line alignment. Includes spurious lines and can exceed one. Mean line SER separately averages each nonempty reference line's edit rate. |
| Numeral accuracy | Exact count-and-unit matches divided by readable reference numerals, including explicit bare counts. Unknown counts and fully supplied signs have no numeral denominator. |
| Damage | A single reference x covers at most one predicted sign. A bracketed restoration, supplied span or ellipsis can absorb any number within that line. Partial restorations mask the affected sign. Predictions in the masked span earn no reading credit. |
| Abstention credit | An explicit x or lacuna on an aligned damaged slot earns one hit per reference slot. Precision divides hits by all explicit abstentions. Recall divides hits by damage slots. Silence earns zero hits. |
| Searchable lines | The fraction of readable reference lines whose aligned prediction shares an adjacent pair, including a nonnumeral, found in at most five tablets in that track's frozen reference corpus. A pair cannot cross a gap. |
| Cost and latency | Provider-reported USD and elapsed wall-clock seconds divided by selected tablets. Record unavailable values as blank. Local detector costs are unspecified. |

Metrics with zero denominator are undefined. Directory scoring counts omitted tablets as empty predictions. Historical invalid or empty responses stay in their attempted cohort. Raw counts, status and per-tablet breakdowns accompany each score.

## Retrieval

The gallery has fixed text representations. Within-line sign unigrams and adjacent sign pairs are weighted by log term frequency and inverse document frequency. Sign pairs have weight two. Ranking uses cosine similarity, with query length constant for each ranking. No-overlap readings miss at every cutoff. Positive ties take the least favourable rank. Recall@k is the mean fraction of labelled partners found per query. Hit@k measures whether any partner was found. Compare both to another tablet's reading, keeping the gallery and target labels fixed. The oracle uses the published query reading and tests the text search independently of vision.

| Track | Query, target and control |
| --- | --- |
| split | An isolated obverse photograph queries a gallery of published reverse readings. Each target is the same tablet's opposite face. Cyclically swap queries among disjoint target sets for the control. This tests complementary text, without simulating the geometry of broken clay. |
| witness | A photographed manuscript queries independently identified physical witnesses that an editor maps to at least two of the same numbered composition lines. The evidence records the work and line numbers. Controls swap the two query manuscripts. Multiple copies of one passage count as multiple relevant targets. |
| join | A photograph of VBoT 134 queries VBoT 126. TLHdig marks a direct join and assigns individual lines to the two components. Only exclusively assigned lines enter either side. The gallery includes other Hittite editions. A different pictured Hittite fragment supplies the control. |

The documented-join cohort is a feasibility case. The correct scholarly reading ranks the partner 75th of 99. On both overlapping-manuscript queries, an independently attested witness ranks first. These endpoints measure different uses of a reading. The physical-join case needs additional independently labelled pairs and a stronger retrieval method before it can support a model ranking. [TLHdig](https://doi.org/10.5281/zenodo.24373727) · [CDLI edition of Inanna's Descent](https://cdli.earth/P293336) · [CDLI proverb witness](https://cdli.earth/P309728)
