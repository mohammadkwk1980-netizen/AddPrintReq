# Print Request PDF — Satellite Requests add-on

This add-on adds **Save & Print Request PDF** to the New Request page and **Print Request PDF** to an existing request's detail page. It generates an A4 PDF using saved request data.

## Installation

1. Back up your working project and database.
2. Copy `request_print_feature.py` into the same `sw/` directory as the live `satellite_requests_app.py`.
3. Copy `static/request_print.js` into the live `sw/static/` directory.
4. Open the existing `sw/satellite_requests_app.py`. Immediately before the final `if __name__ == "__main__":` block, after all existing routes, add:

```python
from request_print_feature import install_request_print
install_request_print(app, DB_PATH, user)
```

Do not add those lines inside the `if __name__ == "__main__":` block; WSGI servers also need the route registered.

5. Restart Flask and reload the New Request page using Ctrl+Shift+R.
6. Fill New Request and click **Save & Print Request PDF**. The saved PDF opens in the browser; use the browser's Print command or Save as PDF.
7. Existing requests can also be printed from their detail page. The route is `/requests/<database ID>/print-form`.

## Important notes

- The PDF reflects saved request data, not unsaved browser edits. Save & Print uses the application's normal save route first.
- All requested scenes are printed; long scene lists continue onto additional A4 pages.
- The PDF includes customer details, project information, data selection, coordinates, imaging dates, notes, financial totals and EODD/CEO approval sections.
- Approval boxes are checked only when a decision exists in the database. No signature is fabricated.
- Financial totals summarize delivered product records already saved. Before delivery, totals remain blank rather than displaying zero.
- The add-on does not replace `base.html`, the existing `app.js`, delivery logic, XML calculations, or Audit Logs.
- ReportLab is required. Install it with `pip install reportlab` if it is not already available.
- This repository contains add-on files, not the full deployed Flask application. Integrate and test in staging before production.