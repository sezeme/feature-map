<!-- 내보내기 렌더러 분석 에이전트에게 analyze.md 뒤에 붙이는 지시문. {{…}} 는 스킬이 채운다. -->

## This run draws EXPORT RENDERER trees (not use cases)

`ExportDocumentUseCase` picks one `DocumentRenderer` by `document.layout × exportFormat` and calls `render(document, images)`. The use case tree (`export-document`) stops at "renderer.render". Here you draw what happens **inside** each renderer: one tree per renderer class (layout × format). Everything in analyze.md still applies (JSON schema, label rules, ≤15 nodes, verified branches only) except where this section says otherwise.

### Identity
- `id`: `export-<layout kebab>-<format>` — e.g. `export-safety-edu-log-pdf`, `export-customizable-xlsx`. File name = id.
- `title`: Korean form name + format, e.g. "교육일지 PDF 렌더러". Take the form name from KDoc / layout constants; keep the `FormLayout` enum value in `summary`.
- `area`: `member`. `endpoint`: `{{ENDPOINT}}` (the same endpoint as `export-document`).
- `start` node: label `<RendererClass>.render` on the first line and `<FormLayout value> × <FORMAT>` on the second. `src` = the renderer file.
- `success` node: what comes out, e.g. `PDF 바이트 · A4 n쪽`, `DOCX 바이트`, `XLSX 바이트 · 시트 1장`.

### What to draw
Data-dependent behavior — anything where different document content produces a visibly different file:
- which ir blocks / values the renderer reads, and what it draws when a value is empty or missing (blank cell, placeholder, row skipped, whole section omitted)
- blocks or rows excluded (`visible = false`, rows without signature, etc.)
- row count → how many rows fit per page, when a new page / sheet / table is added, filler rows on the last page
- approval count → how many 결재란 are drawn; signature images present or not; image format (PNG vs JPEG) handling
- title fitting (`TitleFit`, `FixedFormTitle`): shrink / wrap / truncate rules
- date parsing: parse mode (STRICT etc.) and what is drawn when the date is invalid or absent
- text handling: wrapping, overflow, glyphs missing from the font (`PdfCanvas` substitution), XML-forbidden / control characters replaced
- delegation: a renderer that only converts another renderer's output or calls a shared drawing class (`PpeLedgerDrawing`, `PpeLedgerXlsxDrawing`, PDF produced from another format) — say so and follow into the shared class
- format-specific rules that change the output: XLSX print scaling / page breaks (`XlsxPrintCalibration`), DOCX section / page-break logic, PDF page add
- failures: exceptions the renderer throws on purpose (`require`, `error`, `CustomException`). Use a `fail` node only for `CustomException(ErrorCode.XXX)` with `ids`; for other exceptions use an `end` node labelled with the exception and note that the use case turns it into `DOCUMENT_EXPORT_FAILED`.

### What NOT to draw
Coordinates, sizes, margins, fonts, colors, borders, cell styles, merge ranges, unit conversion — anything that is the same for every document.

### Consistency across the three formats of one layout
You are given all renderers of one layout. Where two formats do the same thing, use the **same node id and the same label wording** in both trees, in the same order, so that the differences between formats stand out when the cards sit side by side. State the format-specific differences in `summary`.

### Size
If one renderer needs more than 15 nodes, split by part of the form: `export-<layout>-<format>-<part>` (e.g. `-header`, `-rows`, `-approval`), with the first tree ending in `end` nodes labelled "→ <part> 트리".

In your reply add, per renderer: the rules you found that differ between formats of the same layout, and any place where a format seems to miss a rule the others have (possible inconsistency — report, do not judge).
