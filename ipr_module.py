# --- IndiaPropertyRegister API Functions (All-in-One Rural + Urban Suite) ---
import requests
import pandas as pd
import streamlit as st
from datetime import datetime
from fpdf import FPDF

IPR_API_KEY = "ipr_nMsNfrdPaZdFgoZeTDIIIh--WrQV81pw"
IPR_BASE = "https://indiapropertyregister.com"

@st.cache_data(show_spinner=False, ttl=3600)
def _ipr_get(path, params=None):
    try:
        r = requests.get(
            f"{IPR_BASE}{path}",
            params=params or {},
            headers={"Authorization": f"Bearer {IPR_API_KEY}"},
            timeout=20
        )
        if r.status_code == 200:
            return {"ok": True, "data": r.json()}
        return {"ok": False, "error": f"HTTP {r.status_code}: {r.text[:220]}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def _safe_txt(s):
    return str(s).encode("latin-1", "replace").decode("latin-1")

def _build_ipr_pdf(title_label, ddata):
    pdf = FPDF()
    pdf.set_margins(10, 10, 10)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    W = 190

    def _sm(text, h=4.6, w=W, x=10):
        pdf.set_x(x)
        clean = _safe_txt(text).replace("\n", " ")
        if len(clean) > 105 and " " not in clean:
            clean = " ".join(clean[i:i+85] for i in range(0, len(clean), 85))
        pdf.multi_cell(w, h, clean)

    def _sec_hdr(txt, rgb=(30, 41, 59)):
        pdf.set_x(10)
        pdf.set_fill_color(*rgb)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9.2)
        pdf.cell(W, 6.8, _safe_txt(txt)[:92], ln=True, fill=True)
        pdf.set_text_color(15, 23, 42)

    is_plot = isinstance(ddata, dict) and ("plot_no" in ddata or "holders" in ddata or "mutations" in ddata)
    is_urban = isinstance(ddata, dict) and ("property_id" in ddata or "assessee" in ddata)

    # Header band + gold line
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 25, "F")
    pdf.set_fill_color(245, 158, 11)
    pdf.rect(0, 25, 210, 1.5, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13.5)
    pdf.set_xy(10, 5.5)
    if is_plot:
        hdr = "UDHARAN KHATAUNI (RECORD OF RIGHTS) | Hero ValueIQ"
    elif is_urban:
        hdr = "URBAN MUNICIPAL PROPERTY ASSESSMENT | Hero ValueIQ"
    else:
        hdr = "INDIA PROPERTY REGISTER REPORT | Hero ValueIQ"
    pdf.cell(W, 7, hdr, ln=True)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_x(10)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(W, 5, f"{_safe_txt(title_label)[:72]} | {datetime.now().strftime('%d-%b-%Y %H:%M IST')}", ln=True)
    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(10, 30)

    if is_plot:
        v_name = (ddata.get("village") or {}).get("name", "-") if isinstance(ddata.get("village"), dict) else "-"
        t_name = (ddata.get("tehsil") or {}).get("name", "-") if isinstance(ddata.get("tehsil"), dict) else "-"
        d_name = (ddata.get("district") or {}).get("name", "-") if isinstance(ddata.get("district"), dict) else "-"
        s_name = (ddata.get("state") or {}).get("name", "-") if isinstance(ddata.get("state"), dict) else "-"
        khata_no = (ddata.get("khata") or {}).get("khata_no", "-") if isinstance(ddata.get("khata"), dict) else "-"
        plot_no = str(ddata.get("plot_no", "-"))
        area_sqm = ddata.get("area_sqm")
        area_ha = f"{float(area_sqm)/10000:.4f} ha ({float(area_sqm):.0f} sqm)" if area_sqm else "-"
        land_cls = str(ddata.get("land_class", "-"))
        tenure = str(ddata.get("tenure", "-"))
        pin = str(ddata.get("pincode", "-"))

        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 8.3)
        pdf.cell(47.5, 6.5, f"Gram: {_safe_txt(v_name)[:18]}", border=1, fill=True)
        pdf.cell(47.5, 6.5, f"Tehsil: {_safe_txt(t_name)[:18]}", border=1, fill=True)
        pdf.cell(47.5, 6.5, f"District: {_safe_txt(d_name)[:18]}", border=1, fill=True)
        pdf.cell(47.5, 6.5, f"State: {_safe_txt(s_name)[:18]}", border=1, fill=True, ln=True)

        pdf.set_font("Helvetica", "", 8.3)
        pdf.cell(47.5, 6.2, f"Khata No: {_safe_txt(khata_no)}", border=1)
        pdf.cell(47.5, 6.2, f"Gata/Plot: {_safe_txt(plot_no)}", border=1)
        pdf.cell(95, 6.2, f"Area: {_safe_txt(area_ha)}", border=1, ln=True)

        pdf.cell(47.5, 6.2, f"Land Class: {_safe_txt(land_cls)}", border=1)
        pdf.cell(47.5, 6.2, f"Pincode: {_safe_txt(pin)}", border=1)
        qc = ddata.get("quick_check") or {}
        qc_txt = f"{str(qc.get('verdict','-')).upper()} ({qc.get('summary','-')})" if isinstance(qc, dict) else "-"
        pdf.cell(95, 6.2, f"Quick Check: {_safe_txt(qc_txt)[:44]}", border=1, ln=True)

        pdf.set_font("Helvetica", "", 7.8)
        pdf.set_fill_color(248, 250, 252)
        pdf.cell(W, 5.5, f"Tenure: {_safe_txt(tenure)[:95]}", border=1, fill=True, ln=True)
        pdf.ln(3)

        holders = ddata.get("holders") or []
        _sec_hdr(f"1. KHATEDAR / OWNERS DETAILS ({len(holders)} Holders)")
        pdf.set_fill_color(226, 232, 240)
        pdf.set_font("Helvetica", "B", 7.8)
        pdf.cell(10, 5.8, "S.N.", border=1, fill=True)
        pdf.cell(72, 5.8, "Name (Khatedar)", border=1, fill=True)
        pdf.cell(58, 5.8, "Father / Husband / Relation", border=1, fill=True)
        pdf.cell(25, 5.8, "Right", border=1, fill=True)
        pdf.cell(25, 5.8, "Since", border=1, fill=True, ln=True)
        pdf.set_font("Helvetica", "", 7.6)
        for i, h in enumerate(holders, 1):
            pdf.cell(10, 5.4, str(i), border=1)
            pdf.cell(72, 5.4, _safe_txt(h.get("name", "-"))[:40], border=1)
            pdf.cell(58, 5.4, _safe_txt(h.get("relation", "-"))[:32], border=1)
            pdf.cell(25, 5.4, _safe_txt(h.get("right", "-"))[:12], border=1)
            pdf.cell(25, 5.4, _safe_txt(h.get("since", "-"))[:12], border=1, ln=True)
        pdf.ln(3)

        charges = ddata.get("charges") or []
        if charges:
            _sec_hdr(f"2. BANK MORTGAGE / CHARGES ({len(charges)} Records - ALERT!)", rgb=(153, 27, 27))
            pdf.set_font("Helvetica", "", 7.8)
            for i, c in enumerate(charges, 1):
                _sm(f"{i}. [{c.get('status','Recorded')}] {c.get('note') or c}", h=4.4)
            pdf.ln(2.5)

        muts = ddata.get("mutations") or []
        if muts:
            _sec_hdr(f"3. ORDERS / MUTATIONS ({len(muts)} Records)")
            for i, m in enumerate(muts, 1):
                pdf.set_font("Helvetica", "B", 7.8)
                _sm(f"{i}. [{m.get('mutation_date','-')}] {str(m.get('kind','')).upper()} ({m.get('mutation_no','-')}) - {m.get('status','')}", h=4.3)
                pdf.set_font("Helvetica", "", 7.5)
                _sm(f"   {m.get('remarks','')}", h=4.1)
                pdf.ln(1)

        centre = ddata.get("centre") or {}
        if isinstance(centre, dict) and centre.get("lat") and centre.get("lon"):
            lat, lon = centre["lat"], centre["lon"]
            gurl = f"https://www.google.com/maps/@{lat},{lon},19z/data=!3m1!1e3"
            pdf.ln(2)
            pdf.set_text_color(37, 99, 235)
            pdf.set_font("Helvetica", "U", 8.5)
            pdf.cell(W, 6, f">> Open Plot on Google Maps Satellite View ({lat}, {lon})", ln=True, link=gurl)
            pdf.set_text_color(15, 23, 42)
    else:
        if isinstance(ddata, dict):
            _sec_hdr("1. Summary & Assessment Details")
            pdf.set_font("Helvetica", "", 8.3)
            for k, v in ddata.items():
                if not isinstance(v, (dict, list)) and v not in (None, ""):
                    _sm(f"{str(k).replace('_',' ').title()}: {v}", h=4.6)
            pdf.ln(2)
            sec = 2
            for k, v in ddata.items():
                if isinstance(v, list) and v:
                    _sec_hdr(f"{sec}. {str(k).replace('_',' ').title()} ({len(v)} Records)")
                    pdf.set_font("Helvetica", "", 7.8)
                    for idx_r, row in enumerate(v[:120], 1):
                        if isinstance(row, dict):
                            txt = " | ".join(f"{rk}: {rv}" for rk, rv in row.items() if rv not in (None, "", [], {}) and not isinstance(rv, (dict, list)))
                        else:
                            txt = str(row)
                        _sm(f"{idx_r}. {txt}", h=4.4)
                    pdf.ln(2)
                    sec += 1
        else:
            _sm(str(ddata))

    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 7.2)
    pdf.set_text_color(100, 116, 139)
    _sm("Note: Public government records fetched via IndiaPropertyRegister. Not a certified legal copy.", h=3.8)
    return bytes(pdf.output())

