import os, re, io, glob, math, statistics, urllib.request, requests, pandas as pd, streamlit as st
import folium
from streamlit_folium import st_folium
from fpdf import FPDF
from datetime import datetime
from streamlit_js_eval import get_geolocation

st.set_page_config(page_title="Hero ValueIQ • ISRO Bhuvan & Valuation", page_icon="🏛", layout="wide")

# --- Modern Dark UI Styling ---
st.markdown("""
<style>
    .stApp { background-color: #0b1120; color: #e2e8f0; }
    .hero-header {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0d9488 100%);
        padding: 1.2rem 1.6rem; border-radius: 14px; border: 1px solid #334155;
        margin-bottom: 1.2rem;
    }
    .hero-header h1 { margin: 0; font-size: 1.6rem; color: #f8fafc; letter-spacing: 0.3px; }
    .hero-header p { margin: 4px 0 0 0; font-size: 0.9rem; color: #cbd5e1; }
    div[data-testid="stMetric"] {
        background: #111827; border: 1px solid #1f2937; padding: 12px 14px;
        border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.25);
    }
    div[data-testid="stMetricValue"] { color: #2dd4bf !important; }

/* --- Responsive UI: Laptop, Tablet & Mobile --- */
@media (min-width: 1025px) {
    .block-container { max-width: 1400px; padding: 1.5rem 2.5rem !important; }
    .hero-header h1 { font-size: 1.75rem !important; }
    div[data-testid="stMetricValue"] { font-size: 1.65rem !important; }
}

@media (min-width: 768px) and (max-width: 1024px) {
    .block-container { padding: 1rem 1.2rem !important; }
    .hero-header { padding: 1rem 1.2rem !important; }
    .hero-header h1 { font-size: 1.4rem !important; }
    .hero-header p { font-size: 0.85rem !important; }
    div[data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
    div[data-testid="stHorizontalBlock"] > div {
        flex: 1 1 46% !important;
        min-width: 46% !important;
        margin-bottom: 0.5rem;
    }
    div[data-testid="stMetricValue"] { font-size: 1.35rem !important; }
}

@media (max-width: 767px) {
    .block-container { padding: 0.6rem 0.7rem !important; }
    .hero-header { padding: 0.85rem 1rem !important; border-radius: 10px !important; }
    .hero-header h1 { font-size: 1.15rem !important; line-height: 1.3 !important; }
    .hero-header p { font-size: 0.75rem !important; }
    div[data-testid="stMetric"] { padding: 10px 12px !important; margin-bottom: 6px !important; }
    div[data-testid="stMetricValue"] { font-size: 1.2rem !important; }
    div[data-testid="stTabs"] button {
        padding: 0.45rem 0.65rem !important;
        font-size: 0.8rem !important;
    }
    .stButton > button, .stDownloadButton > button {
        width: 100% !important;
        padding: 0.65rem 1rem !important;
        font-size: 0.9rem !important;
    }
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-header">
    <h1>🏛 Hero ValueIQ — Property & Village Intelligence</h1>
    <p>IGRS Circle Rate Valuation • Live 99acres Market Rates • Mapbox Landmarks & PDF Reports • ISRO Bhuvan Census Geocoding</p>
</div>
""", unsafe_allow_html=True)

DEFAULT_MAPBOX_TOKEN = os.environ.get(
    "MAPBOX_TOKEN",
    "pk.eyJ1IjoianlvdGlqYWlzMjQ1IiwiYSI6ImNteHh2ZG93ejAxM2gzMHM4dGo4ZTZwaGIifQ.Xsin-w77COi_jkJgD6WaLQ"
)
DEFAULT_BHUVAN_TOKEN = os.environ.get(
    "BHUVAN_TOKEN",
    "1993c1e24a5879302edcd81c57a53b4abd95cf4f"
)
DEFAULT_SCRAPPA_KEY = os.environ.get("SCRAPPA_API_KEY", "")

# --- Hindi Font Helper for PDF (Fixes Box Characters □□□) ---
HINDI_FONT_PATH = "/tmp/NotoSansDevanagari-Regular.ttf"
def _ensure_hindi_font():
    if not os.path.exists(HINDI_FONT_PATH):
        try:
            urllib.request.urlretrieve(
                "https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf",
                HINDI_FONT_PATH
            )
        except Exception:
            return None
    return HINDI_FONT_PATH if os.path.exists(HINDI_FONT_PATH) else None

