import sys

# PyMuPDF auto-imports its optional AI layout add-on (pymupdf.layout: onnxruntime + numpy) whenever it is installed.
# That costs 4-8 s at every start and CopyPro never uses it, so block it before anything imports pymupdf.
for _m in ("pymupdf.layout", "pymupdf4llm"):
    sys.modules.setdefault(_m, None)
