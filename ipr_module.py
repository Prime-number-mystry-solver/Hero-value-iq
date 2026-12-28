import statistics
import importlib
import requests
import pandas as pd
import streamlit as st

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


def _make_pdf(title_label, ddata):
    import ipr_khatauni_pdf
    importlib.reload(ipr_khatauni_pdf)
    return ipr_khatauni_pdf.build_stylish_khatauni_pdf(title_label, ddata)


def compute_market_rate_from_deeds(deeds_data, fallback_circle_rate=0.0):
    """हाल की रजिस्ट्री (Deeds) से असली मार्केट रेट (Median/Average ₹/Sqm व ₹/Sqft) निकालता है।"""
    rates_sqm = []
    valid_deeds = []

    rows = []
    if isinstance(deeds_data, dict):
        rows = deeds_data.get("deeds") or deeds_data.get("records") or deeds_data.get("results") or []
    elif isinstance(deeds_data, list):
        rows = deeds_data

    for d in rows:
        if not isinstance(d, dict):
            continue
        val = (
            d.get("consideration") or d.get("sale_value") or
            d.get("market_value") or d.get("amount") or d.get("value") or 0
        )
        area = (
            d.get("area_sqm") or d.get("area") or d.get("land_area") or 0
        )
        try:
            val = float(str(val).replace(",", "").strip())
            area = float(str(area).replace(",", "").strip())
        except Exception:
            continue

        if val > 10000 and area > 1:
            r_sqm = val / area
            rates_sqm.append(r_sqm)
            valid_deeds.append({
                "Date": d.get("reg_date") or d.get("date") or "-",
                "Plot/Khata": d.get("plot_no") or d.get("khata_no") or "-",
                "Area (Sqm)": round(area, 2),
                "Sale Value (₹)": round(val),
                "Rate (₹/Sqm)": round(r_sqm),
                "Rate (₹/Sqft)": round(r_sqm / 10.7639),
            })

    if rates_sqm:
        median_sqm = statistics.median(rates_sqm)
        avg_sqm = sum(rates_sqm) / len(rates_sqm)
        return {
            "source": f"Real Registered Deeds ({len(rates_sqm)} sales)",
            "market_rate_sqm": round(median_sqm),
            "market_rate_sqft": round(median_sqm / 10.7639),
            "avg_rate_sqm": round(avg_sqm),
            "min_rate_sqm": round(min(rates_sqm)),
            "max_rate_sqm": round(max(rates_sqm)),
            "sample_deeds": valid_deeds,
        }

    est_sqm = float(fallback_circle_rate) * 1.8 if fallback_circle_rate else 0.0
    return {
        "source": "Estimated (Circle Rate × 1.8x — no priced deeds found)",
        "market_rate_sqm": round(est_sqm),
        "market_rate_sqft": round(est_sqm / 10.7639),
        "avg_rate_sqm": round(est_sqm),
        "min_rate_sqm": 0,
        "max_rate_sqm": 0,
        "sample_deeds": [],
    }


def render_market_rate_deeds_section(lgd_code="", fallback_circle_rate=0.0, plot_area_sqm=100.0):
    """1-Click से आसपास की रजिस्ट्री (Deeds) लाकर Market Rate + Loading (%) दिखाता है।"""
    st.divider()
    st.subheader("📊 Real Market Rate & Loading (Nearby Sale Deeds)")

    c1, c2, c3 = st.columns([1.4, 1, 1])
    with c1:
        lgd_in = st.text_input("गाँव का LGD कोड", value=str(lgd_code or ""), placeholder="जैसे: 199502", key="mkt_lgd")
    with c2:
        circle_in = st.number_input("Base Circle Rate (₹/Sqm)", value=float(fallback_circle_rate or 0.0), min_value=0.0, step=100.0, key="mkt_circle")
    with c3:
        area_in = st.number_input("Plot Area (Sqm)", value=float(plot_area_sqm or 100.0), min_value=1.0, step=10.0, key="mkt_area")

    if st.button("🚀 Fetch Real Market Rate from Nearby Sales (Deeds)", type="primary", use_container_width=True, key="btn_fetch_deeds") and lgd_in.strip():
        with st.spinner("आसपास की रजिस्ट्री (Deeds) निकालकर मार्केट रेट बना रहे हैं..."):
            resp = _ipr_get(f"/api/v1/village/{lgd_in.strip()}/deeds")
            if not resp["ok"]:
                st.error(resp["error"])
                return
            st.session_state["mkt_result"] = compute_market_rate_from_deeds(resp["data"], fallback_circle_rate=circle_in)

    if "mkt_result" in st.session_state:
        res = st.session_state["mkt_result"]
        st.caption(f"स्रोत: **{res['source']}**")

        m1, m2, m3 = st.columns(3)
        m1.metric("Market Rate (₹/Sqm)", f"₹{res['market_rate_sqm']:,}")
        m2.metric("Market Rate (₹/Sqft)", f"₹{res['market_rate_sqft']:,}")
        m3.metric("Range (Min – Max)", f"₹{res['min_rate_sqm']:,} – ₹{res['max_rate_sqm']:,}" if res["min_rate_sqm"] else "-")

        st.markdown("**⚙️ Market-Rate Loading Adjustments (%)**")
        l1, l2, l3, l4 = st.columns(4)
        corner = l1.checkbox("Corner Plot (+10%)", key="ld_corner")
        main_rd = l2.checkbox("Main Road (+15%)", key="ld_road")
        park = l3.checkbox("Park Facing (+5%)", key="ld_park")
        extra_pct = l4.number_input("Extra Loading (%)", value=0.0, min_value=-30.0, max_value=50.0, step=1.0, key="ld_extra")

        total_loading_pct = (10 if corner else 0) + (15 if main_rd else 0) + (5 if park else 0) + extra_pct
        base_mkt_val = res["market_rate_sqm"] * area_in
        loaded_mkt_val = base_mkt_val * (1 + total_loading_pct / 100.0)
        circle_val = circle_in * area_in

        v1, v2, v3 = st.columns(3)
        v1.metric("Circle Rate Value", f"₹{round(circle_val):,}")
        v2.metric("Base Market Value", f"₹{round(base_mkt_val):,}")
        v3.metric(f"Final Loaded Value ({total_loading_pct:+.1f}%)", f"₹{round(loaded_mkt_val):,}")

        if res["sample_deeds"]:
            st.markdown(f"**Comparable Sale Deeds ({len(res['sample_deeds'])} Records)**")
            st.dataframe(pd.DataFrame(res["sample_deeds"]), use_container_width=True, hide_index=True)


