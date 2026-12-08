# Data rights and attribution

The MIT license covers newly authored software, not the source editions, catalog metadata, or photographs. This benchmark is offered for academic research. The component terms still apply.

## Reference editions

* **CDLI:** [Terms of use](https://cdli.earth/terms-of-use), checked 2026-12-08, expressly permit copying, aggregation and reuse of textual data in fair academic practice with attribution for substantial reuse. We therefore redistribute the parsed, attributed readings and textual retrieval galleries, under those terms only. CDLI photographs are not redistributed. Credit Cuneiform Digital Library Initiative (CDLI), https://cdli.earth, and the individual scholarly editions.
* **eBL:** Electronic Babylonian Literature (LMU Munich), [dataset](https://doi.org/10.5281/zenodo.10018951), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The extracted/parsed editions are adaptations under the same license. Noncommercial use only; distribute adaptations on the same terms and retain the edition credits.
* **DCCLT:** Digital Corpus of Cuneiform Lexical Texts, [ORACC](https://oracc.museum.upenn.edu/dcclt/), CC0 1.0. Readings reconstructed from original grapheme fragments; cite the project and edition.
* **TLHdig:** [TLHdig release](https://doi.org/10.5281/zenodo.24373727), CC BY 4.0, Gerfrid Müller, Doris Prechel, Elisabeth Rieken, Daniel Schwemer. XML editions rendered as ATF-style lines; documented-join gallery likewise derived from TLHdig. Cite the individual edition and identify the conversion.

The JSON reference files are mixed-license collections; the item-specific terms in [provenance.csv](data/provenance.csv) and [source records](data/provenance/) govern each reading. Retrieval-gallery source and edition IDs are in [gallery_provenance.csv](data/gallery_provenance.csv) and [retrieval.json](data/keys/retrieval.json). The overlapping-witness and opposite-face galleries use CDLI textual data; the documented-join gallery uses TLHdig. The gold readings are parsed/converted to physical-line arrays; editorial damage is retained. No blanket code license is granted over these files.

## Photographs

All frozen inputs are from Yale Peabody Museum institutional manifests marked [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The repository ships URLs, manifests, photographer credits, dimensions and SHA-256 digests rather than 292 MB of images. Use `scripts/hydrate.py` to reproduce the exact re-encoded JPEGs (the split track uses registered crops). Credit Yale Peabody Museum / Yale Babylonian Collection and the photographers named per item, including Klaus Wagensonner. Any other license on a source site is outside this release.

The per-item CSV records each track membership; full credit and view/crop details remain in the JSON provenance.
