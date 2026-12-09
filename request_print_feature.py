"""Non-invasive Print Request Form PDF add-on for the Satellite Requests Flask app.

Installation, after app / DB_PATH / user are defined and all application routes
have been declared, but before app.run() or init_db() is called:

    from request_print_feature import install_request_print
    install_request_print(app, DB_PATH, user)

Copy static/request_print.js into the application's existing static/ directory.
The add-on does not modify the Request, Delivery, Audit, or database schemas.
"""

from __future__ import annotations

import os
import re
import sqlite3
from datetime import date
from html import escape
from io import BytesIO
from urllib.parse import urlsplit

from flask import abort, redirect, request, send_file, url_for
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, LongTable, Paragraph, SimpleDocTemplate, Spacer,
                               Table, TableStyle)


PAGE_W = 186 * mm
BORDER = colors.HexColor('#707780')
LIGHT_BG = colors.HexColor('#E9EDF2')
INK = colors.HexColor('#152436')


def _get(row, field, default=''):
    try:
        value = row[field]
    except (KeyError, IndexError, TypeError):
        value = default
    return default if value is None else value


def _text(row, field):
    return str(_get(row, field) or '').strip()


def _html(value):
    return escape(str(value or ''), quote=False).replace('\n', '<br/>')


def _date(value):
    """Keep the request's saved ISO dates; omit time for approval signatures."""
    v = str(value or '').strip()
    return v[:10] if len(v) >= 10 and re.match(r'^\d{4}-\d\d-\d\d', v) else v


def _pdf_font():
    """Use an installed Unicode font for actual checkbox glyphs, if available."""
    regular = 'Helvetica'
    bold = 'Helvetica-Bold'
    candidates = (
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
        (r'C:\Windows\Fonts\arial.ttf', r'C:\Windows\Fonts\arialbd.ttf'),
    )
    for normal_path, bold_path in candidates:
        if os.path.isfile(normal_path) and os.path.isfile(bold_path):
            if 'RequestFormRegular' not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont('RequestFormRegular', normal_path))
            if 'RequestFormBold' not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont('RequestFormBold', bold_path))
            pdfmetrics.registerFontFamily('RequestFormRegular', normal='RequestFormRegular',
                                          bold='RequestFormBold')
            return 'RequestFormRegular', 'RequestFormBold', True
    return regular, bold, False


