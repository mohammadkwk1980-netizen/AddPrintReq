# AddPrintReq — Satellite Request Form PDF

Request Form PDF printing add-on for the existing Flask-based Satellite Requests software.

**Source files:** [request_print_feature.py](request_print_feature.py) and [static/request_print.js](static/request_print.js)

**Package:** [Satellite_Request_Print_PDF_Addon.zip](Satellite_Request_Print_PDF_Addon.zip)

**Installation:** [INSTALLATION.md](INSTALLATION.md)

The ZIP includes `request_print_feature.py`, `static/request_print.js`, and installation instructions. It adds **Save & Print Request PDF** in New Request and **Print Request PDF** for saved requests, with an A4 form covering all requested fields, scenes, financial details, EODD approval and CEO approval.

This repository contains only an add-on: your live `satellite_requests_app.py`, Delivery and XML calculation code remain unchanged. Integrate into the existing `sw` folder and test in staging.