def render_ipr_tab():
    st.subheader("🏛️ India Property Register (ग्रामीण खसरा-खतौनी + शहरी प्रॉपर्टी)")
    st.caption("क्रेडिट बचाने के लिए (₹0.40/कॉल) API कॉल केवल बटन दबाने पर ही होगी।")

    mode = st.radio(
        "क्या निकालना है?",
        [
            "1️⃣ ग्रामीण: 1-Call खसरा / प्लॉट + खतौनी",
            "2️⃣ शहरी (Urban): टैक्स/PTIN नंबर + शहर/इलाका",
            "3️⃣ गाँव का सर्कल रेट / डीड्स / म्यूटेशन / कोर्ट केस",
            "4️⃣ व्यक्ति के नाम से (Owner Name Search)",
            "5️⃣ रजिस्ट्री पार्टी के नाम से (Sale Deeds Search)",
        ],
        key="ipr_mode_sel"
    )

    if mode.startswith("1"):
        c1, c2, c3, c4 = st.columns([1.6, 1.1, 0.8, 1])
        with c1: p_vil = st.text_input("गाँव का नाम / LGD", "", placeholder="गाँव का नाम", key="ipr_p_vil")
        with c2: p_dist = st.text_input("जिला", "", placeholder="जैसे: Jaunpur", key="ipr_p_dist")
        with c3: p_state = st.text_input("राज्य", "", placeholder="जैसे: UP", key="ipr_p_state")
        with c4: p_no = st.text_input("खसरा / गटा नं.", "", placeholder="जैसे: 940", key="ipr_p_no")
        if st.button("🚀 1-Call में पूरी खसरा-खतौनी निकालें (₹0.40)", type="primary", use_container_width=True) and p_vil.strip() and p_no.strip():
            params = {"village": p_vil.strip(), "plot": p_no.strip()}
            if p_dist.strip(): params["district"] = p_dist.strip()
            if p_state.strip(): params["state"] = p_state.strip()
            with st.spinner("रिकॉर्ड ला रहे हैं..."):
                st.session_state["ipr_out"] = (f"Plot {p_no.strip()} - {p_vil.strip()}", _ipr_get("/api/v1/plot/lookup", params))

    elif mode.startswith("2"):
        c1, c2, c3 = st.columns([1.5, 1.2, 0.9])
        with c1: u_tax = st.text_input("Property / House Tax / PTIN No.", "", placeholder="जैसे: 1010132899", key="ipr_u_tax")
        with c2: u_area = st.text_input("शहर / इलाका", "", placeholder="जैसे: Gomti Nagar Lucknow", key="ipr_u_area")
        with c3: u_st = st.text_input("State Code (UP=9)", "9", key="ipr_u_st")
        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("🏠 Tax No. से निकालें", type="primary", use_container_width=True) and u_tax.strip():
                st.session_state["ipr_out"] = (f"Tax ID {u_tax.strip()}", _ipr_get("/api/v1/tax/lookup", {"id": u_tax.strip(), "state": u_st.strip() or "9"}))
        with b2:
            if st.button("🔍 इलाका / सर्कल रेट", use_container_width=True) and u_area.strip():
                st.session_state["ipr_out"] = (f"Urban - {u_area.strip()}", _ipr_get("/api/v1/ask", {"q": f"circle rate and property tax {u_area.strip()}"}))
        with b3:
            if st.button("🏙️ शहर की लिस्ट लाएं", use_container_width=True):
                st.session_state["ipr_cities"] = _ipr_get("/api/v1/cities", {"state": u_st.strip() or "9"})
        if "ipr_cities" in st.session_state and st.session_state["ipr_cities"]["ok"]:
            cities = st.session_state["ipr_cities"]["data"].get("cities", [])
            if cities:
                cm = {f"{c.get('name')} ({c.get('code')})": c.get("code") for c in cities if c.get("code")}
                sc = st.selectbox("शहर चुनें:", list(cm.keys()), key="ipr_sc")
                cc = cm[sc]
                x1, x2, x3 = st.columns(3)
                with x1:
                    if st.button("📋 वार्ड/इलाके", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Areas - {sc}", _ipr_get(f"/api/v1/city/{cc}"))
                with x2:
                    if st.button("💰 शहरी रेट", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Rates - {sc}", _ipr_get(f"/api/v1/city/{cc}/rates"))
                with x3:
                    if st.button("🏢 सोसाइटी", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Societies - {sc}", _ipr_get(f"/api/v1/city/{cc}/societies"))

    elif mode.startswith("3"):
        c1, c2 = st.columns([2.2, 1])
        with c1: vq = st.text_input("गाँव का नाम + जिला / राज्य", "", placeholder="जैसे: Rampur Jaunpur UP", key="ipr_vq")
        with c2:
            st.write("")
            if st.button("🔍 गाँव खोजें", type="primary", use_container_width=True) and vq.strip():
                st.session_state["ipr_vs"] = _ipr_get("/api/v1/search", {"q": vq.strip(), "limit": 20})
        if "ipr_vs" in st.session_state and st.session_state["ipr_vs"]["ok"]:
            vils = st.session_state["ipr_vs"]["data"].get("villages", [])
            if vils:
                vm = {f"{v.get('name','')} — {v.get('tehsil','')}, {v.get('district','')}, {v.get('state','')} (LGD: {v.get('lgd')})": v.get("lgd") for v in vils if v.get("lgd")}
                sv = st.selectbox("गाँव चुनें:", list(vm.keys()), key="ipr_sv")
                lc = vm[sv]
                a1, a2, a3, a4 = st.columns(4)
                with a1:
                    if st.button("💰 सर्कल रेट", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Rates - {sv}", _ipr_get(f"/api/v1/village/{lc}/rates"))
                with a2:
                    if st.button("📜 Deeds", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Deeds - {sv}", _ipr_get(f"/api/v1/village/{lc}/deeds"))
                with a3:
                    if st.button("🔁 Mutations", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Mutations - {sv}", _ipr_get(f"/api/v1/village/{lc}/mutations"))
                with a4:
                    if st.button("⚖️ कोर्ट केस", use_container_width=True):
                        st.session_state["ipr_out"] = (f"Cases - {sv}", _ipr_get(f"/api/v1/village/{lc}/revenue-cases"))

    elif mode.startswith("4"):
        c1, c2 = st.columns([2.2, 1])
        with c1: onm = st.text_input("व्यक्ति का नाम (3+ अक्षर)", "", placeholder="जैसे: Ram Kumar", key="ipr_onm")
        with c2: ost = st.text_input("State (UP=9)", "", key="ipr_ost")
        if st.button("👤 नाम से खोजें", type="primary", use_container_width=True) and len(onm.strip()) >= 3:
            p = {"name": onm.strip(), "limit": 50}
            if ost.strip(): p["state"] = ost.strip()
            st.session_state["ipr_out"] = (f"Owner - {onm}", _ipr_get("/api/v1/owners/search", p))

    else:
        c1, c2 = st.columns([2.2, 1])
        with c1: dnm = st.text_input("खरीदार / विक्रेता का नाम (4+ अक्षर)", "", placeholder="जैसे: Ramesh Kumar", key="ipr_dnm")
        with c2: dst = st.text_input("State (UP=9)", "", key="ipr_dst")
        if st.button("📜 रजिस्ट्री खोजें", type="primary", use_container_width=True) and len(dnm.strip()) >= 4:
            p = {"name": dnm.strip(), "limit": 50}
            if dst.strip(): p["state"] = dst.strip()
            st.session_state["ipr_out"] = (f"Deeds - {dnm}", _ipr_get("/api/v1/deeds/search", p))

    if "ipr_out" in st.session_state:
        lbl, out = st.session_state["ipr_out"]
        st.divider()
        if not out["ok"]:
            st.error(out["error"])
        else:
            ddata = out["data"]
            st.success(f"✅ रिकॉर्ड मिल गया: {lbl}")
            try:
                pdf_b = _build_ipr_pdf(lbl, ddata)
                safe_fn = "".join(c if c.isalnum() else "_" for c in lbl)[:45]
                st.download_button("📄 Download Stylish Official Report (PDF)", data=pdf_b, file_name=f"IPR_{safe_fn}.pdf", mime="application/pdf", type="primary", use_container_width=True)
            except Exception as e:
                st.error(f"PDF Error: {e}")
            if isinstance(ddata, dict):
                scalars = [(k, v) for k, v in ddata.items() if not isinstance(v, (dict, list)) and v not in (None, "")]
                if scalars:
                    cols = st.columns(2)
                    for i, (k, v) in enumerate(scalars):
                        cols[i % 2].metric(str(k).replace("_", " ").title(), str(v))
                for k, v in ddata.items():
                    if isinstance(v, list) and v:
                        st.markdown(f"**{str(k).replace('_', ' ').title()} ({len(v)} Records)**")
                        if isinstance(v[0], dict):
                            st.dataframe(pd.DataFrame(v), use_container_width=True, hide_index=True)
                        else:
                            st.write(v)
                    elif isinstance(v, dict) and v:
                        st.markdown(f"**{str(k).replace('_', ' ').title()}**")
                        st.json(v)
            with st.expander("Raw JSON Response", expanded=False):
                st.json(ddata)


# --- URBAN 1-TAP ADD-ON (Rural code untouched) ---
def render_urban_1tap():
    st.divider()
    st.subheader("🏙️ शहरी (Urban) — 1-Tap प्रॉपर्टी / हाउस टैक्स ID (PTIN)")
    st.caption("क्रेडिट बचाने के लिए (₹0.40/कॉल) API कॉल केवल बटन दबाने पर ही होगी।")

    u1, u2 = st.columns([1.8, 1])
    with u1:
        u_tax = st.text_input("Property ID / House Tax / PTIN No.", "", placeholder="जैसे: 1010132899", key="urb_only_tax")
    with u2:
        u_state = st.text_input("राज्य कोड (UP=9)", "9", placeholder="9", key="urb_only_state")

    if st.button("🚀 1-Tap शहरी प्रॉपर्टी डिटेल निकालें (₹0.40)", type="primary", use_container_width=True, key="btn_urb_only") and u_tax.strip():
        with st.spinner("शहरी प्रॉपर्टी रिकॉर्ड ला रहे हैं..."):
            st.session_state["urb_only_out"] = (
                f"Urban Property {u_tax.strip()}",
                _ipr_get("/api/v1/tax/lookup", {"id": u_tax.strip(), "state": u_state.strip() or "9"})
            )

    if "urb_only_out" in st.session_state:
        lbl_u, out_u = st.session_state["urb_only_out"]
        if not out_u["ok"]:
            st.error(out_u["error"])
        else:
            udata = out_u["data"]
            st.success(f"✅ शहरी रिकॉर्ड मिल गया: {lbl_u}")
            try:
                pdf_b = _make_pdf(lbl_u, udata)
                safe_fn = "".join(c if c.isalnum() else "_" for c in lbl_u)[:45]
                st.download_button(
                    "📄 Download Urban Property Report (PDF)",
                    data=pdf_b,
                    file_name=f"Urban_{safe_fn}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                    key="dl_urb_only_pdf"
                )
            except Exception as e:
                st.error(f"PDF Error: {e}")

            if isinstance(udata, dict):
                scalars = [(k, v) for k, v in udata.items() if not isinstance(v, (dict, list)) and v not in (None, "")]
                if scalars:
                    cols = st.columns(2)
                    for i, (k, v) in enumerate(scalars):
                        cols[i % 2].metric(str(k).replace("_", " ").title(), str(v))
                for k, v in udata.items():
                    if isinstance(v, list) and v:
                        st.markdown(f"**{str(k).replace('_', ' ').title()} ({len(v)} Records)**")
                        if isinstance(v[0], dict):
                            st.dataframe(pd.DataFrame(v), use_container_width=True, hide_index=True)
                        else:
                            st.write(v)
                    elif isinstance(v, dict) and v:
                        st.markdown(f"**{str(k).replace('_', ' ').title()}**")
                        st.json(v)
            with st.expander("Raw JSON Response (Urban)", expanded=False):
                st.json(udata)