def make_print_request_pdf(row, points, finance):
    """Return an A4 PDF. Print all points; repeat the coordinate header on pages."""
    regular, bold, unicode_checkboxes = _pdf_font()
    check = '☑' if unicode_checkboxes else '[X]'
    empty = '☐' if unicode_checkboxes else '[ ]'
    base = ParagraphStyle('RequestBase', fontName=regular, fontSize=7.1,
                          leading=10.1, textColor=INK, spaceAfter=0)
    small = ParagraphStyle('RequestSmall', parent=base, fontSize=6.5, leading=9)
    heading = ParagraphStyle('RequestTitle', parent=base, fontName=bold,
                             fontSize=13, leading=17, alignment=1, spaceAfter=3)
    section_style = ParagraphStyle('RequestSection', parent=base, fontName=bold,
                                   fontSize=8, leading=10)
    story = []

    def p(label, val='', style=base):
        return Paragraph('<b>' + _html(label) + '</b> ' + _html(val), style)

    def raw(value, style=base):
        return Paragraph(value, style)

    def option(text, selected):
        return (check if selected else empty) + ' ' + text

    def choices(all_values, actual):
        actual = str(actual or '').strip().lower()
        return '   '.join(option(v, v.lower() == actual) for v in all_values)

    def table(data, widths, *, headings=0, padding=2.5):
        t = Table(data, colWidths=widths, repeatRows=headings, hAlign='LEFT')
        cmds = [
            ('GRID', (0, 0), (-1, -1), 0.45, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), padding),
            ('BOTTOMPADDING', (0, 0), (-1, -1), padding),
        ]
        if headings:
            cmds.append(('BACKGROUND', (0, 0), (-1, headings-1), LIGHT_BG))
        t.setStyle(TableStyle(cmds))
        story.append(t)

    def section(title):
        t = Table([[raw(_html(title), section_style)]], colWidths=[PAGE_W])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
            ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        story.append(t)

    story.append(raw('SATELLITE DATA REQUEST FORM', heading))
    table([
        [p('Req. ID:', _text(row, 'req_id')),
         p('Delivery Date:', _date(_get(row, 'delivery_date'))),
         p('By:', _text(row, 'by_name')),
         p('Req. Date:', _date(_get(row, 'req_date')))],
    ], [44*mm, 46*mm, 48*mm, 48*mm])

    section('Customer Information')
    table([
        [p('Customer Name:', _text(row, 'customer_en')),
         p('Affiliation:', _text(row, 'affiliation_en'))],
        [p('Division:', _text(row, 'division')),
         p('Title:', _text(row, 'title'))],
    ], [93*mm, 93*mm])
    table([
        [p('Country:', _text(row, 'country_en')),
         p('Tel:', _text(row, 'tel')),
         p('Email:', _text(row, 'email'))],
    ], [57*mm, 49*mm, 80*mm])
    table([[p('Signature:', _text(row, 'signature'))]], [PAGE_W])

    section('Basic Req. Information')
    table([[p('Project / Research Name:', _text(row, 'project_name'))]], [PAGE_W])
    table([[p('Project / Research Type:'), raw(_html(choices(
        ['Contract', 'Research', 'International Cooperation'], _get(row, 'project_type'))))]],
        [52*mm, 134*mm])
    table([[p('Funding:'), raw(_html(choices(['Yes', 'No'], _get(row, 'funding')))),
            p('Request Type:'), raw(_html(choices(
                ['Archive', 'New Acquisition', 'New Task'],
                'Archive' if _text(row, 'request_type').lower() == 'archived' else _get(row, 'request_type'))))]],
        [23*mm, 38*mm, 38*mm, 87*mm])
    table([[p('Required Data:'), raw(_html(choices(
        ['MISRSAT-2', 'GF-1', 'ZY-1', 'ZY-3', 'NexSat'], _get(row, 'required_data'))))]],
        [34*mm, 152*mm])
    table([[p('Resolution:', (_text(row, 'resolution') + ' m').strip()),
            p('Processing Level:'), raw(_html(choices(
                ['L2A', 'L2BP', 'L3P', 'L4', 'L4P', 'L2B', 'L3', 'L3P', 'L0Data'],
                _get(row, 'processing_level'))), small)]],
        [40*mm, 36*mm, 110*mm])

    section('Area of Interest')
    table([[p('Area Name:', _text(row, 'area_name'))]], [PAGE_W])
    points = list(points or ())
    scene_data = [
        [raw('<b>Scene No.</b>', small), raw('<b>Upper Left Corner</b>', small), '',
         raw('<b>Lower Right Corner</b>', small), '', raw('<b>Imaging Date</b>', small)],
        ['', raw('<b>Lat.</b>', small), raw('<b>Long.</b>', small),
         raw('<b>Lat.</b>', small), raw('<b>Long.</b>', small), ''],
    ]
    # Preserve all requested scenes even for 101+ points. A blank paper form
    # has at least 13 writable scene rows, matching the supplied sample.
    for item in points:
        scene_data.append([
            raw(_html(_get(item, 'scene_no')), small),
            raw(_html(_get(item, 'ul_lat')), small),
            raw(_html(_get(item, 'ul_long')), small),
            raw(_html(_get(item, 'lr_lat')), small),
            raw(_html(_get(item, 'lr_long')), small),
            raw(_html(_date(_get(item, 'imaging_date'))), small),
        ])
    for _ in range(max(0, 13 - len(points))):
        scene_data.append(['', '', '', '', '', ''])
    scenes = LongTable(scene_data,
                       colWidths=[31*mm, 31*mm, 31*mm, 31*mm, 31*mm, 31*mm],
                       repeatRows=2, hAlign='LEFT', splitByRow=1,
                       rowHeights=[12*mm, 6*mm] + [6.1*mm] * (len(scene_data)-2))
    scenes.setStyle(TableStyle([
        ('SPAN', (0, 0), (0, 1)), ('SPAN', (1, 0), (2, 0)),
        ('SPAN', (3, 0), (4, 0)), ('SPAN', (5, 0), (5, 1)),
        ('GRID', (0, 0), (-1, -1), 0.45, BORDER),
        ('BACKGROUND', (0, 0), (-1, 1), LIGHT_BG),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, 1), 'CENTER'),
        ('LEFTPADDING', (0, 0), (-1, -1), 2),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    story.append(scenes)
    table([[p('Notes:', _text(row, 'notes'))]], [PAGE_W], padding=5)

    financial_start = len(story)
    section('Financial information')
    finance = dict(finance or {})
    count = int(finance.get('count') or 0)
    paid = int(finance.get('paid_count') or 0)
    not_paid = int(finance.get('unpaid_count') or 0)
    money_status = ('Mixed' if paid and not_paid else
                    'Paid' if paid else 'Not paid' if not_paid else '')
    payment_line = ('   '.join([
        option('Paid', money_status in ('Paid', 'Mixed')),
        option('Not paid', money_status in ('Not paid', 'Mixed')),
    ]))
    table([[p('Payment status:'), raw(_html(payment_line))]],
          [45*mm, 141*mm])
    total = lambda key, suffix='': (f'{float(finance.get(key) or 0):,.2f}{suffix}' if count else '')
    table([[p('Total area (km2):', total('area')),
            p('Total cost ($):', total('cost')),
            p('Total value ($):', total('value'))]],
          [62*mm, 62*mm, 62*mm])

    def approval(title, stage):
        decision = _get(row, stage + '_approve')
        decision = int(decision or 0)
        recorded_at = (_get(row, stage + '_approve_datetime') if decision == 1
                       else _get(row, stage + '_reject_datetime') if decision == -1 else '')
        reason = _get(row, stage + '_reject_reason') if decision == -1 else ''
        actor = _get(row, stage + '_approve_username') if decision == 1 else ''
        section(title)
        table([[p('Req. status:'), raw(_html('   '.join([
            option('Accept', decision == 1),
            option('Reject', decision == -1)
        ]))), p('Approval Date:', _date(recorded_at))]],
              [40*mm, 70*mm, 76*mm])
        # User identities may be recorded, but an identity is NOT a signed document.
        table([[p('Signature:', ''), p('Decision recorded by:', actor)]],
              [93*mm, 93*mm])
        table([[p('Notes:', reason)]], [PAGE_W])

    approval('EODD Director General Approval', 'eodd')
    approval('CEO Approval', 'ceo')
    # Keep the two decision blocks with the totals, avoiding an orphan CEO
    # approval section on an otherwise empty page in long (101+ scene) PDFs.
    tail = story[financial_start:]
    story[financial_start:] = [KeepTogether(tail)]

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            leftMargin=12*mm, rightMargin=12*mm,
                            topMargin=10*mm, bottomMargin=13*mm,
                            title=f'Satellite Data Request - {_text(row, "req_id")}',
                            author='Satellite Requests System')

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont(regular, 7)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(A4[0]-12*mm, 7*mm, f'Page {document.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buffer.seek(0)
    return buffer


def install_request_print(app, database_path, get_user):
    """Register once. Adds a PDF route plus New Request / Detail buttons.

    No change to the existing new_request() method, HTML templates, app.js,
    make_request_pdf(), delivery code, user schema, or audit module is needed.
    """
    if app.extensions.get('satellite_request_print_installed'):
        return
    app.extensions['satellite_request_print_installed'] = True
    database_path = str(database_path)

    @app.get('/requests/<int:request_id>/print-form')
    def print_saved_request_form(request_id):
        if get_user() is None:
            return redirect(url_for('login'))
        with sqlite3.connect(database_path) as conn:
            conn.row_factory = sqlite3.Row
            r = conn.execute('''
                SELECT r.*, u.display_name AS by_name,
                       customer.name_en AS customer_en,
                       aff.name_en AS affiliation_en,
                       country.name_en AS country_en,
                       pt.name_en AS project_type,
                       funding.name_en AS funding,
                       rt.name_en AS request_type,
                       rd.name_en AS required_data,
                       pl.name_en AS processing_level
                FROM requests r
                LEFT JOIN users u ON u.id=r.by_user_id
                LEFT JOIN lookups customer ON customer.id=r.customer_id
                LEFT JOIN lookups aff ON aff.id=r.affiliation_id
                LEFT JOIN lookups country ON country.id=r.country_id
                LEFT JOIN lookups pt ON pt.id=r.project_type_id
                LEFT JOIN lookups funding ON funding.id=r.funding_id
                LEFT JOIN lookups rt ON rt.id=r.request_type_id
                LEFT JOIN lookups rd ON rd.id=r.required_data_id
                LEFT JOIN lookups pl ON pl.id=r.processing_level_id
                WHERE r.id=?
            ''', (request_id,)).fetchone()
            if r is None:
                abort(404)
            pts = conn.execute('''SELECT scene_no,ul_lat,ul_long,lr_lat,lr_long,imaging_date
                                  FROM points WHERE request_id=? ORDER BY id''',
                               (request_id,)).fetchall()
            finance = conn.execute('''
                SELECT COUNT(dp.product_id) AS count,
                       COALESCE(SUM(dp.area_km2), 0) AS area,
                       COALESCE(SUM(dp.cost_usd), 0) AS cost,
                       COALESCE(SUM(dp.value_usd), 0) AS value,
                       SUM(CASE WHEN LOWER(TRIM(dp.payment_status))='paid' THEN 1 ELSE 0 END) AS paid_count,
                       SUM(CASE WHEN LOWER(REPLACE(TRIM(dp.payment_status), ' ', ''))='notpaid' THEN 1 ELSE 0 END) AS unpaid_count
                FROM delivery_batches b
                JOIN delivered_products dp ON dp.delivery_batch_id=b.delivery_batch_id
                WHERE b.request_id=?
            ''', (request_id,)).fetchone()
        safe_id = re.sub(r'[^A-Za-z0-9_.-]+', '_', _text(r, 'req_id'))[:90] or str(request_id)
        return send_file(make_print_request_pdf(r, pts, finance),
                         mimetype='application/pdf',
                         as_attachment=False,
                         download_name=f'{safe_id}_Request_Form.pdf',
                         max_age=0)

    @app.after_request
    def add_print_request_button(response):
        # Successful save uses the app's existing save transaction and then
        # redirects to the new PDF route. Failed validation stays on the form.
        if (request.endpoint == 'new_request' and request.method == 'POST'
                and request.form.get('save_and_print') == '1'
                and response.status_code in (301, 302, 303)
                and response.location):
            destination = urlsplit(response.location).path
            match = re.fullmatch(r'/requests/(\d+)/?', destination)
            if match:
                response.location = url_for('print_saved_request_form',
                                            request_id=int(match.group(1)))
            return response

        if (request.method != 'GET'
                or request.endpoint not in ('new_request', 'request_detail')
                or response.status_code != 200
                or 'text/html' not in response.content_type):
            return response
        script = (f'<script defer src="{url_for("static", filename="request_print.js")}'
                  f'"></script>')
        markup = response.get_data(as_text=True)
        if 'request_print.js' not in markup:
            if '</body>' in markup:
                markup = markup.replace('</body>', script + '\n</body>', 1)
            else:
                markup += script
            response.set_data(markup)
        return response