CONS = {'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ng','च':'ch','छ':'chh','ज':'j','झ':'jh','ञ':'ny','ट':'t','ठ':'th','ड':'d','ढ':'dh','ण':'n','त':'t','थ':'th','द':'d','ध':'dh','न':'n','प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'v','श':'sh','ष':'sh','स':'s','ह':'h','ळ':'l','क़':'q','ख़':'kh','ग़':'gh','ज़':'z','ड़':'d','ढ़':'dh','फ़':'f'}
VOWELS = {'अ':'a','आ':'a','इ':'i','ई':'i','उ':'u','ऊ':'u','ऋ':'ri','ए':'e','ऐ':'ai','ओ':'o','औ':'au'}
MATRAS = {'ा':'a','ि':'i','ी':'i','ु':'u','ू':'u','ृ':'ri','े':'e','ै':'ai','ो':'o','ौ':'au','ं':'n','ँ':'n','ः':'h','्':''}

def hi_to_en(text):
    s = str(text or '')
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch in VOWELS: out.append(VOWELS[ch]); i += 1
        elif ch in CONS:
            nxt = s[i+1] if i+1 < n else ''
            if nxt in MATRAS: out.append(CONS[ch] + MATRAS[nxt]); i += 2
            elif nxt == '़' and (ch + nxt) in CONS: out.append(CONS[ch + nxt] + 'a'); i += 2
            else: out.append(CONS[ch] + ('a' if nxt in CONS else '')); i += 1
        elif ch in MATRAS: out.append(MATRAS[ch]); i += 1
        else: out.append(ch); i += 1
    return re.sub(r'\s+', ' ', ''.join(out)).strip().title()

def clean_place(text):
    s = str(text or '')
    s = re.sub(r'(?i)\bward\s*(?:no\.?|number)?\s*[-:/]?\s*\d+\b', ' ', s)
    s = re.sub(r'वार्ड\s*(?:नं\.?|संख्या)?\s*[-:/]?\s*[\d०-९]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip(' ,-/')

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def num_val(v):
    if v is None or (isinstance(v, float) and pd.isna(v)): return None
    m = re.search(r'-?\d+(?:\.\d+)?', str(v).replace(',', ''))
    return float(m.group()) if m else None

# --- Scrappa 99acres Live Market Rate Helpers ---
def make_99acres_slug(locality: str, city: str, listing_mode: str = "all") -> str:
    def _clean(s):
        return re.sub(r"[^a-z0-9]+", "-", str(s).strip().lower()).strip("-")
    loc_c = _clean(locality)
    city_c = _clean(city)
    prefix = "residential-land-in" if listing_mode == "plots" else "property-in"
    if loc_c and city_c:
        return f"{prefix}-{loc_c}-{city_c}-ffid"
    if city_c:
        return f"{prefix}-{city_c}-ffid"
    return f"{prefix}-{loc_c}-ffid"

def fetch_scrappa_99acres(api_key: str, slug: str, page: int = 1):
    url = "https://scrappa.co/api/99acres/v1/search"
    headers = {
        "Accept": "application/json",
        "X-API-KEY": api_key.strip(),
    }
    params = {"slug": slug.strip(), "page": int(page)}
    r = requests.get(url, headers=headers, params=params, timeout=20)
    r.raise_for_status()
    return r.json()

def parse_scrappa_properties(payload: dict) -> pd.DataFrame:
    props = payload.get("data", {}).get("properties", [])
    rows = []
    for p in props:
        pps = p.get("price_per_sqft")
        rows.append({
            "Project / Property": p.get("heading") or p.get("project"),
            "Type": p.get("type", "-"),
            "Builder": p.get("builder_name", "-"),
            "Price": p.get("price", {}).get("label", "-"),
            "Rate (₹/sqft)": pps,
            "Rate (₹/sqm)": round(pps * 10.7639) if isinstance(pps, (int, float)) else None,
            "Area Type": p.get("area_type", "-"),
            "RERA": p.get("rera", "-"),
            "Possession": p.get("possession", "-"),
            "Locality": p.get("locality", "-"),
            "Lat": p.get("latitude"),
            "Lon": p.get("longitude"),
            "URL": p.get("url"),
        })
    return pd.DataFrame(rows)

# --- Mapbox Geocoding & Landmarks ---
@st.cache_data(show_spinner=False)
def geo_mapbox(query, token):
    r = requests.get(
        'https://api.mapbox.com/search/geocode/v6/forward',
        params={'q': query, 'country': 'in', 'worldview': 'in', 'limit': 1, 'access_token': token},
        timeout=6
    )
    r.raise_for_status()
    feats = r.json().get('features') or []
    if not feats: return None
    coords = feats[0].get('geometry', {}).get('coordinates') or []
    if len(coords) >= 2:
        return float(coords[1]), float(coords[0]), feats[0].get('properties', {}).get('full_address', query)
    return None

@st.cache_data(show_spinner=False)
def reverse_mapbox(lat, lon, token):
    try:
        r = requests.get(
            'https://api.mapbox.com/search/geocode/v6/reverse',
            params={'longitude': lon, 'latitude': lat, 'country': 'in', 'worldview': 'in', 'limit': 1, 'access_token': token},
            timeout=6
        )
        if r.ok:
            feats = r.json().get('features') or []
            if feats: return feats[0].get('properties', {}).get('full_address', f'{lat:.5f}, {lon:.5f}')
    except Exception:
        pass
    return f'{lat:.5f}, {lon:.5f}'

def resolve_lat_lon(mohalla, ward_area, district, token):
    m_en = hi_to_en(clean_place(mohalla))
    w_en = hi_to_en(clean_place(ward_area))
    d_en = hi_to_en(clean_place(district)) or 'Lucknow'
    candidates = []
    if m_en and w_en and m_en.lower() != w_en.lower():
        candidates.append(f'{m_en}, {w_en}, {d_en}, Uttar Pradesh, India')
    if m_en: candidates.append(f'{m_en}, {d_en}, Uttar Pradesh, India')
    if w_en: candidates.append(f'{w_en}, {d_en}, Uttar Pradesh, India')
    candidates.append(f'{d_en}, Uttar Pradesh, India')
    for q in candidates:
        try:
            res = geo_mapbox(q, token.strip())
            if res: return res[0], res[1], f'Mapbox ({q}): {res[2]}'
        except Exception:
            pass
    return 26.8467, 80.9462, 'Fallback: Lucknow'

@st.cache_data(show_spinner=False)
def fetch_landmarks(lat, lon, token):
    found = {'metro': None, 'highway': None, 'park': None, 'market': None}
    queries = {'metro': 'metro station', 'highway': 'national highway', 'park': 'park garden', 'market': 'market mall'}
    for key, q in queries.items():
        try:
            r = requests.get(
                'https://api.mapbox.com/search/searchbox/v1/forward',
                params={'q': q, 'proximity': f'{lon},{lat}', 'country': 'IN', 'limit': 1, 'access_token': token},
                timeout=5
            )
            if r.ok:
                feats = r.json().get('features') or []
                if feats:
                    props = feats[0].get('properties', {})
                    coords = feats[0].get('geometry', {}).get('coordinates') or []
                    if len(coords) >= 2:
                        dist = haversine_km(lat, lon, float(coords[1]), float(coords[0]))
                        if dist <= 4.0:
                            found[key] = f"{props.get('name', q)} ({dist:.1f} km)"
        except Exception:
            pass
    return found

def get_static_map_bytes(lat, lon, token):
    url = f'https://api.mapbox.com/styles/v1/mapbox/streets-v12/static/pin-l+e11d48({lon},{lat})/{lon},{lat},14,0/700x360?access_token={token}'
    try:
        r = requests.get(url, timeout=8)
        if r.ok: return r.content
    except Exception:
        pass
    return None

@st.cache_data(show_spinner=False, ttl=1800)
def fetch_area_busyness(lat, lon, radius_m=1500):
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ]
    query = f"""
    [out:json][timeout:20];
    (
      node["shop"](around:{radius_m},{lat},{lon});
      node["amenity"~"bank|atm|hospital|clinic|school|restaurant|cafe|pharmacy"](around:{radius_m},{lat},{lon});
      way["highway"~"primary|secondary|tertiary|residential"](around:{radius_m},{lat},{lon});
    );
    out tags;
    """
    headers = {"User-Agent": "HeroValueIQ-App/1.0"}
    for ep in endpoints:
        try:
            r = requests.post(ep, data={"data": query}, headers=headers, timeout=20)
            if r.status_code != 200:
                continue
            els = r.json().get("elements", [])
            shops, amenities, roads = 0, 0, 0
            for el in els:
                t = el.get("tags") or {}
                if "shop" in t: shops += 1
                elif "amenity" in t: amenities += 1
                elif "highway" in t: roads += 1
            raw_score = min(100, int(shops * 2.5 + amenities * 4 + roads * 0.8))
            if raw_score >= 70:
                tag = "High Demand / Booming 🔥"
            elif raw_score >= 40:
                tag = "Moderate / Developing 📈"
            else:
                tag = "Quiet / Early Stage 🌿"
            return {"score": raw_score, "tag": tag, "shops": shops, "amenities": amenities, "roads": roads}
        except Exception:
            pass
    return {"score": 0, "tag": "Data Busy (Try again)", "shops": 0, "amenities": 0, "roads": 0}

def dist_hike_from_text(lm_text, max_hike=15):
    if not lm_text:
        return 0, "None (>4km)"
    m = re.search(r"([0-9]+\.?[0-9]*)\s*km", str(lm_text))
    if not m:
        return 0, "Unknown"
    d = float(m.group(1))
    if d <= 1.0:
        return max_hike, f"{d:.1f} km (Very Close)"
    elif d <= 2.0:
        return round(max_hike * 0.65), f"{d:.1f} km (Near)"
    elif d <= 4.0:
        return round(max_hike * 0.35), f"{d:.1f} km (Moderate)"
    return 0, f"{d:.1f} km (Far)"

# --- ISRO Bhuvan Village Geocoding API ---
@st.cache_data(show_spinner=False, ttl=3600)
def fetch_bhuvan_villages(village_name, token):
    url = "https://bhuvan-app1.nrsc.gov.in/api/api_proximity/curl_village_geocode.php"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    params = {"village": village_name.strip(), "token": token.strip()}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=15)
        if r.status_code != 200:
            return [], f"HTTP {r.status_code}: {r.text[:200]}"
        data = r.json()
        if isinstance(data, list):
            return data, None
        return [], "Unexpected response format (token expire ho sakta hai)."
    except ValueError:
        return [], "JSON parse error — token expire ho gaya ho ya galat ho sakta hai."
    except Exception as e:
        return [], f"Connection error: {e}"

@st.cache_data(show_spinner=False, ttl=3600)
def fetch_bhuvan_city_mohalla(query_text, token):
    endpoints = [
        "https://bhuvan-app1.nrsc.gov.in/api/api_proximity/curl_city_geocode.php",
        "https://bhuvan-app1.nrsc.gov.in/api/api_proximity/curl_place_geocode.php",
        "https://bhuvan-app1.nrsc.gov.in/api/api_proximity/curl_locality_geocode.php",
    ]
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    q_clean = query_text.strip()
    param_sets = [
        {"city": q_clean, "token": token.strip()},
        {"locality": q_clean, "token": token.strip()},
        {"place": q_clean, "token": token.strip()},
        {"name": q_clean, "token": token.strip()},
    ]
    for url in endpoints:
        for params in param_sets:
            try:
                r = requests.get(url, params=params, headers=headers, timeout=12)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and len(data) > 0:
                        return data, None, url.split("/")[-1]
                    if isinstance(data, dict) and data.get("results"):
                        return data["results"], None, url.split("/")[-1]
            except Exception:
                pass
    return [], "City/Mohalla endpoint ne data nahi diya (ya token/account mein sirf Village API enabled hai).", None