def render_ipr_tab():
    st.subheader("🏛️ Hero ValueIQ — 1-Tap Land & Urban Property Lookup")
    st.caption("क्रेडिट बचाने के लिए (₹0.40/कॉल) API कॉल केवल बटन दबाने पर ही होगी।")

    mode = st.radio(
        "चुनें:",
        [
            "🌾 ग्रामीण (Rural) — 1-Tap खसरा / खतौनी",
            "🏙️ शहरी (Urban) — 1-Tap प्रॉपर्टी / हाउस टैक्स ID (PTIN)",
        ],
        horizontal=True,
        key="ipr_mode_simple"
    )

    if mode.startswith("🌾"):
        c1, c2, c3, c4 = st.columns([1.6, 1.1, 0.8, 1])
        with c1:
            p_vil = st.text_input("गाँव का नाम / LGD", "", placeholder="जैसे: Aruawan", key="r_vil")
        with c2:
            p_dist = st.text_input("जिला", "", placeholder="जैसे: Jaunpur", key="r_dist")
        with c3:
            p_state = st.text_input("राज्य", "", placeholder="UP", key="r_state")
        with c4:
            p_no = st.text_input("खसरा / गटा नं.", "", placeholder="जैसे: 825", key="r_no")

        if st.button("🚀 1-Tap खसरा-खतौनी निकालें (₹0.40)", type="primary", use_container_width=True) and p_vil.strip() and p_no.strip():
            params = {"village": p_vil.strip(), "plot": p_no.strip()}
            if p_dist.strip():
                params["district"] = p_dist.strip()
            if p_state.strip():
                params["state"] = p_state.strip()
            with st.spinner("खतौनी ला रहे हैं..."):
                st.session_state["ipr_out"] = (f"Plot {p_no.strip()} - {p_vil.strip()}", _ipr_get("/api/v1/plot/lookup", params))
    else:
        u1, u2 = st.columns([1.8, 1])
        with u1:
            u_tax = st.text_input("Property ID / House Tax / PTIN No.", "", placeholder="जैसे: 1010132899", key="u_tax")
        with u2:
            u_state = st.text_input("राज्य कोड (UP=9)", "9", placeholder="9", key="u_state")

        if st.button("🚀 1-Tap शहरी प्रॉपर्टी डिटेल निकालें (₹0.40)", type="primary", use_container_width=True) and u_tax.strip():
            with st.spinner("शहरी प्रॉपर्टी रिकॉर्ड ला रहे हैं..."):
                st.session_state["ipr_out"] = (
                    f"Urban Property {u_tax.strip()}",
                    _ipr_get("/api/v1/tax/lookup", {"id": u_tax.strip(), "state": u_state.strip() or "9"})
                )

    if "ipr_out" in st.session_state:
        lbl, out = st.session_state["ipr_out"]
        st.divider()
        if not out["ok"]:
            st.error(out["error"])
        else:
            ddata = out["data"]
            st.success(f"✅ रिकॉर्ड मिल गया: {lbl}")
            try:
                pdf_b = _make_pdf(lbl, ddata)
                safe_fn = "".join(c if c.isalnum() else "_" for c in lbl)[:45]
                st.download_button(
                    "📄 Download Official Report (PDF)",
                    data=pdf_b,
                    file_name=f"IPR_{safe_fn}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )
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

            # अपने-आप नीचे Real Market Rate & Deeds वाला सेक्शन जुड़ जाएगा
            auto_lgd = ""
            auto_area = 100.0
            if isinstance(ddata, dict):
                vil = ddata.get("village")
                if isinstance(vil, dict):
                    auto_lgd = vil.get("lgd", "")
                if ddata.get("area_sqm"):
                    try:
                        auto_area = float(ddata.get("area_sqm"))
                    except Exception:
                        auto_area = 100.0

            render_market_rate_deeds_section(
                lgd_code=auto_lgd,
                fallback_circle_rate=0.0,
                plot_area_sqm=auto_area,
            )

            with st.expander("Raw JSON Response", expanded=False):
                st.json(ddata)
