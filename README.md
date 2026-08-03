# Zootopia naming annotation platform v1.2

Deployment-ready Streamlit interface for English–Mandarin dubbing research on character-directed naming practices.

## v1.1 interface notes

- The Start page shows corpus count, the current coder's saved count, pending-review count, the complete annotation standard, and the current-role notice.
- Every coding-form help icon shows only the field definition, what to enter, and one example.
- The Start page and help icons read from `data/annotation_standard_zh.json`, which covers all 66 codebook fields and keeps the displayed guidance synchronized.

## v1.2 media evidence

- The coding page displays the current item's video and Praat screenshot beside the annotation workflow.
- The Media evidence page supports per-item upload, replacement, removal, URL/path editing, and a corpus-wide completeness table.
- Session uploads are intentionally temporary. Durable references are stored as `video_url` and `praat_image_url` columns and can be exported with the current items CSV.

## Local run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

## Streamlit Community Cloud

1. Upload this folder to a GitHub repository.
2. In Streamlit Community Cloud, choose `app.py` as the entry point.
3. Use Python 3.11. Dependencies are pinned in `requirements.txt`.

## Persistence and privacy

The app keeps imported items, annotations, reviews, and codebook edits in the current Streamlit session only. It does not use a server-side database. Download CSV/JSON files before closing the browser tab or restarting the app.

`Coder`, `Reviewer`, and `Researcher` are workflow views, not authentication or access control. Add an identity provider before using the public internet with sensitive data.

## Recommended workflow

- Import CSV/XLSX in **Data** and confirm the worksheet.
- Coder annotates independently and downloads a CSV.
- Reviewer checks evidence and records Approve / Return / Escalate.
- Compare two independent coder exports in **Reliability**.
- Researcher controls codebook changes and adjudicates escalated cases.

## Codebook safeguards

On every load/edit, the app validates required properties, field-ID syntax, duplicate IDs, controlled-field value lists, provenance classes, and theoretical-basis text. An invalid codebook does not render the coding form.