# --- Overpass API Nearby Infrastructure ---
@st.cache_data(show_spinner=False, ttl=1800)
def fetch_overpass_infra(lat, lon, radius_m=2000):
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
    ]
    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="school"](around:{radius_m},{lat},{lon});
      way["amenity"="school"](around:{radius_m},{lat},{lon});
      node["amenity"="post_office"](around:{radius_m},{lat},{lon});
      way["amenity"="post_office"](around:{radius_m},{lat},{lon});
      way["highway"](around:{radius_m},{lat},{lon});
      way["building"](around:{radius_m},{lat},{lon});
    );
    out center 200;
    """
    headers = {"User-Agent": "HeroValueIQ-App/1.0 (contact: support@herovalueiq.local)"}
    last_err = None
    for ep in endpoints:
        try:
            r = requests.post(ep, data={"data": query}, headers=headers, timeout=25)
            if r.status_code != 200:
                last_err = f"{ep} -> HTTP {r.status_code}"
                continue
            payload = r.json()
            elements = payload.get("elements", [])
            schools, post_offices, roads, buildings_count = [], [], 0, 0
            for el in elements:
                tags = el.get("tags") or {}
                c_lat = el.get("lat") or (el.get("center") or {}).get("lat")
                c_lon = el.get("lon") or (el.get("center") or {}).get("lon")
                if tags.get("amenity") == "school":
                    schools.append({"name": tags.get("name", "School"), "lat": c_lat, "lon": c_lon})
                elif tags.get("amenity") == "post_office":
                    post_offices.append({"name": tags.get("name", "Post Office"), "lat": c_lat, "lon": c_lon})
                elif "highway" in tags:
                    roads += 1
                elif "building" in tags:
                    buildings_count += 1
            return {
                "schools": schools,
                "post_offices": post_offices,
                "roads_count": roads,
                "buildings_count": buildings_count,
                "endpoint": ep
            }, None
        except ValueError:
            last_err = f"{ep} -> Server busy (Invalid JSON)"
        except Exception as e:
            last_err = f"{ep} -> {e}"
    return None, last_err or "All Overpass servers busy"

# --- Folium Map Builder ---
def build_folium_map(lat, lon, label, popup_html, infra=None, radius_m=2000):
    carto_key = os.environ.get("CARTO_API_KEY", "").strip()
    if carto_key:
        tile_url = f"https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png?apikey={carto_key}"
        m = folium.Map(location=[lat, lon], zoom_start=14, tiles=tile_url, attr="CARTO", control_scale=True)
    else:
        m = folium.Map(location=[lat, lon], zoom_start=14, tiles="OpenStreetMap", control_scale=True)

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite View",
        overlay=False,
        control=True
    ).add_to(m)

    folium.Marker(
        location=[lat, lon],
        tooltip=label,
        popup=folium.Popup(popup_html, max_width=280),
        icon=folium.Icon(color="red", icon="home", prefix="fa")
    ).add_to(m)

    folium.Circle(
        location=[lat, lon],
        radius=radius_m,
        color="#0d9488",
        fill=True,
        fill_opacity=0.08,
        popup=f"{radius_m}m radius"
    ).add_to(m)

    if infra:
        for sc in infra.get("schools", []):
            if sc["lat"] and sc["lon"]:
                folium.Marker(
                    [sc["lat"], sc["lon"]],
                    tooltip=f"School: {sc['name']}",
                    icon=folium.Icon(color="blue", icon="graduation-cap", prefix="fa")
                ).add_to(m)
        for po in infra.get("post_offices", []):
            if po["lat"] and po["lon"]:
                folium.Marker(
                    [po["lat"], po["lon"]],
                    tooltip=f"Post Office: {po['name']}",
                    icon=folium.Icon(color="orange", icon="envelope", prefix="fa")
                ).add_to(m)

    folium.LayerControl().add_to(m)
    return m

# --- PDF Report Generators ---
def pdf_safe(val):
    s = hi_to_en(str(val or ""))
    s = s.replace("₹", "Rs. ")
    return s.encode("ascii", "ignore").decode("ascii").strip()

def build_hindi_safe_ipr_pdf(title_label, ddata):
    font_file = _ensure_hindi_font()
    pdf = FPDF()
    pdf.set_margins(10, 10, 10)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    W = 190
    if font_file:
        pdf.add_font("HindiFont", "", font_file)
        fn = "HindiFont"
    else:
        fn = "Helvetica"

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 24, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(fn, '', 13)
    pdf.set_xy(10, 6)
    pdf.cell(W, 7, 'Hero ValueIQ - India Property Register Report', ln=True)
    pdf.set_font(fn, '', 8.5)
    pdf.set_x(10)
    pdf.cell(W, 5, f'{str(title_label)[:80]} | Date: {datetime.now().strftime("%d-%b-%Y %H:%M")}', ln=True)

    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(10, 28)

    def _sm(text, h=5.0):
        pdf.set_x(10)
        txt = str(text).replace('\n', ' ')
        if not font_file:
            txt = pdf_safe(txt)
        pdf.multi_cell(W, h, txt)

    if isinstance(ddata, dict):
        pdf.set_font(fn, '', 10)
        pdf.set_fill_color(241, 245, 249)
        pdf.cell(W, 7, '1. Summary Details', ln=True, fill=True)
        pdf.set_font(fn, '', 9)
        for k, v in ddata.items():
            if not isinstance(v, (dict, list)) and v not in (None, ""):
                _sm(f"{str(k).replace('_', ' ').title()}: {v}")
        pdf.ln(2)
        sec = 2
        for k, v in ddata.items():
            if isinstance(v, list) and v:
                pdf.set_font(fn, '', 10)
                pdf.set_fill_color(241, 245, 249)
                pdf.cell(W, 7, f"{sec}. {str(k).replace('_', ' ').title()} ({len(v)} Records)", ln=True, fill=True)
                pdf.set_font(fn, '', 8.5)
                for idx_r, row in enumerate(v[:120], 1):
                    if isinstance(row, dict):
                        txt = " | ".join(f"{rk}: {rv}" for rk, rv in row.items() if rv not in (None, "", [], {}) and not isinstance(rv, (dict, list)))
                    else:
                        txt = str(row)
                    _sm(f"{idx_r}. {txt}", h=4.6)
                pdf.ln(2)
                sec += 1
    else:
        _sm(str(ddata))
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode('latin-1')

def build_valuation_pdf(
    loc_en, ward_en, dist_en, lat, lon, rate_label, length, width, unit,
    area_sqm, base_rate, metro_pct, nh_pct, land_label, land_pct, corner,
    eff_rate, fmv, lm, map_bytes, mkt_info=None
):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 26, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Helvetica', 'B', 15)
    pdf.set_xy(12, 7)
    pdf.cell(0, 8, 'Hero ValueIQ - Property Valuation Report', ln=True)

    pdf.set_text_color(15, 23, 42)
    pdf.set_y(32)
    pdf.set_font('Helvetica', 'B', 11)
    pdf.cell(0, 7, '1. Location & Coordinates', ln=True)
    pdf.set_font('Helvetica', '', 10)
    pdf.cell(0, 6, f'Locality: {pdf_safe(loc_en)}' + (f', {pdf_safe(ward_en)}' if ward_en else '') + f', {pdf_safe(dist_en)}', ln=True)
    pdf.cell(0, 6, f'Coordinates: Lat {lat:.6f}, Lon {lon:.6f} | Rate: {pdf_safe(rate_label)}', ln=True)

    pdf.ln(3)
    pdf.set_font('Helvetica', 'B', 11)
    pdf.cell(0, 7, '2. Area & Circle Rate Valuation', ln=True)
    pdf.set_font('Helvetica', '', 10)
    rows = [
        ('Dimensions', f'{length} x {width} ({unit})'),
        ('Area', f'{area_sqm:,.2f} sqm ({area_sqm/0.092903:,.1f} sqft)'),
        ('Base Circle Rate', f'Rs. {base_rate:,.0f} / sqm'),
        ('Adjustments', f'Metro +{metro_pct}% | NH +{nh_pct}% | {pdf_safe(land_label)} ({land_pct:+d}%) | Corner {"+10%" if corner else "0%"}'),
        ('Effective Circle Rate', f'Rs. {eff_rate:,.0f} / sqm'),
        ('Est. Circle Rate Value', f'Rs. {fmv/1e5:,.2f} Lakhs (Rs. {fmv:,.0f})'),
    ]
    for k, v in rows:
        pdf.set_fill_color(241, 245, 249)
        pdf.cell(65, 7, pdf_safe(k), border=1, fill=True)
        pdf.cell(120, 7, pdf_safe(v), border=1, ln=True)

    sec_no = 3
    if mkt_info:
        pdf.ln(3)
        pdf.set_font('Helvetica', 'B', 11)
        pdf.cell(0, 7, f'{sec_no}. Live Market Rate vs Circle Rate Comparison (99acres)', ln=True)
        pdf.set_font('Helvetica', '', 10)
        m_rows = [
            ('Source Locality', f"{pdf_safe(mkt_info.get('locality', ''))} ({mkt_info.get('count', 0)} listings)"),
            ('Live Market Median Rate', f"Rs. {mkt_info['med_sqft']:,.0f}/sqft | Rs. {mkt_info['med_sqm']:,.0f}/sqm"),
            ('Total Value (Circle Rate)', f"Rs. {fmv/1e5:,.2f} Lakhs"),
            ('Total Value (Market Rate)', f"Rs. {mkt_info['market_total']/1e5:,.2f} Lakhs"),
            ('Market Premium vs Circle', f"{mkt_info['premium_pct']:+.1f}% (Rs. {mkt_info['diff_val']/1e5:+,.2f} Lakhs)"),
        ]
        for k, v in m_rows:
            pdf.set_fill_color(224, 242, 254)
            pdf.cell(65, 7, pdf_safe(k), border=1, fill=True)
            pdf.cell(120, 7, pdf_safe(v), border=1, ln=True)
        sec_no += 1

    pdf.ln(3)
    pdf.set_font('Helvetica', 'B', 11)
    pdf.cell(0, 7, f'{sec_no}. Nearby Landmarks (within 4 km)', ln=True)
    pdf.set_font('Helvetica', '', 10)
    pdf.cell(0, 6, f"Metro: {pdf_safe(lm['metro']) or 'None'} | Highway: {pdf_safe(lm['highway']) or 'None'}", ln=True)
    pdf.cell(0, 6, f"Park: {pdf_safe(lm['park']) or 'None'} | Market: {pdf_safe(lm['market']) or 'None'}", ln=True)
    sec_no += 1

    if map_bytes:
        pdf.ln(4)
        pdf.set_font('Helvetica', 'B', 11)
        pdf.cell(0, 7, f'{sec_no}. Location Map View', ln=True)
        tmp_img = '/tmp/val_map.png'
        with open(tmp_img, 'wb') as f:
            f.write(map_bytes)
        pdf.image(tmp_img, x=12, y=pdf.get_y() + 1, w=185)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode('latin-1')

def build_bank_loan_pdf(loc_en, dist_en, fmv, haircut_pct, bank_val, ltv_pct, max_loan, downpayment, roi_pct, tenure_yrs, emi_val, note):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 24, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_xy(12, 7)
    pdf.cell(0, 8, 'Hero ValueIQ - Bank Loan / LTV Sheet', ln=True)

    pdf.set_text_color(15, 23, 42)
    pdf.set_y(32)
    pdf.set_font('Helvetica', '', 10)
    items = [
        ('Property', f'{pdf_safe(loc_en)}, {pdf_safe(dist_en)}'),
        ('Estimated Market Value', f'Rs. {fmv/1e5:,.2f} Lakhs'),
        (f'Haircut ({haircut_pct}%) -> Net Value', f'Rs. {bank_val/1e5:,.2f} Lakhs'),
        (f'Max Loan ({ltv_pct}% LTV)', f'Rs. {max_loan/1e5:,.2f} Lakhs'),
        ('Borrower Margin', f'Rs. {downpayment/1e5:,.2f} Lakhs'),
        (f'Monthly EMI ({roi_pct:.2f}%, {tenure_yrs} yrs)', f'Rs. {emi_val:,.0f} / month'),
        ('Note', pdf_safe(note)),
    ]
    for k, v in items:
        pdf.set_fill_color(241, 245, 249)
        pdf.cell(75, 7, pdf_safe(k), border=1, fill=True)
        pdf.cell(110, 7, pdf_safe(v), border=1, ln=True)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode('latin-1')

# --- Excel Auto-Discovery & Loading ---
def discover_excel_files():
    found = []
    for pat in ['/content/*.xlsx', '/content/*.xls', '/content/frontend/*.xlsx', '/content/frontend/*.xls']:
        for p in glob.glob(pat):
            if os.path.isfile(p) and not os.path.basename(p).startswith('~$') and p not in found:
                found.append(p)
    return sorted(found, key=os.path.getmtime, reverse=True)

@st.cache_data(show_spinner=False)
def parse_excel_source(source_key, up_bytes):
    xls = pd.ExcelFile(io.BytesIO(up_bytes)) if up_bytes is not None else pd.ExcelFile(source_key)
    sheet = 'Master_162_Localities' if 'Master_162_Localities' in xls.sheet_names else xls.sheet_names[0]
    df = pd.read_excel(xls, sheet_name=sheet).dropna(how='all').reset_index(drop=True)
    loc_col = next((c for c in df.columns if ('राजस्व ग्राम' in str(c) or 'मोहल्ले' in str(c) or any(k in str(c).lower() for k in ['loc', 'mohalla', 'mauja', 'place', 'village', 'colony']))), df.columns[1] if len(df.columns) > 1 else df.columns[0])
    ward_area_col = next((c for c in df.columns if 'सीमा' in str(c) or 'boundary' in str(c).lower()), None)
    dist_col = next((c for c in df.columns if any(k in str(c).lower() for k in ['dist', 'city', 'town', 'tehsil', 'district', 'जिला', 'तहसील'])), None)
    rate_cols = [c for c in df.columns if c != loc_col and ('दर' in str(c) or any(k in str(c).lower() for k in ['rate', 'price', 'value', 'amount', 'sqm']))]
    if not rate_cols:
        rate_cols = [c for c in df.columns if c != loc_col and df[c].apply(num_val).notna().sum() > 0]
    rate_data = {str(c).strip(): df[c].apply(num_val).fillna(25000.0) for c in rate_cols}
    if not rate_data:
        rate_data = {'Base Rate': pd.Series([25000.0]*len(df))}
    out = pd.DataFrame({
        'Location': df[loc_col].astype(str).str.strip(),
        'WardArea': df[ward_area_col].astype(str).str.strip() if ward_area_col else '',
        'District': df[dist_col].astype(str).str.strip() if dist_col else 'Lucknow',
    })
    for k, s in rate_data.items(): out[k] = s
    out = out[out['Location'].str.len() > 1].reset_index(drop=True)
    return out, sheet, list(rate_data.keys())

# --- IndiaPropertyRegister API Helper ---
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

# --- Sidebar Controls ---
with st.sidebar:
    st.markdown("### ⚙ API Tokens & Settings")
    mb_token = st.text_input("Mapbox Access Token", value=DEFAULT_MAPBOX_TOKEN, type="password")
    bhuvan_token = st.text_input(
        "ISRO Bhuvan Token (24h expiry)",
        value=DEFAULT_BHUVAN_TOKEN,
        type="password",
        help="Bhuvan token 24 ghante mein expire hota hai — naya token yahan paste karein."
    )
    scrappa_key = st.text_input(
        "Scrappa API Key (99acres Live)",
        value=DEFAULT_SCRAPPA_KEY,
        type="password",
        help="scrappa.co se mili API Key dalein (ya Render Env mein SCRAPPA_API_KEY set karein)."
    )

# --- Main Tabs ---
tab_val, tab_reg, tab_bank, tab_bhuvan = st.tabs([
    "🏠 Property Valuation & Map",
    "🏛️ Registry & Sale Deeds",
    "🏦 Bank / Loan Sheet",
    "🛰️ ISRO Bhuvan Village & Infra"
])

# ==========================================
# TAB 1: PROPERTY VALUATION & MAP
# ==========================================
with tab_val:
    if 'idx' not in st.session_state: st.session_state.idx = 0
    excel_files = discover_excel_files()
    c_up, c_prev, c_sel, c_next = st.columns([2.2, 0.5, 2.8, 0.5])
    with c_up:
        up = st.file_uploader("Upload Excel", type=['xlsx', 'xls'], label_visibility="collapsed")
    selected_excel = None
    if up is None and excel_files:
        selected_excel = st.sidebar.selectbox("Colab Excel File (Auto)", excel_files, format_func=os.path.basename)

    if up is not None:
        df, active_sheet, r_cols = parse_excel_source(up.name, up.getvalue())
        src_label = f"Uploaded: {up.name} ({active_sheet}, {len(df)} rows)"
    elif selected_excel is not None:
        df, active_sheet, r_cols = parse_excel_source(selected_excel, None)
        src_label = f"Auto-loaded: {os.path.basename(selected_excel)} ({active_sheet}, {len(df)} rows)"
    else:
        df = pd.DataFrame({
            'Location': ['Gomti Nagar', 'Hazratganj', 'Aliganj', 'Indira Nagar'],
            'WardArea': ['']*4, 'District': ['Lucknow']*4,
            'Base Rate': [34000.0, 58000.0, 32000.0, 29000.0]
        })
        r_cols = ['Base Rate']
        src_label = "Sample fallback (upload .xlsx in Colab or app)"

    locs = df['Location'].tolist()
    if st.session_state.idx >= len(locs): st.session_state.idx = 0
    with c_prev:
        if st.button("◀"): st.session_state.idx = (st.session_state.idx - 1) % len(locs); st.rerun()
    with c_next:
        if st.button("▶"): st.session_state.idx = (st.session_state.idx + 1) % len(locs); st.rerun()
    with c_sel:
        loc = st.selectbox("Location", locs, index=st.session_state.idx, label_visibility="collapsed")
        st.session_state.idx = locs.index(loc)

    row = df[df['Location'] == loc].iloc[0]
    default_dist = row['District'] if row['District'] and row['District'].lower() != 'nan' else 'Lucknow'
    ward_area_val = row['WardArea'] if 'WardArea' in row and row['WardArea'] and row['WardArea'].lower() != 'nan' else ''

    with st.sidebar:
        st.divider()
        st.caption(src_label)
        use_my_loc = st.toggle("📍 Use My Current Location (GPS)", value=False)
        gps_data = get_geolocation() if use_my_loc else None
        district = st.text_input("District / City", value=default_dist)
        rate_col_sel = st.selectbox("Rate Column (Excel)", r_cols)
        st.markdown("#### Plot / Ghar Area")
        unit = st.radio("Unit", ["Meter (m)", "Feet (ft)"], horizontal=True)
        length = st.number_input("Length", min_value=1.0, value=15.0, step=1.0)
        width = st.number_input("Width", min_value=1.0, value=10.0, step=1.0)
        raw_area = length * width
        area_sqm = raw_area if unit == "Meter (m)" else raw_area * 0.092903
        st.caption(f"Area: {area_sqm:,.2f} sqm ({area_sqm / 0.092903:,.1f} sqft)")

    if use_my_loc and gps_data and 'coords' in gps_data:
        lat = float(gps_data['coords']['latitude'])
        lon = float(gps_data['coords']['longitude'])
        src_info = f"My GPS Location: {reverse_mapbox(lat, lon, mb_token)}"
    else:
        lat, lon, src_info = resolve_lat_lon(loc, ward_area_val, district, mb_token)
        if use_my_loc: st.sidebar.info("Allow location permission in your browser to lock GPS.")

    lm = fetch_landmarks(lat, lon, mb_token)
    with st.sidebar:
        st.markdown("#### Nearby & Landscape Hike")
        has_metro = st.checkbox(f"Metro Nearby ({lm['metro'] or 'Not within 4km'})", value=bool(lm['metro']))
        metro_pct = st.slider("Metro Hike %", 0, 30, 10) if has_metro else 0
        has_nh = st.checkbox(f"National Highway ({lm['highway'] or 'Not within 4km'})", value=bool(lm['highway']))
        nh_pct = st.slider("Highway Hike %", 0, 30, 12) if has_nh else 0
        landscape = st.selectbox(
            "Landscape / Frontage",
            ["Standard Residential", "Park / Green Belt (+10%)", "River / Lake View (+15%)",
             "Commercial / Main Market (+20%)", "Low-lying / Narrow Lane (-10%)"]
        )
        corner = st.checkbox("Corner / 2 Roads (+10%)")

    base_rate = float(row[rate_col_sel])
    base_val = base_rate * area_sqm
    metro_add = base_val * (metro_pct / 100.0)
    nh_add = base_val * (nh_pct / 100.0)
    land_pct = {
        "Standard Residential": 0, "Park / Green Belt (+10%)": 10,
        "River / Lake View (+15%)": 15, "Commercial / Main Market (+20%)": 20,
        "Low-lying / Narrow Lane (-10%)": -10
    }[landscape]
    land_add = base_val * (land_pct / 100.0)
    corner_add = base_val * (0.10 if corner else 0.0)
    total_adj_pct = metro_pct + nh_pct + land_pct + (10 if corner else 0)
    eff_rate = base_rate * (1.0 + total_adj_pct / 100.0)
    fmv = base_val + metro_add + nh_add + land_add + corner_add
    loc_en = hi_to_en(clean_place(loc))
    ward_en = hi_to_en(clean_place(ward_area_val))
    dist_en = hi_to_en(clean_place(district)) or "Lucknow"

    auto_metro_pct, metro_dist_lbl = dist_hike_from_text(lm['metro'], max_hike=15)
    auto_nh_pct, nh_dist_lbl = dist_hike_from_text(lm['highway'], max_hike=12)

    with st.expander("🏗️ Building Construction, Floors & Age (Ghar ki Value Jodein)", expanded=False):
        cb1, cb2, cb3, cb4 = st.columns(4)
        with cb1:
            num_floors = st.number_input("Total Floors (तल्ले)", min_value=0, max_value=10, value=0, step=1, help="0 = Khali Plot, 1 = Ground, 2 = G+1")
        with cb2:
            bldg_age = st.number_input("Age (साल पुराना)", min_value=0, max_value=60, value=0, step=1)
        with cb3:
            const_qual = st.selectbox("Quality", ["Basic (₹1,300/sqft)", "Standard (₹1,700/sqft)", "Premium (₹2,200/sqft)"])
        with cb4:
            cov_pct = st.slider("Covered Area (%)", 50, 100, 80, step=5)

    const_rate_sqft = 1300 if "Basic" in const_qual else (1700 if "Standard" in const_qual else 2200)
    area_sqft = area_sqm / 0.092903
    gross_bldg_val = (area_sqft * (cov_pct / 100.0) * num_floors * const_rate_sqft) if num_floors > 0 else 0.0
    dep_pct = min(60, bldg_age * 1.2) if num_floors > 0 else 0.0
    net_bldg_val = gross_bldg_val * (1.0 - dep_pct / 100.0)

    smart_metro_pct = auto_metro_pct if has_metro else 0
    smart_nh_pct = auto_nh_pct if has_nh else 0
    smart_total_pct = smart_metro_pct + smart_nh_pct + land_pct + (10 if corner else 0)
    eff_rate = base_rate * (1.0 + smart_total_pct / 100.0)
    land_fmv = base_val * (1.0 + smart_total_pct / 100.0)
    fmv = land_fmv + net_bldg_val

    busy = fetch_area_busyness(lat, lon, radius_m=1500)
    bs1, bs2, bs3, bs4 = st.columns(4)
    bs1.metric("Area Busyness Score", f"{busy['score']} / 100", busy['tag'])
    bs2.metric("Shops (1.5km)", f"{busy['shops']}")
    bs3.metric("Amenities (Bank/Hosp/Sch)", f"{busy['amenities']}")
    bs4.metric("Net Building Value", f"₹{net_bldg_val/1e5:,.2f} Lakhs", f"-{dep_pct:.0f}% dep" if num_floors > 0 else "Empty Plot")

    st.caption(f"📍 Per-km Auto Hike -> Metro: {metro_dist_lbl} (+{smart_metro_pct}%) | Highway: {nh_dist_lbl} (+{smart_nh_pct}%)")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Location", "My GPS" if (use_my_loc and gps_data and 'coords' in gps_data) else loc)
    m2.metric("Area (sqm)", f"{area_sqm:,.2f}")
    m3.metric("Effective Rate", f"₹{eff_rate:,.0f}/sqm", f"{total_adj_pct:+d}% vs base ₹{base_rate:,.0f}")
    m4.metric("Estimated Value", f"₹{fmv/1e5:,.2f} Lakhs")

    st.markdown("### What shaped the price?")
    b_df = pd.DataFrame([
        {"Factor": f"Base Rate ({rate_col_sel})", "Impact (%)": "Base", "Impact (₹ Lakhs)": round(base_val / 1e5, 2)},
        {"Factor": "Metro Proximity", "Impact (%)": f"+{metro_pct}%", "Impact (₹ Lakhs)": round(metro_add / 1e5, 2)},
        {"Factor": "National Highway", "Impact (%)": f"+{nh_pct}%", "Impact (₹ Lakhs)": round(nh_add / 1e5, 2)},
        {"Factor": f"Landscape ({landscape.split(' (')[0]})", "Impact (%)": f"{land_pct:+d}%", "Impact (₹ Lakhs)": round(land_add / 1e5, 2)},
        {"Factor": "Corner / 2 Roads", "Impact (%)": "+10%" if corner else "0%", "Impact (₹ Lakhs)": round(corner_add / 1e5, 2)},
    ])
    c_tbl, c_bar = st.columns([1.2, 1.0])
    with c_tbl: st.dataframe(b_df, use_container_width=True, hide_index=True)
    with c_bar: st.bar_chart(b_df.set_index("Factor")["Impact (₹ Lakhs)"], height=220, horizontal=True)

    l1, l2, l3, l4 = st.columns(4)
    l1.info(f"🚇 Metro: {lm['metro'] or 'None (<4km)'}")
    l2.info(f"🛣️ Highway: {lm['highway'] or 'None (<4km)'}")
    l3.info(f"🌳 Park: {lm['park'] or 'None (<4km)'}")
    l4.info(f"🏬 Market: {lm['market'] or 'None (<4km)'}")

    # --- Live 99acres Market Rate Comparison (from Tab 2 Scrappa Data) ---
    mkt_info = None
    if "scrappa_market_data" in st.session_state:
        _sp = st.session_state["scrappa_market_data"]
        _sdf = parse_scrappa_properties(_sp)
        if not _sdf.empty:
            _vr = _sdf["Rate (₹/sqft)"].dropna()
            if not _vr.empty:
                _msqft = float(_vr.median())
                _msqm = _msqft * 10.7639
                _mtotal = _msqm * area_sqm
                _diff = _mtotal - fmv
                _prem = ((_mtotal - fmv) / fmv * 100.0) if fmv > 0 else 0.0
                mkt_info = {
                    "locality": _sdf["Locality"].dropna().iloc[0] if not _sdf["Locality"].dropna().empty else loc_en,
                    "count": _sp.get("data", {}).get("count", len(_sdf)),
                    "med_sqft": _msqft,
                    "med_sqm": _msqm,
                    "market_total": _mtotal,
                    "diff_val": _diff,
                    "premium_pct": _prem,
                }

    if mkt_info:
        st.markdown("### 🏙️ Circle Rate vs Live Market Rate (99acres)")
        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("Circle Rate Value", f"₹{fmv/1e5:,.2f} Lakhs", f"₹{eff_rate:,.0f}/sqm")
        mc2.metric("Live Market Value", f"₹{mkt_info['market_total']/1e5:,.2f} Lakhs", f"₹{mkt_info['med_sqm']:,.0f}/sqm")
        mc3.metric("Market Premium", f"{mkt_info['premium_pct']:+.1f}%", f"₹{mkt_info['diff_val']/1e5:+,.2f} Lakhs")
    else:
        st.info("💡 Live Market Rate तुलना के लिए Tab 2 में जाकर एक बार **Fetch Live 99acres Market Rates** दबाएँ — वह डेटा अपने आप यहाँ और PDF रिपोर्ट में आ जाएगा।")

    map_bytes = get_static_map_bytes(lat, lon, mb_token)
    pdf_bytes = build_valuation_pdf(
        loc_en, ward_en, dist_en, lat, lon, rate_col_sel, length, width, unit,
        area_sqm, base_rate, metro_pct, nh_pct, landscape, land_pct, corner,
        eff_rate, fmv, lm, map_bytes, mkt_info=mkt_info
    )
    st.download_button(
        "📄 Download Valuation Report (PDF with Map)",
        data=pdf_bytes, file_name=f"Valuation_{loc_en.replace(' ', '_')}.pdf",
        mime="application/pdf", type="primary", use_container_width=True
    )

    st.code(f"{loc_en}, {ward_en}, {dist_en} | Lat: {lat:.6f}, Lon: {lon:.6f} | {src_info}")

    f_map_val = build_folium_map(
        lat, lon, loc_en,
        f"<b>{loc_en}</b><br>Rate: ₹{eff_rate:,.0f}/sqm<br>Est: ₹{fmv/1e5:,.2f} Lakhs"
    )
    st_folium(f_map_val, width=None, height=380, returned_objects=[])

# ==========================================
# TAB 2: REGISTRY & SALE DEEDS (5 MODES + HINDI PDF + REAL MARKET RATE + 99ACRES LIVE)
# ==========================================
with tab_reg:
    st.subheader("🏛️ India Property Register (खसरा • खतौनी • सर्कल रेट • मालिक • बिकी ज़मीन)")
    st.caption("क्रेडिट बचाने के लिए API कॉल केवल तभी होगी जब आप Search / Load बटन दबाएंगे।")

    mode = st.radio(
        "क्या निकालना है?",
        [
            "1️⃣ गाँव से पूरा रिकॉर्ड (Circle Rate + Deeds + Cases)",
            "2️⃣ खसरा / प्लॉट नंबर से डायरेक्ट (1-Call Lookup)",
            "3️⃣ व्यक्ति के नाम से (Owner Name Search)",
            "4️⃣ रजिस्ट्री पार्टी के नाम से (Sale Deeds Search)",
            "5️⃣ शहरी (Urban) — 1-Tap प्रॉपर्टी / हाउस टैक्स ID (PTIN)"
        ],
        horizontal=False,
        key="ipr_mode_sel"
    )

    if mode.startswith("1"):
        vc1, vc2 = st.columns([2.2, 1])
        with vc1:
            vq = st.text_input("गाँव का नाम + जिला / राज्य", value="", placeholder="जैसे: Rampur Jaunpur UP", key="ipr_vq")
        with vc2:
            st.write("")
            btn_vs = st.button("🔍 गाँव खोजें", use_container_width=True, type="primary", key="btn_ipr_vs")

        if btn_vs and vq.strip():
            with st.spinner("सही LGD कोड के साथ गाँव खोज रहे हैं..."):
                st.session_state["ipr_v_search"] = _ipr_get("/api/v1/search", {"q": vq.strip(), "limit": 20})

        if "ipr_v_search" in st.session_state:
            sres = st.session_state["ipr_v_search"]
            if not sres["ok"]:
                st.error(sres["error"])
            else:
                villages = sres["data"].get("villages", [])
                if not villages:
                    st.warning("कोई गाँव नहीं मिला। जिला/राज्य साथ लिखकर फिर से खोजें।")
                else:
                    v_map = {}
                    rows = []
                    for v in villages:
                        lgd = v.get("lgd")
                        name = v.get("name", "")
                        tehsil = v.get("tehsil", "")
                        dist = v.get("district", "")
                        state = v.get("state", "")
                        rows.append({"Village": name, "Tehsil": tehsil, "District": dist, "State": state, "LGD": lgd})
                        if lgd:
                            v_map[f"{name} — {tehsil}, {dist}, {state} (LGD: {lgd})"] = lgd

                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                    sel_v = st.selectbox("अपना गाँव चुनें (LGD के साथ):", list(v_map.keys()), key="ipr_sel_lgd")
                    lgd_code = v_map[sel_v]

                    ac1, ac2, ac3, ac4 = st.columns(4)
                    with ac1:
                        if st.button("💰 सर्कल रेट", use_container_width=True):
                            st.session_state["ipr_out"] = ("Circle Rates - " + sel_v, _ipr_get(f"/api/v1/village/{lgd_code}/rates"))
                    with ac2:
                        if st.button("📜 बिकी ज़मीन (Deeds)", use_container_width=True):
                            st.session_state["ipr_out"] = ("Village Deeds - " + sel_v, _ipr_get(f"/api/v1/village/{lgd_code}/deeds"))
                    with ac3:
                        if st.button("🔁 दाखिल-खारिज (Mutations)", use_container_width=True):
                            st.session_state["ipr_out"] = ("Mutations - " + sel_v, _ipr_get(f"/api/v1/village/{lgd_code}/mutations"))
                    with ac4:
                        if st.button("⚖️ कोर्ट केस (RCCMS)", use_container_width=True):
                            st.session_state["ipr_out"] = ("Revenue Cases - " + sel_v, _ipr_get(f"/api/v1/village/{lgd_code}/revenue-cases"))

                    kc1, kc2 = st.columns([2, 1])
                    with kc1:
                        khata_no = st.text_input("खतौनी / खाता नंबर", value="", placeholder="जैसे: 00125", key="ipr_khata_in")
                    with kc2:
                        st.write("")
                        if st.button("📖 खतौनी निकालें", use_container_width=True) and khata_no.strip():
                            st.session_state["ipr_out"] = (f"Khata {khata_no} - {sel_v}", _ipr_get(f"/api/v1/village/{lgd_code}/khata", {"no": khata_no.strip()}))

    elif mode.startswith("2"):
        pc1, pc2, pc3, pc4 = st.columns([1.6, 1.1, 0.8, 1])
        with pc1:
            p_vil = st.text_input("गाँव का नाम (या LGD)", value="", placeholder="गाँव का नाम", key="ipr_p_vil")
        with pc2:
            p_dist = st.text_input("जिला", value="", placeholder="जैसे: Jaunpur", key="ipr_p_dist")
        with pc3:
            p_state = st.text_input("राज्य", value="", placeholder="जैसे: UP", key="ipr_p_state")
        with pc4:
            p_no = st.text_input("खसरा / गटा नं.", value="", placeholder="जैसे: 123", key="ipr_p_no")

        if st.button("🚀 1-Call में पूरी खसरा-खतौनी + मालिक + रेट निकालें", type="primary", use_container_width=True) and p_vil.strip() and p_no.strip():
            params = {"village": p_vil.strip(), "plot": p_no.strip()}
            if p_dist.strip(): params["district"] = p_dist.strip()
            if p_state.strip(): params["state"] = p_state.strip()
            with st.spinner("एक ही कॉल में पूरा रिकॉर्ड ला रहे हैं..."):
                st.session_state["ipr_out"] = (f"Plot {p_no} - {p_vil}", _ipr_get("/api/v1/plot/lookup", params))

    elif mode.startswith("3"):
        oc1, oc2 = st.columns([2.2, 1])
        with oc1:
            o_name = st.text_input("व्यक्ति का नाम (3+ अक्षर)", value="", placeholder="जैसे: Ram Kumar", key="ipr_o_name")
        with oc2:
            o_state = st.text_input("State (UP के लिए 9)", value="", placeholder="जैसे: 9 या UP", key="ipr_o_state")
        if st.button("👤 नाम से खसरा/खतौनी खोजें", type="primary", use_container_width=True) and len(o_name.strip()) >= 3:
            params = {"name": o_name.strip(), "limit": 50}
            if o_state.strip(): params["state"] = o_state.strip()
            with st.spinner("नाम से सभी प्लॉट और प्रॉपर्टी खोज रहे हैं..."):
                st.session_state["ipr_out"] = (f"Owner Search - {o_name}", _ipr_get("/api/v1/owners/search", params))

    elif mode.startswith("4"):
        dc1, dc2 = st.columns([2.2, 1])
        with dc1:
            d_name = st.text_input("खरीदार / विक्रेता का नाम (4+ अक्षर)", value="", placeholder="जैसे: Ramesh Kumar", key="ipr_d_name")
        with dc2:
            d_state = st.text_input("State (UP के लिए 9)", value="", placeholder="जैसे: 9 या UP", key="ipr_d_state")
        if st.button("📜 रजिस्ट्री / बिकी ज़मीन खोजें", type="primary", use_container_width=True) and len(d_name.strip()) >= 4:
            params = {"name": d_name.strip(), "limit": 50}
            if d_state.strip(): params["state"] = d_state.strip()
            with st.spinner("बिकी/खरीदी गई रजिस्ट्री खोज रहे हैं..."):
                st.session_state["ipr_out"] = (f"Deeds Party - {d_name}", _ipr_get("/api/v1/deeds/search", params))

    else:
        u1, u2 = st.columns([1.8, 1])
        with u1:
            u_tax = st.text_input("Property ID / House Tax / PTIN No.", value="", placeholder="जैसे: 1010132899", key="ipr_u_tax_main")
        with u2:
            u_state = st.text_input("राज्य कोड (UP=9)", value="9", placeholder="9", key="ipr_u_state_main")
        if st.button("🚀 1-Tap शहरी प्रॉपर्टी डिटेल निकालें (₹0.40)", type="primary", use_container_width=True, key="btn_ipr_urban_main") and u_tax.strip():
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
                try:
                    import importlib, ipr_khatauni_pdf
                    importlib.reload(ipr_khatauni_pdf)
                    pdf_b = ipr_khatauni_pdf.build_stylish_khatauni_pdf(lbl, ddata)
                except Exception:
                    pdf_b = build_hindi_safe_ipr_pdf(lbl, ddata)
                safe_fn = "".join(c if c.isalnum() else "_" for c in lbl)[:45]
                st.download_button(
                    "📄 Download Full Report (PDF)",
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

            with st.expander("Raw JSON Response", expanded=False):
                st.json(ddata)

    # --- Real Market Rate & Loading (Nearby Sale Deeds) ---
    st.divider()
    st.subheader("📊 Real Market Rate & Loading (Nearby Sale Deeds)")

    _auto_lgd = ""
    _auto_area = 100.0
    if "ipr_out" in st.session_state and st.session_state["ipr_out"][1].get("ok"):
        _d = st.session_state["ipr_out"][1].get("data")
        if isinstance(_d, dict):
            _vil = _d.get("village")
            if isinstance(_vil, dict):
                _auto_lgd = str(_vil.get("lgd", ""))
            if _d.get("area_sqm"):
                try:
                    _auto_area = float(_d.get("area_sqm"))
                except Exception:
                    _auto_area = 100.0

    _mc1, _mc2, _mc3 = st.columns([1.4, 1, 1])
    with _mc1:
        _lgd_in = st.text_input("गाँव का LGD कोड", value=_auto_lgd, placeholder="जैसे: 199502", key="mkt_lgd_in")
    with _mc2:
        _circle_in = st.number_input("Base Circle Rate (₹/Sqm)", value=0.0, min_value=0.0, step=100.0, key="mkt_circle_in")
    with _mc3:
        _area_in = st.number_input("Plot Area (Sqm)", value=_auto_area, min_value=1.0, step=10.0, key="mkt_area_in")

    if st.button("🚀 Fetch Real Market Rate from Nearby Sales (Deeds)", type="primary", use_container_width=True, key="btn_mkt_deeds"):
        if not _lgd_in.strip():
            st.warning("पहले गाँव का LGD कोड डालें (ऊपर खतौनी/गाँव सर्च करने पर अपने-आप आ जाता है)।")
        else:
            with st.spinner("आसपास की रजिस्ट्री (Deeds) निकालकर मार्केट रेट बना रहे हैं..."):
                _resp = _ipr_get(f"/api/v1/village/{_lgd_in.strip()}/deeds")
                if not _resp.get("ok"):
                    st.error(_resp.get("error", "API Error"))
                else:
                    _raw = _resp.get("data")
                    _rows = _raw.get("deeds") or _raw.get("records") or _raw.get("results") or [] if isinstance(_raw, dict) else (_raw if isinstance(_raw, list) else [])
                    _rates, _valid = [], []
                    for _r in _rows:
                        if not isinstance(_r, dict):
                            continue
                        _v = _r.get("consideration") or _r.get("sale_value") or _r.get("market_value") or _r.get("amount") or _r.get("value") or 0
                        _a = _r.get("area_sqm") or _r.get("area") or _r.get("land_area") or 0
                        try:
                            _v = float(str(_v).replace(",", "").strip())
                            _a = float(str(_a).replace(",", "").strip())
                        except Exception:
                            continue
                        if _v > 10000 and _a > 1:
                            _rsqm = _v / _a
                            _rates.append(_rsqm)
                            _valid.append({
                                "Date": _r.get("reg_date") or _r.get("date") or "-",
                                "Plot/Khata": _r.get("plot_no") or _r.get("khata_no") or "-",
                                "Area (Sqm)": round(_a, 2),
                                "Sale Value (₹)": round(_v),
                                "Rate (₹/Sqm)": round(_rsqm),
                                "Rate (₹/Sqft)": round(_rsqm / 10.7639),
                            })
                    if _rates:
                        _med = statistics.median(_rates)
                        st.session_state["mkt_result"] = {
                            "source": f"Real Registered Deeds ({len(_rates)} sales)",
                            "market_rate_sqm": round(_med),
                            "market_rate_sqft": round(_med / 10.7639),
                            "min_rate_sqm": round(min(_rates)),
                            "max_rate_sqm": round(max(_rates)),
                            "sample_deeds": _valid,
                        }
                    else:
                        _est = float(_circle_in) * 1.8 if _circle_in else 0.0
                        st.session_state["mkt_result"] = {
                            "source": "Estimated (Circle Rate × 1.8x — no priced deeds found)",
                            "market_rate_sqm": round(_est),
                            "market_rate_sqft": round(_est / 10.7639),
                            "min_rate_sqm": 0,
                            "max_rate_sqm": 0,
                            "sample_deeds": [],
                        }

    if "mkt_result" in st.session_state:
        _res = st.session_state["mkt_result"]
        st.caption(f"स्रोत: **{_res['source']}**")
        _mm1, _mm2, _mm3 = st.columns(3)
        _mm1.metric("Market Rate (₹/Sqm)", f"₹{_res['market_rate_sqm']:,}")
        _mm2.metric("Market Rate (₹/Sqft)", f"₹{_res['market_rate_sqft']:,}")
        _mm3.metric("Range (Min – Max)", f"₹{_res['min_rate_sqm']:,} – ₹{_res['max_rate_sqm']:,}" if _res["min_rate_sqm"] else "-")

        st.markdown("**⚙️ Market-Rate Loading Adjustments (%)**")
        _ll1, _ll2, _ll3, _ll4 = st.columns(4)
        _c_plot = _ll1.checkbox("Corner Plot (+10%)", key="ld_corner_in")
        _m_road = _ll2.checkbox("Main Road (+15%)", key="ld_road_in")
        _p_face = _ll3.checkbox("Park Facing (+5%)", key="ld_park_in")
        _extra = _ll4.number_input("Extra Loading (%)", value=0.0, min_value=-30.0, max_value=50.0, step=1.0, key="ld_extra_in")

        _tot_pct = (10 if _c_plot else 0) + (15 if _m_road else 0) + (5 if _p_face else 0) + _extra
        _base_mval = _res["market_rate_sqm"] * _area_in
        _loaded_mval = _base_mval * (1 + _tot_pct / 100.0)
        _circ_val = _circle_in * _area_in

        _vv1, _vv2, _vv3 = st.columns(3)
        _vv1.metric("Circle Rate Value", f"₹{round(_circ_val):,}")
        _vv2.metric("Base Market Value", f"₹{round(_base_mval):,}")
        _vv3.metric(f"Final Loaded Value ({_tot_pct:+.1f}%)", f"₹{round(_loaded_mval):,}")

        if _res["sample_deeds"]:
            st.markdown(f"**Comparable Sale Deeds ({len(_res['sample_deeds'])} Records)**")
            st.dataframe(pd.DataFrame(_res["sample_deeds"]), use_container_width=True, hide_index=True)

    # --- LIVE MARKET PRICE VS CIRCLE RATE (99ACRES VIA SCRAPPA) ---
    st.divider()
    st.subheader("🏙️ Live Market Price vs Circle Rate (99acres via Scrappa)")

    _sc1, _sc2, _sc3 = st.columns([2, 2, 1])
    with _sc1:
        _scr_city = st.text_input("City", value=dist_en or "Lucknow", key="scr_city_in")
    with _sc2:
        _scr_loc = st.text_input("Locality / Mohalla", value="Gomti Nagar Extension", key="scr_loc_in")
    with _sc3:
        _scr_mode = st.selectbox("Listing Type", ["all", "plots"], key="scr_mode_in")

    _scr_slug = make_99acres_slug(_scr_loc, _scr_city, _scr_mode)
    st.caption(f"99acres Slug: `{_scr_slug}` (1 credit / request)")

    if st.button("🔎 Fetch Live 99acres Market Rates", type="primary", use_container_width=True, key="btn_scr_fetch"):
        if not scrappa_key.strip():
            st.warning("Sidebar mein Scrappa API Key dalein (ya Render Environment mein SCRAPPA_API_KEY set karein).")
        else:
            with st.spinner("99acres se live listings aur ₹/Sqft rates la rahe hain..."):
                try:
                    _scr_resp = fetch_scrappa_99acres(scrappa_key, _scr_slug, page=1)
                    st.session_state["scrappa_market_data"] = _scr_resp
                except Exception as _se:
                    st.error(f"Scrappa API Error: {_se}")

    if "scrappa_market_data" in st.session_state:
        _s_payload = st.session_state["scrappa_market_data"]
        _s_df = parse_scrappa_properties(_s_payload)
        _s_total = _s_payload.get("data", {}).get("count", len(_s_df))

        if not _s_df.empty:
            _valid_rates = _s_df["Rate (₹/sqft)"].dropna()
            if not _valid_rates.empty:
                _med_sqft = float(_valid_rates.median())
                _med_sqm = _med_sqft * 10.7639
                _sm1, _sm2, _sm3, _sm4 = st.columns(4)
                _sm1.metric("Total Listings", f"{_s_total:,}")
                _sm2.metric("Market Median (₹/sqft)", f"₹{_med_sqft:,.0f}")
                _sm3.metric("Market Median (₹/sqm)", f"₹{_med_sqm:,.0f}")

                _compare_circle = _circle_in if _circle_in > 0 else base_rate
                if _compare_circle and _compare_circle > 0:
                    _prem_pct = ((_med_sqm - _compare_circle) / _compare_circle) * 100
                    _sm4.metric("vs Circle Rate", f"₹{_compare_circle:,.0f}/sqm", delta=f"{_prem_pct:+.1f}% Premium")
                else:
                    _sm4.metric("Min–Max (₹/sqft)", f"₹{_valid_rates.min():,.0f}–₹{_valid_rates.max():,.0f}")

            st.dataframe(_s_df, use_container_width=True, hide_index=True)
        else:
            st.info("Is slug ke liye koi listing nahi mili. Locality ya City ka naam check karein.")

# ==========================================
# TAB 3: BANK / LOAN SHEET
# ==========================================
with tab_bank:
    st.markdown("### 🏦 Bank / Loan Sheet (Uses Current Valuation Data)")
    st.caption(f"Selected Property: **{loc_en}, {dist_en}** | Estimated Market Value: **₹{fmv/1e5:,.2f} Lakhs**")
    col_bank_in, col_bank_out = st.columns([1.1, 1.2])
    with col_bank_in:
        hc_pct = st.slider("Haircut (%)", 0, 30, 10, step=1)
        rbi_auto_ltv = 90 if fmv <= 30e5 else (80 if fmv <= 75e5 else 75)
        st.caption(f"RBI Max LTV Slab (for ₹{fmv/1e5:,.2f}L): **{rbi_auto_ltv}%** (Stamp Duty excluded)")
        ltv_p = st.slider("LTV (%)", 50, 90, rbi_auto_ltv, step=5)
        roi_p = st.number_input("Interest Rate (% p.a.)", min_value=6.0, max_value=20.0, value=8.75, step=0.25)
        ten_y = st.number_input("Tenure (Years)", min_value=1, max_value=30, value=15, step=1)
        b_note = st.text_input("Bank Note", value="Subject to site & legal verification.")
    with col_bank_out:
        b_val = fmv * (1.0 - hc_pct / 100.0)
        m_loan = b_val * (ltv_p / 100.0)
        d_pay = max(0.0, fmv - m_loan)
        rm = (roi_p / 100.0) / 12.0
        nm = int(ten_y) * 12
        emi_v = (m_loan * rm * ((1 + rm) ** nm)) / (((1 + rm) ** nm) - 1) if (m_loan > 0 and rm > 0 and nm > 0) else 0.0

        k1, k2 = st.columns(2)
        k1.metric("Net Bank Value", f"₹{b_val/1e5:,.2f} Lakhs", f"-{hc_pct}% haircut")
        k2.metric("Max Loan (LTV)", f"₹{m_loan/1e5:,.2f} Lakhs", f"{ltv_p}% LTV")
        k3, k4 = st.columns(2)
        k3.metric("Margin / Downpayment", f"₹{d_pay/1e5:,.2f} Lakhs")
        k4.metric("Est. Monthly EMI", f"₹{emi_v:,.0f}/mo")

        if "narrow" in landscape.lower() or "low-lying" in landscape.lower() or hc_pct >= 15:
            st.warning("⚠️ Check approach road / haircut before sanction.")

        bank_pdf = build_bank_loan_pdf(
            loc_en, dist_en, fmv, hc_pct, b_val, ltv_p, m_loan, d_pay, roi_p, ten_y, emi_v, b_note
        )
        st.download_button(
            "📑 Download Bank Loan PDF",
            data=bank_pdf, file_name=f"Bank_Loan_{loc_en.replace(' ', '_')}.pdf",
            mime="application/pdf", use_container_width=True
        )

# ==========================================
# TAB 4: ISRO BHUVAN VILLAGE + OVERPASS INFRA
# ==========================================
with tab_bhuvan:
    st.markdown("### 🛰 ISRO Bhuvan Geocoding (Village & City/Mohalla) + Nearby Infrastructure")
    b_mode = st.radio("Bhuvan Search Type", ["Village (Census)", "City / Mohalla (Urban)"], horizontal=True)
    col_v, col_d, col_r = st.columns([2, 1.5, 1])
    with col_v:
        q_label = "Village Name" if b_mode == "Village (Census)" else "City / Mohalla / Locality Name"
        q_default = "Aruawan" if b_mode == "Village (Census)" else "Gomti Nagar"
        v_name = st.text_input(q_label, value=q_default, placeholder="e.g. Aruawan or Gomti Nagar")
    with col_d:
        d_filter = st.text_input("District / City Filter", value="Jaunpur" if b_mode == "Village (Census)" else "Lucknow")
    with col_r:
        radius_m = st.number_input("Infra Radius (m)", min_value=500, max_value=5000, value=2000, step=500)

    if v_name.strip():
        if b_mode == "Village (Census)":
            items, err = fetch_bhuvan_villages(v_name, bhuvan_token)
            api_used = "curl_village_geocode.php"
        else:
            items, err, api_used = fetch_bhuvan_city_mohalla(f"{v_name} {d_filter}".strip(), bhuvan_token)

        if err:
            st.warning(f"Bhuvan Info: {err}")
        if not items:
            f_lat, f_lon, f_src = resolve_lat_lon(v_name, "", d_filter or "Lucknow", mb_token)
            st.info(f"Fallback Geocoder used ({f_src}) -> Lat: {f_lat:.4f}, Lon: {f_lon:.4f}")
            with st.spinner(f"{radius_m}m radius mein Schools, Post Offices, Roads & Buildings fetch ho rahe hain..."):
                infra, o_err = fetch_overpass_infra(f_lat, f_lon, int(radius_m))
            infra_data = None if o_err else infra
            if o_err:
                st.warning(f"Overpass server warning: {o_err}")
            else:
                i1, i2, i3, i4 = st.columns(4)
                i1.info(f"🏫 Schools: {len(infra['schools'])}")
                i2.info(f"📮 Post Offices: {len(infra['post_offices'])}")
                i3.info(f"🛣️ Roads (Ways): {infra['roads_count']}")
                i4.info(f"🏠 Buildings: {infra['buildings_count']}")
            f_map_bhuvan = build_folium_map(
                f_lat, f_lon, f"{v_name} ({d_filter})",
                f"<b>{v_name}</b><br>{d_filter}<br>Lat: {f_lat:.4f}, Lon: {f_lon:.4f}",
                infra=infra_data, radius_m=int(radius_m)
            )
            st_folium(f_map_bhuvan, width=None, height=480, returned_objects=[])
        else:
            filtered = [
                v for v in items
                if not d_filter.strip()
                or d_filter.strip().lower() in str(v.get("dist_name", v.get("district", v.get("city", "")))).lower()
            ]
            if not filtered:
                st.info(f"Filter '{d_filter}' mein exact match nahi mila — sabhi {len(items)} results dikha rahe hain.")
                filtered = items

            options = [
                f"{v.get('name') or v.get('city_name') or v.get('locality') or v_name} | "
                f"{v.get('tehs_name', '')}, {v.get('dist_name', v.get('city', d_filter))} "
                f"[ID: {v.get('vid') or v.get('id') or idx}]"
                for idx, v in enumerate(filtered)
            ]
            sel_idx = st.selectbox(
                f"Matching Places ({len(filtered)} found via {api_used}) — Exact chunein:",
                range(len(options)),
                format_func=lambda i: options[i]
            )
            chosen = filtered[sel_idx]
            v_lat = float(chosen.get("latitude") or chosen.get("lat") or 26.8467)
            v_lon = float(chosen.get("longitude") or chosen.get("lon") or 80.9462)

            if b_mode == "Village (Census)":
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric("Households", chosen.get("no_hh", "-"))
                c2.metric("Total Pop", chosen.get("tot_p", "-"))
                c3.metric("Male / Female", f"{chosen.get('tot_m', '-')} / {chosen.get('tot_f', '-')}")
                c4.metric("Literate (M/F)", f"{chosen.get('m_lit', '-')} / {chosen.get('f_lit', '-')}")
                c5.metric("Tehsil / Dist", f"{chosen.get('tehs_name', '-')} / {chosen.get('dist_name', '-')}")
            else:
                c1, c2, c3 = st.columns(3)
                c1.metric("Place / Mohalla", chosen.get("name") or v_name)
                c2.metric("District / City", chosen.get("dist_name") or chosen.get("city") or d_filter)
                c3.metric("Coordinates", f"{v_lat:.4f}, {v_lon:.4f}")

            with st.spinner(f"{radius_m}m radius mein Schools, Post Offices, Roads & Buildings fetch ho rahe hain..."):
                infra, o_err = fetch_overpass_infra(v_lat, v_lon, int(radius_m))

            if o_err:
                st.warning(f"Overpass server warning: {o_err}")
                infra_data = None
            else:
                infra_data = infra
                i1, i2, i3, i4 = st.columns(4)
                i1.info(f"🏫 Schools: {len(infra['schools'])}")
                i2.info(f"📮 Post Offices: {len(infra['post_offices'])}")
                i3.info(f"🛣️ Roads (Ways): {infra['roads_count']}")
                i4.info(f"🏠 Buildings: {infra['buildings_count']}")

            popup_html = (
                f"<b>{chosen.get('name') or v_name}</b><br>"
                f"District/City: {chosen.get('dist_name') or chosen.get('city') or d_filter}<br>"
                f"Lat: {v_lat:.4f}, Lon: {v_lon:.4f}"
            )
            f_map_bhuvan = build_folium_map(
                v_lat, v_lon, chosen.get("name") or v_name,
                popup_html, infra=infra_data, radius_m=int(radius_m)
            )
            st_folium(f_map_bhuvan, width=None, height=480, returned_objects=[])
