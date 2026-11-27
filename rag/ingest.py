"""Validate an uploaded PDF and extract its text page by page.

Raises NotAPDFError when the file is not a PDF and NoTextError when it has no extractable
text (a scanned, image-only PDF), so the interface can show a clear message. No OCR: the
statement only asks to detect image-only PDFs and tell the user.
Splitting into chunks lives in chunker.py.
Contract: load_pdf(source) -> [{"page": 1, "text": "..."}, ...], pages numbered from 1;
          load_toc(source) -> ["Features", "Pinout", ...], or None if the PDF has no outline.
"""

import pymupdf

from rag.errors import NoTextError, NotAPDFError


def load_pdf(source):
    """Return the text of every page as [{"page": 1, "text": "..."}, ...], numbered from 1.

    `source` is a file path (experiments, command line) or the PDF bytes (Streamlit upload).
    Pages without text are kept with an empty string, so list position i is always page i + 1.
    """

    try:
        # Streamlit gives the uploaded file as bytes, not as a path on disk.
        if isinstance(source, bytes):
            doc = pymupdf.open(stream=source)
        else:
            doc = pymupdf.open(source)
    except Exception:
        raise NotAPDFError("The file is not a valid PDF.")

    # check if the file opened is a PDF (and not a Word doc, etc.)
    if not doc.is_pdf:
        raise NotAPDFError("The file is not a valid PDF.")



    pages = []
    for i, page in enumerate(doc):
        pages.append({"page": i + 1, "text": page.get_text()})

    
    texts = []
    for page in pages:
        texts.append(page["text"])


    full_text = "".join(texts).strip()
    if not full_text:
        raise NoTextError("The PDF has no extractable text. It may be a scanned, image-only PDF.")


    doc.close()

    return pages



def load_toc(source):
    """Return the titles of the PDF's table of contents, or None if it has none.

    Many PDFs carry an outline (the bookmarks in the viewer's side bar). summarizer.py uses
    it to write the welcome message in one call, instead of summarising the whole text.
    """

    try:
        if isinstance(source, bytes):
            doc = pymupdf.open(stream=source)
        else:
            doc = pymupdf.open(source)
    except Exception:
        raise NotAPDFError("The file is not a valid PDF.")


    # Get the table of contents
    toc = doc.get_toc()
    doc.close()

    titles = []
    for entry in toc:
        level = entry[0]
        title = entry[1]

        # Only the main sections
        if level <= 2:
            titles.append(title)

    if len(titles) == 0:
        return None

    return titles