# iriab

Sanskrit texts transcribed to Markdown from the *Annual Report of the International Research Institute for Advanced
Buddhology at Soka University* (ARIRIAB, volumes 1–29) and *St Petersburg Sanskrit Fragments I*, for the
[MEOBTIS](https://meobtis.github.io) index of Buddhist texts in Sanskrit.

Each file holds the Sanskrit of one edition (a transliteration or edition of a manuscript, fragment or inscription, with
the editor's readings and editorial signs), and its front matter names the author of the work, the editor, and the volume and
pages (`source_edition`). Introductions, translations, notes and apparatus are not reproduced. Please cite the printed edition.

Volumes XVIII (2015) onward and the StPSF volume have a text layer and were converted from it; volumes 1–XVII are image
scans, transcribed from the page images. Transcriptions of damaged manuscripts use editorial signs (`*` virāma, `[ ]`,
`+`, `..`, `◯`), which each file's `conventions` field explains.
The transcriptions of the scanned volumes had a second and a third pass against the page images (files marked
`proofread`); the corrections are logged in `errata/<file>.tsv`. Some readings, chiefly ṃ against m and the number of `+` or `..` in
lacunae, remain hard to settle at scan quality. Serial editions are in one file per instalment (`-part-<volume>`).

See [CATALOG.md](CATALOG.md) for the list.

## Markdown layout

The files are written to be read as they stand, in the same way in every MEOBTIS source repository:

- A title, headings for chapters and sections, one paragraph per line, and one verse line per line with a blank line
  between stanzas.
- Section and verse numbers are kept. Line numbers, printed page numbers and manuscript folio numbers are left out;
  cite from the printed edition or the source.
- Words divided at a line end are joined.
- Ordinary Markdown: signs in the text that Markdown would read as markup are escaped with a backslash.

## Conversion

    python3 scripts/format_texts.py

It needs Python 3 and no other package; `scripts/readable.py` holds the rules shared by the MEOBTIS source
repositories and `scripts/layout.py` the steps shared by this script and its siblings. The script converts the files that are still in the as-printed layout (front matter `plain: true`) and
leaves the others as they are, so a second run changes nothing. Each edition has its own conventions, so each file
has its own entry in the script's `SPECS`: how its lines are joined and which line, folio and page references it
carries. A new transcription needs an entry. Manuscript lines are joined into paragraphs: a word divided by a hyphen
is made whole (the hyphen is kept where the edition uses it for compounds or sandhi), other lines are joined with a
space. Parallel readings printed line by line (Lü., Rec., SK) are given as footnotes. The script also rewrites the rows
of `CATALOG.md` from the files' front matter.

Corrections found by checking the converted files against the printed pages are kept in `data/` and applied during
the conversion: `spaces.tsv` (word spaces that the PDF text layer lost, or that a footnote number had left),
`joins.tsv` (words divided at a line end without a hyphen), `corrections.tsv` (other changes to the text) and
`front.tsv` (front matter). A row that no longer finds its place stops the script. Correct a converted text by
adding a row, then run the conversion again.

To run it again after changing a rule or a table, restore the as-printed files first, leaving out the four combined
files that were later split into one file per text:

    git checkout e5557a8 -- texts \
      ':(exclude)texts/romanized/dunhuang-abhidharma-fragments-d0201-d0871.md' \
      ':(exclude)texts/romanized/mannerheim-kasyapaparivarta-pancaparamitanirdesa-fragments.md' \
      ':(exclude)texts/romanized/otani-sanskrit-fragments-karashima.md' \
      ':(exclude)texts/romanized/st-petersburg-sanskrit-fragments-karashima-vorobyova.md'
    python3 scripts/format_texts.py

The files made by that split (`dunhuang-abhidharma-fragments-d0865-d0871`, `dunhuang-nyayanusara-fragment-d0201`, the two
`mannerheim-…-fragment` files for the Kāśyapaparivarta and the Pañcapāramitānirdeśasūtra, the four `otani-…` and the three
`st-petersburg-…` files) have no as-printed version, so the script leaves them as they are: correct them directly and
log the change in `errata/<file>.tsv`.
