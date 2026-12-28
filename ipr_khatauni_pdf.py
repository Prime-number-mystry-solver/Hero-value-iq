import html
from datetime import datetime
from weasyprint import HTML

def _e(v):
    return html.escape(str(v)) if v not in (None, "") else "-"

def build_stylish_khatauni_pdf(title_label, ddata):
    """Generates a crystal-clear, 100% properly shaped Hindi + English PDF using WeasyPrint (HarfBuzz/Pango)."""
    is_plot = isinstance(ddata, dict) and ("plot_no" in ddata or "holders" in ddata or "mutations" in ddata)
    now_str = datetime.now().strftime("%d-%b-%Y %H:%M IST")

    css = """
    <style>
      @page { size: A4; margin: 12mm; }
      body { font-family: 'Noto Sans Devanagari', 'Noto Sans', sans-serif; color: #0f172a; font-size: 9.5pt; line-height: 1.45; }
      .header { background: #0f172a; color: #ffffff; padding: 12px 16px; border-bottom: 4px solid #f59e0b; border-radius: 4px 4px 0 0; }
      .header h1 { margin: 0; font-size: 14pt; letter-spacing: 0.3px; }
      .header .sub { font-size: 8.5pt; color: #cbd5e1; margin-top: 3px; }
      .grid { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 9pt; }
      .grid td { border: 1px solid #cbd5e1; padding: 5px 8px; }
      .grid .lbl { background: #f1f5f9; font-weight: bold; color: #334155; }
      .sec-title { background: #1e293b; color: #fff; padding: 5px 10px; font-size: 9.5pt; font-weight: bold; margin-top: 14px; border-radius: 3px; }
      .sec-alert { background: #991b1b; color: #fff; padding: 5px 10px; font-size: 9.5pt; font-weight: bold; margin-top: 14px; border-radius: 3px; }
      table.data { width: 100%; border-collapse: collapse; margin-top: 4px; font-size: 8.8pt; }
      table.data th { background: #e2e8f0; border: 1px solid #94a3b8; padding: 5px 7px; text-align: left; }
      table.data td { border: 1px solid #cbd5e1; padding: 5px 7px; }
      .card { border: 1px solid #e2e8f0; background: #f8fafc; padding: 7px 10px; margin-top: 6px; border-left: 3px solid #334155; font-size: 8.6pt; }
      .card-red { border: 1px solid #fecaca; background: #fef2f2; padding: 7px 10px; margin-top: 6px; border-left: 3px solid #991b1b; font-size: 8.6pt; }
      .map-link { display: inline-block; margin-top: 12px; color: #2563eb; text-decoration: none; font-weight: bold; font-size: 9pt; }
      .footer { margin-top: 14px; font-size: 7.5pt; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 5px; }
    </style>
    """

    if is_plot:
        v_name = (ddata.get("village") or {}).get("name", "-") if isinstance(ddata.get("village"), dict) else "-"
        t_name = (ddata.get("tehsil") or {}).get("name", "-") if isinstance(ddata.get("tehsil"), dict) else "-"
        d_name = (ddata.get("district") or {}).get("name", "-") if isinstance(ddata.get("district"), dict) else "-"
        s_name = (ddata.get("state") or {}).get("name", "-") if isinstance(ddata.get("state"), dict) else "-"
        khata_no = (ddata.get("khata") or {}).get("khata_no", "-") if isinstance(ddata.get("khata"), dict) else "-"
        plot_no = ddata.get("plot_no", "-")
        area_sqm = ddata.get("area_sqm")
        area_txt = f"{float(area_sqm)/10000:.4f} Hectare ({float(area_sqm):.0f} Sqm)" if area_sqm else "-"
        land_cls = ddata.get("land_class", "-")
        tenure = ddata.get("tenure", "-")
        pin = ddata.get("pincode", "-")
        qc = ddata.get("quick_check") or {}
        qc_txt = f"{str(qc.get('verdict','-')).upper()} — {qc.get('summary','-')}" if isinstance(qc, dict) else "-"

        holders_rows = ""
        for i, h in enumerate(ddata.get("holders") or [], 1):
            holders_rows += f"<tr><td>{i}</td><td><b>{_e(h.get('name'))}</b></td><td>{_e(h.get('relation'))}</td><td>{_e(h.get('right'))}</td><td>{_e(h.get('since'))}</td></tr>"

        charges_html = ""
        charges = ddata.get("charges") or []
        if charges:
            charges_html = f'<div class="sec-alert">2. BANK MORTGAGE / LOAN / CHARGES ({len(charges)} Records — IMPORTANT!)</div>'
            for i, c in enumerate(charges, 1):
                charges_html += f'<div class="card-red"><b>{i}. [{_e(c.get("status","Recorded"))}]</b> {_e(c.get("note") or c)}</div>'

        muts_html = ""
        muts = ddata.get("mutations") or []
        if muts:
            muts_html = f'<div class="sec-title">3. ORDERS / MUTATIONS / TIPPAN ({len(muts)} Records)</div>'
            for i, m in enumerate(muts, 1):
                muts_html += f'<div class="card"><b>{i}. [{_e(m.get("mutation_date"))}] {html.escape(str(m.get("kind","")).upper())} ({_e(m.get("mutation_no"))}) — {_e(m.get("status"))}</b><br>{_e(m.get("remarks"))}</div>'

        map_html = ""
        centre = ddata.get("centre") or {}
        if isinstance(centre, dict) and centre.get("lat") and centre.get("lon"):
            lat, lon = centre["lat"], centre["lon"]
            gurl = f"https://www.google.com/maps/@{lat},{lon},19z/data=!3m1!1e3"
            map_html = f'<a class="map-link" href="{gurl}">📍 Open Plot on Google Maps Satellite View ({lat}, {lon})</a>'

        body = f"""
        <div class="header">
          <h1>UDHARAN KHATAUNI (RECORD OF RIGHTS) &nbsp;|&nbsp; Hero ValueIQ</h1>
          <div class="sub">{_e(title_label)} &nbsp;|&nbsp; Generated: {now_str}</div>
        </div>
        <table class="grid">
          <tr>
            <td class="lbl">Gram</td><td>{_e(v_name)}</td>
            <td class="lbl">Tehsil</td><td>{_e(t_name)}</td>
          </tr>
          <tr>
            <td class="lbl">District</td><td>{_e(d_name)}</td>
            <td class="lbl">State</td><td>{_e(s_name)}</td>
          </tr>
          <tr>
            <td class="lbl">Khata No</td><td><b>{_e(khata_no)}</b></td>
            <td class="lbl">Gata / Plot No</td><td><b>{_e(plot_no)}</b></td>
          </tr>
          <tr>
            <td class="lbl">Area</td><td>{_e(area_txt)}</td>
            <td class="lbl">Land Class</td><td>{_e(land_cls)}</td>
          </tr>
          <tr>
            <td class="lbl">Pincode</td><td>{_e(pin)}</td>
            <td class="lbl">Status</td><td>{_e(qc_txt)}</td>
          </tr>
          <tr>
            <td class="lbl">Tenure (भूमि का प्रकार)</td><td colspan="3">{_e(tenure)}</td>
          </tr>
        </table>

        <div class="sec-title">1. KHATEDAR / OWNERS DETAILS ({len(ddata.get("holders") or [])} Holders)</div>
        <table class="data">
          <thead><tr><th>S.N.</th><th>Name (खातेदार)</th><th>Father / Husband / Relation</th><th>Right</th><th>Since</th></tr></thead>
          <tbody>{holders_rows}</tbody>
        </table>
        {charges_html}
        {muts_html}
        {map_html}
        <div class="footer">Public revenue record summary via IndiaPropertyRegister. Not a certified legal copy. Verify original records at the Tehsil / Sub-Registrar office.</div>
        """
    else:
        rows_html = ""
        if isinstance(ddata, dict):
            for k, v in ddata.items():
                if not isinstance(v, (dict, list)) and v not in (None, "") and k not in ("note", "url", "api"):
                    rows_html += f'<tr><td class="lbl">{_e(str(k).replace("_"," ").title())}</td><td>{_e(v)}</td></tr>'
        body = f"""
        <div class="header">
          <h1>INDIA PROPERTY REGISTER REPORT &nbsp;|&nbsp; Hero ValueIQ</h1>
          <div class="sub">{_e(title_label)} &nbsp;|&nbsp; Generated: {now_str}</div>
        </div>
        <table class="grid">{rows_html}</table>
        <div class="footer">Public record summary via IndiaPropertyRegister. Not a certified legal copy.</div>
        """

    full_html = f"<!DOCTYPE html><html lang='hi'><head><meta charset='utf-8'>{css}</head><body>{body}</body></html>"
    return HTML(string=full_html).write_pdf()
