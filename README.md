# Prep: offline exam practice (UPSC / CDS)

A minimal black desktop app for practising previous-year papers. No internet, no accounts.
Python 3.8+ with Tkinter only (Tkinter ships with the standard Windows/macOS Python installers;
on Debian/Ubuntu: `sudo apt install python3-tk`).

## Run
    python prep.py

Optional, for loading PDFs directly (one-time install): `pip install pypdf`

## Features
- **Questions**: import papers, tagged by exam, year, subject, topic.
- **Test**: subject-wise or topic-wise (or by exam/year), question count, timer, negative marking (default 1/3).
  Pool can be all / previously wrong / never attempted. Keys: A-D to answer, left/right arrows to move.
- **Mistakes**: every wrongly answered question with your own correction note and a "corrected" tick.
- **Dashboard / History**: score trend graph, accuracy by subject, weakest topics, review of any past test.

## Question format (paste into the box, or load a .txt)
    1. Question text
    (a) option
    (b) option
    (c) option
    (d) option
    Ans: B
    Exp: optional explanation

If the answer key is a separate list, paste it in the key box like `1-B 2-D 3-A ...`
Questions with no answer are stored but skipped in tests.
PDF text often needs a quick cleanup (page headers, two-column order). Paste into the box, fix, then Add.

## Data
Everything is saved in `data/prep.json` next to `prep.py` (git-ignored). Copy that file to back up or move machines.

## PDF and OCR Support

The application supports English-language question papers.

For PDFs:
- **Text-based PDFs:** Can be loaded directly using `pypdf`.
- **Scanned PDFs:** Use [OCRmyPDF](https://ocrmypdf.readthedocs.io/) to make them searchable before importing.

### Preparing scanned PDFs

Install OCRmyPDF and make sure the English Tesseract language data is available.

Run:

```bash
ocrmypdf -l eng input.pdf output.pdf
```

This creates a searchable PDF with an English text layer.

You can then load `output.pdf` into Prep.

**Limitations:**
- Currently supports English-language question papers only.
- Hindi and other languages are not supported.
- OCR results may contain recognition errors, so review and correct extracted questions before adding them.
- Multi-column layouts, mathematical notation and unusual formatting may require manual cleanup.

OCRmyPDF is an optional external dependency and is not required for text-based PDFs.

Optional, for PDF text extraction:
pip install pypdf
