from __future__ import annotations

from datetime import datetime
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
import io

import pandas as pd
import streamlit as st

from src.config import (
    BIOCHAR_VIEW,
    CA_CONTENT_PATH,
    CA_VIEW,
    CARBON_VIEW,
    CITATION_FORMAT_EXAMPLE,
    COMPOST_VIEW,
    CREATOR_ONLY_SUBPANELS,
    CREATOR_PASSWORD,
    DATA_CONTRIBUTION_PANEL,
    DEFAULT_YEAR,
    EXCEL_PATH,
    MISSING_DATA_LOG_PATH,
    PRODUCT_CHOICES,
    PRODUCT_INTERNAL_VIEW,
    PRODUCT_VIEW,
    PRODUCTION_VIEW,
    PUBLIC_DATA_TYPES,
    RESIDUE_VIEW,
    SNF_PROVINCES,
    USER_MANUAL_PANEL,
    USER_MANUAL_PATH,
    USER_SUBPANELS,
)
from src.terminology import help_text, term_label
from src.ui_helpers import (
    deployment_stability_note,
    render_homepage_product_highlights,
    render_homepage_scope_metrics,
    render_site_footer,
    render_site_header,
    render_structured_home_intro,
)
from src.data_loader import (
    filter_by_year,
    get_available_filters,
    read_ca_references,
    read_excel_data,
    read_production_data,
    read_gwp_input_data,
)
from src.calculations import (
    add_potential_products,
    aggregate_for_view,
    aggregate_production_for_view,
    compute_gwp_per_kg_crop,
    summary_by_crop,
    summary_by_province,
    stacked_by_province_and_crop,
)
from src.visualizations import (
    PLOTLY_CONFIG,
    bar_chart_rank_by_crop,
    pie_chart_by_province,
    stacked_bar_by_province_and_crop,
    gwp_stacked_bar_by_components,
    choropleth_snf,
)


st.set_page_config(
    page_title="Circular Cultivation and Chemistry Sustainability Tool",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def inject_global_styles() -> None:
    st.markdown(
        """
<style>
/* Hide Streamlit chrome so the tool blends into the host website (lcatraining.nl) */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stToolbar"] {visibility: hidden; height: 0;}
[data-testid="stDecoration"] {display: none;}
[data-testid="stStatusWidget"] {visibility: hidden;}

/* Hide the "Built with Streamlit" badge and any link back to streamlit.io */
a[href^="https://streamlit.io"],
a[href*="streamlit.io"],
[class*="viewerBadge"],
[data-testid="stAppViewBlockContainer"] + div a[href*="streamlit.io"] {
  display: none !important;
}

/* Hide the per-chart Streamlit fullscreen (expand) button */
[data-testid="StyledFullScreenButton"],
[data-testid="StyledFullScreenFrame"] button,
button[title="View fullscreen"],
button[title="Exit fullscreen"] {
  display: none !important;
}

/* Sidebar is unused (navigation/filters are in the main area); hide it and its toggle */
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
  display: none !important;
}

/* Top navigation styling */
[data-testid="stAppViewContainer"] [role="radiogroup"] > label {
  margin-right: 0.4rem;
}

[data-testid="stAppViewContainer"] {
  background: linear-gradient(180deg, #f4faf4 0%, #ffffff 28%);
}
.hero-banner {
  background: linear-gradient(135deg, #1b5e20 0%, #2e7d32 55%, #66bb6a 100%);
  color: #ffffff;
  padding: 2rem 2.2rem;
  border-radius: 16px;
  margin-bottom: 1.25rem;
  box-shadow: 0 8px 24px rgba(27, 94, 32, 0.18);
}
.hero-banner h1 {
  color: #ffffff !important;
  font-size: 2.1rem;
  margin: 0 0 0.35rem 0;
}
.hero-banner p {
  color: #e8f5e9;
  font-size: 1.05rem;
  margin: 0;
  line-height: 1.6;
}
.metric-card {
  background: #ffffff;
  border: 1px solid #c8e6c9;
  border-radius: 12px;
  padding: 1rem 1.1rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.04);
  min-height: 110px;
}
.metric-card-title {
  font-size: 0.82rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: #2e7d32;
  margin-bottom: 0.45rem;
}
.metric-card-body {
  font-size: 1.02rem;
  line-height: 1.55;
  color: #1b4332;
}
.site-header {
  background: #ffffff;
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  padding: 0.65rem 1rem 0.45rem 1rem;
  margin-bottom: 0.75rem;
}
.site-header-text {
  padding-top: 0.35rem;
  line-height: 1.5;
}
.intro-panel {
  background: #ffffff;
  border: 1px solid #e8f0e8;
  border-radius: 10px;
  padding: 1rem 1.15rem;
  margin: 0.5rem 0 1rem 0;
  line-height: 1.72;
  color: #263238;
}
.footer-panel {
  background: #ffffff;
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  padding: 1rem 1.15rem;
  margin-bottom: 1rem;
  line-height: 1.65;
}
.footer-panel h4 {
  color: #1b4332;
  margin: 0 0 0.5rem 0;
  font-size: 1.05rem;
}
.footer-panel p {
  margin: 0;
  color: #37474f;
  font-size: 0.95rem;
}
.how-card {
  background: #ffffff;
  border-left: 4px solid #2e7d32;
  border-radius: 10px;
  padding: 1rem 1.1rem;
  min-height: 140px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.home-content h2 { color: #1b4332; font-size: 1.45rem; margin-top: 1.2rem; }
.home-content h3 { color: #2e7d32; font-size: 1.15rem; margin-top: 0.9rem; }
.home-content p, .home-content li { font-size: 1.02rem; line-height: 1.72; color: #263238; }
.view-summary {
  background: #f1f8e9;
  border-radius: 10px;
  padding: 0.85rem 1rem;
  border: 1px solid #c5e1a5;
  margin-bottom: 1rem;
}
.site-footer {
  background: #f8fbf8;
  border-top: 1px solid #c8e6c9;
  padding: 1.5rem 0 0.5rem 0;
  margin-top: 2rem;
}
</style>
""",
        unsafe_allow_html=True,
    )


def get_creator_password() -> str:
    try:
        return str(st.secrets.get("creator_password", CREATOR_PASSWORD))
    except Exception:
        return CREATOR_PASSWORD


def is_creator() -> bool:
    if st.session_state.get("is_creator"):
        return True
    try:
        if bool(st.secrets.get("creator_mode", False)):
            st.session_state["is_creator"] = True
            return True
    except Exception:
        pass
    return False


def render_creator_gate() -> None:
    """Maintainer unlock — only shown when URL contains ?maintainer=1."""
    if is_creator():
        return
    if st.query_params.get("maintainer", "") != "1":
        return
    with st.expander("Maintainer sign-in", expanded=True):
        pwd = st.text_input("Password", type="password", key="creator_password_input")
        if st.button("Unlock maintainer tools"):
            if pwd == get_creator_password():
                st.session_state["is_creator"] = True
                st.rerun()
            elif pwd:
                st.error("Incorrect password.")


def navigation_options() -> list[str]:
    options = list(USER_SUBPANELS)
    if is_creator():
        insert_at = len(options)
        for panel in CREATOR_ONLY_SUBPANELS:
            if panel not in options:
                options.insert(insert_at, panel)
                insert_at += 1
        if "CIRCULCA (Coming soon)" not in options:
            options.insert(-1, "CIRCULCA (Coming soon)")
    return options


@st.cache_data
def load_residue_data_for_year(year: int = DEFAULT_YEAR, data_mtime: float = 0.0):
    df = read_excel_data()
    df_year = filter_by_year(df, year)
    provinces, crops = get_available_filters(df_year)
    return df_year, provinces, crops


@st.cache_data
def load_production_for_year(year: int = DEFAULT_YEAR, data_mtime: float = 0.0):
    prod = read_production_data(year=year)
    provinces, crops = get_available_filters(prod)
    return prod, provinces, crops


@st.cache_data
def load_gwp_inputs(data_mtime: float = 0.0):
    crop_emi_df, resi_uti_df = read_gwp_input_data()
    return crop_emi_df, resi_uti_df


def get_ctcdata_mtime() -> float:
    """Used to automatically invalidate cached data after Excel updates."""
    mtimes = []
    for path in (EXCEL_PATH, CA_CONTENT_PATH):
        try:
            mtimes.append(float(Path(path).stat().st_mtime))
        except Exception:
            mtimes.append(0.0)
    return max(mtimes) if mtimes else 0.0


def load_intro_paragraphs() -> list[str]:
    docx_path = Path("data/Intro&Ref of SusTool.docx")
    if docx_path.exists():
        try:
            with zipfile.ZipFile(docx_path) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paragraphs: list[str] = []
            for p in root.findall(".//w:p", ns):
                parts = [t.text for t in p.findall(".//w:t", ns) if t.text]
                line = "".join(parts).strip()
                if line:
                    paragraphs.append(line)
            if paragraphs:
                return paragraphs
        except Exception:
            pass
    intro_path = Path("content/intro_references.md")
    if intro_path.exists():
        return [line for line in intro_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [
        "Introduction",
        "Circular Cultivation and Chemistry SusTool supports exploration of horticultural biomass in the Southern Netherlands and Flanders region.",
    ]


def paragraphs_without_references(paragraphs: list[str]) -> list[str]:
    out: list[str] = []
    for line in paragraphs:
        if line.strip().lower() == "reference" or line.strip().lower().startswith("reference "):
            break
        out.append(line)
    return out


def format_paragraphs_as_markdown(paragraphs: list[str]) -> str:
    blocks: list[str] = []
    for line in paragraphs:
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower()
        if stripped == "Introduction":
            blocks.append("## Introduction")
        elif lower.startswith("about ") or lower.startswith("purpose of") or lower.startswith("objective of"):
            title = stripped.rstrip(":").strip()
            blocks.append(f"### {title}")
        elif stripped.endswith(":") and len(stripped) < 90:
            blocks.append(f"### {stripped.rstrip(':')}")
        else:
            blocks.append(stripped)
    return "\n\n".join(blocks)


def format_ca_reference_lines() -> list[str]:
    """Format CA sources in the same bibliographic style as the main reference list."""
    ca_refs = read_ca_references()
    if ca_refs.empty:
        return []
    shown: set[str] = set()
    lines: list[str] = []
    for _, row in ca_refs.iterrows():
        citation = str(row.get("Citation", "")).strip()
        if not citation or citation in shown:
            continue
        shown.add(citation)
        origin = str(row.get("Origin", "")).strip()
        if origin == "This project" or citation == "(This project)":
            lines.append(
                "(This project). Coumaric acid content measured in asparagus, blueberry and nettle residues."
            )
            continue
        authors = str(row.get("Authors", "")).strip()
        year = row.get("Year")
        title = str(row.get("Title", "")).strip()
        journal = str(row.get("Journal", "")).strip()
        doi = str(row.get("DOI", "")).strip()
        source = str(row.get("Source", "")).strip()
        year_txt = ""
        if pd.notna(year) and str(year).strip():
            try:
                year_txt = str(int(float(year)))
            except Exception:
                year_txt = str(year).strip()
        bits: list[str] = []
        if authors:
            bits.append(authors.rstrip(".") + ".")
        elif citation:
            bits.append(citation.rstrip(".") + ".")
        if year_txt:
            bits.append(f"({year_txt}).")
        if title:
            bits.append(title.rstrip(".") + ".")
        if journal:
            bits.append(journal.rstrip(".") + ".")
        if doi and doi.lower() != "nan":
            bits.append(f"https://doi.org/{doi}")
        elif source and source.lower() != "nan":
            bits.append(source.split("?")[0])
        lines.append(" ".join(bits).strip())
    return [line for line in lines if line]


def load_references_text() -> str:
    paragraphs = load_intro_paragraphs()
    refs: list[str] = []
    capture = False
    for line in paragraphs:
        stripped = line.strip()
        lower = stripped.lower()
        if lower == "reference" or lower.startswith("reference"):
            capture = True
            # Skip the heading itself — the page already has a "References" title.
            continue
        if capture and stripped:
            refs.append(stripped)
    if not refs:
        refs = [p for p in paragraphs[-12:] if not p.strip().lower().startswith("reference")]
    existing = " ".join(refs).lower()
    for line in format_ca_reference_lines():
        key = line.split(".")[0].strip().lower()
        if key and key in existing:
            continue
        refs.append(line)
        existing += " " + line.lower()
    return "\n\n".join(refs)


def render_home():
    inject_global_styles()

    st.markdown(
        """
<div class="hero-banner">
  <h1>Circular Cultivation and Chemistry Sustainability Tool</h1>
  <p>Explore horticultural production, residue inventories, and circular valorisation pathways across the southern Netherlands and Flanders region.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    render_homepage_scope_metrics()
    render_homepage_product_highlights()

    st.markdown("### How to use this tool")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
<div class="how-card">
<b>1. Choose a view</b><br>
Open <i>Circular horticultural cultivation value chain</i> and pick one of the four data types, including residue-based products and carbon footprint.
</div>
""",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
<div class="how-card">
<b>2. Filter the region</b><br>
Select geographic scope and crops to focus on the SNF provinces relevant to your analysis.
</div>
""",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
<div class="how-card">
<b>3. Explore charts & map</b><br>
Compare crop rankings, provincial contributions, stacked overviews, and the interactive SNF choropleth map.
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    render_structured_home_intro(paragraphs_without_references(load_intro_paragraphs()))

    st.markdown('<div class="site-footer">', unsafe_allow_html=True)
    render_site_footer()
    st.markdown("</div>", unsafe_allow_html=True)


def render_visualization_panel():
    inject_global_styles()
    st.title("Circular horticultural cultivation value chain")

    with st.expander("Filters", expanded=True):
        data_type_label = st.selectbox(
            "1. Data type",
            options=PUBLIC_DATA_TYPES,
            index=0,
            help=help_text("Residue inventory"),
        )
        is_production_view = data_type_label == PRODUCTION_VIEW
        is_gwp_view = data_type_label == CARBON_VIEW
        is_product_view = data_type_label == PRODUCT_VIEW
        year = DEFAULT_YEAR  # Fixed reference year; documented in User Manual
        selected_product = None
        active_view = data_type_label

        if is_gwp_view:
            crop_emi_df, resi_uti_df = load_gwp_inputs(data_mtime=get_ctcdata_mtime())
            crops_all = sorted(crop_emi_df["crop"].dropna().unique().tolist())

            selected_crop = st.selectbox(
                "2. Crop",
                options=crops_all,
                index=0,
            )

            st.markdown("### Residue utilization shares")

            animal_feed_pct = float(
                st.slider("Animal feed utilization (%)", min_value=0, max_value=100, value=0, step=1)
            )
            biochar_pct = float(
                st.slider("Biochar utilization (%)", min_value=0, max_value=100, value=0, step=1)
            )
            compost_pct = float(
                st.slider("Compost utilization (%)", min_value=0, max_value=100, value=0, step=1)
            )
            energy_pct = float(
                st.slider("Energy production utilization (%)", min_value=0, max_value=100, value=0, step=1)
            )

            sum_four = animal_feed_pct + biochar_pct + compost_pct + energy_pct
            if sum_four > 100.0 + 1e-9:
                st.error("The sum of the four selected utilization shares cannot exceed 100%.")
                left_on_field_percent = 0.0
            else:
                left_on_field_percent = float(100.0 - sum_four)

            st.metric("Left on field (auto)", f"{left_on_field_percent:.0f}%")

            utilization_ratios_percent: dict[str, float] = {
                "Animal feed": animal_feed_pct,
                "Biochar": biochar_pct,
                "Compost": compost_pct,
                "Energy production": energy_pct,
                "Left on field": left_on_field_percent,
            }

            utilization_emission_map: dict[str, float] = {}
            for _, row in resi_uti_df.iterrows():
                util = str(row.get("utilization", "")).strip()
                emis = row.get(
                    "utilization_emission_kgco2eq_per_kg_residue", 0.0
                )
                utilization_emission_map[util] = float(emis)

            # Ensure all required utilization keys exist.
            for needed in [
                "Animal feed",
                "Biochar",
                "Compost",
                "Energy production",
                "Left on field",
            ]:
                utilization_emission_map.setdefault(needed, 0.0)

        elif is_production_view:
            prod_df, provinces_all, crops_all = load_production_for_year(
                year, data_mtime=get_ctcdata_mtime()
            )
            residue_types_all: list[str] = []
            df_year = None

            mid = st.columns([1, 2])
            geo_scope = mid[0].radio(
                "2. Geographic scope",
                options=["Entire SNF region", "Single province", "Multiple provinces"],
                index=0,
            )

            if geo_scope == "Entire SNF region":
                selected_provinces = SNF_PROVINCES
            elif geo_scope == "Single province":
                selected_provinces = [mid[1].selectbox("Province", options=SNF_PROVINCES)]
            else:
                selected_provinces = mid[1].multiselect(
                    "Provinces",
                    options=SNF_PROVINCES,
                    default=SNF_PROVINCES,
                )

            selected_crops = st.multiselect(
                "3. Crops",
                options=crops_all,
                default=crops_all,
            )

            selected_residue_types = None
            utilization_rate = 1.0
        else:
            df_year, provinces_all, crops_all = load_residue_data_for_year(
                year, data_mtime=get_ctcdata_mtime()
            )
            residue_types_all = []
            if df_year is not None and "residue_type" in df_year.columns:
                residue_types_all = sorted(df_year["residue_type"].dropna().unique().tolist())

            if is_product_view:
                selected_product = st.radio(
                    "Residue-based product",
                    options=PRODUCT_CHOICES,
                    horizontal=True,
                )
                active_view = PRODUCT_INTERNAL_VIEW[selected_product]
                if selected_product == "Biochar":
                    crop_mask = pd.to_numeric(df_year["biochar_yield"], errors="coerce").fillna(0) > 0
                    crops_all = sorted(df_year.loc[crop_mask, "crop"].dropna().unique().tolist())
                elif selected_product == "Coumaric acid":
                    crop_mask = pd.to_numeric(df_year["ca_content_mg_per_g_fw"], errors="coerce").fillna(0) > 0
                    crops_all = sorted(df_year.loc[crop_mask, "crop"].dropna().unique().tolist())

            mid = st.columns([1, 2])
            geo_scope = mid[0].radio(
                "2. Geographic scope",
                options=["Entire SNF region", "Single province", "Multiple provinces"],
                index=0,
            )

            if geo_scope == "Entire SNF region":
                selected_provinces = SNF_PROVINCES
            elif geo_scope == "Single province":
                selected_provinces = [mid[1].selectbox("Province", options=SNF_PROVINCES)]
            else:
                selected_provinces = mid[1].multiselect(
                    "Provinces",
                    options=SNF_PROVINCES,
                    default=SNF_PROVINCES,
                )

            selected_crops = st.multiselect(
                "3. Crops",
                options=crops_all,
                default=crops_all,
                key=f"residue_crops_{selected_product or 'inventory'}",
            )

            selected_residue_types = None
            if not is_production_view and residue_types_all:
                selected_residue_types = st.multiselect(
                    "Residue type",
                    options=residue_types_all,
                    default=residue_types_all,
                    help=help_text("Resid"),
                )

            utilization_rate = 1.0
            if is_product_view:
                utilization_percent = st.slider(
                    "4. Residue utilization (%)",
                    min_value=1,
                    max_value=100,
                    value=50,
                    step=1,
                    help=help_text("Residue utilization"),
                )
                utilization_rate = utilization_percent / 100.0

    # GWP view: independent of geographic scope and other aggregated chart logic.
    if is_gwp_view:
        crop_row = crop_emi_df[crop_emi_df["crop"] == selected_crop].iloc[0]
        production_emission = float(
            crop_row["production_emission_kgco2eq_per_kg_crop"]
        )
        residue_kg_per_kg_crop = float(crop_row["residue_kg_per_kg_crop"])

        result = compute_gwp_per_kg_crop(
            crop=selected_crop,
            production_emission_kgco2eq_per_kg_crop=production_emission,
            residue_kg_per_kg_crop=residue_kg_per_kg_crop,
            utilization_emission_kgco2eq_per_kg_residue=utilization_emission_map,
            utilization_ratios_percent=utilization_ratios_percent,
        )

        # Build table (requested structure).
        def _fmt(x: float) -> str:
            if x is None:
                x = 0.0
            s = f"{float(x):.6f}"
            s = s.replace(".", ",").rstrip("0").rstrip(",")
            return s

        prod_val = _fmt(result["production_emission"])
        animal_val = _fmt(result["residue_components"].get("Animal feed", 0.0))
        biochar_val = _fmt(result["residue_components"].get("Biochar", 0.0))
        compost_val = _fmt(result["residue_components"].get("Compost", 0.0))
        energy_val = _fmt(result["residue_components"].get("Energy production", 0.0))
        left_val = _fmt(result["residue_components"].get("Left on field", 0.0))
        overall_val = _fmt(result["overall_emission"])

        # Units (match your requested label strings).
        unit_prod = "kgCO2eq"
        unit_animal = "kg CO2eq/share utilization"
        unit_other_res = "kgCO2eq/kg share utilization"
        unit_overall = "kgCO2eq"

        # Unique column names for st.dataframe (pyarrow rejects duplicate headers).
        table_df = pd.DataFrame(
            [
                {
                    "Crop": selected_crop,
                    "production": prod_val,
                    "production_unit": unit_prod,
                    "animal feed": animal_val,
                    "animal_feed_unit": unit_animal,
                    "biochar": biochar_val,
                    "biochar_unit": unit_other_res,
                    "compost": compost_val,
                    "compost_unit": unit_other_res,
                    "energy production": energy_val,
                    "energy_production_unit": unit_other_res,
                    "left on field": left_val,
                    "left_on_field_unit": unit_other_res,
                    "Overall emission": overall_val,
                    "overall_unit": unit_overall,
                }
            ]
        )

        st.subheader("Carbon footprint results")
        st.dataframe(
            table_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "production_unit": st.column_config.TextColumn("unit"),
                "animal_feed_unit": st.column_config.TextColumn("unit"),
                "biochar_unit": st.column_config.TextColumn("unit"),
                "compost_unit": st.column_config.TextColumn("unit"),
                "energy_production_unit": st.column_config.TextColumn("unit"),
                "left_on_field_unit": st.column_config.TextColumn("unit"),
                "overall_unit": st.column_config.TextColumn("Unit"),
            },
        )

        # XLSX export uses the requested repeated "unit" column headers.
        export_columns = [
            "Crop",
            "production",
            "unit",
            "animal feed",
            "unit",
            "biochar",
            "unit",
            "compost",
            "unit",
            "energy production",
            "unit",
            "left on field",
            "unit",
            "Overall emission",
            "Unit",
        ]
        export_row = [
            selected_crop,
            prod_val,
            unit_prod,
            animal_val,
            unit_animal,
            biochar_val,
            unit_other_res,
            compost_val,
            unit_other_res,
            energy_val,
            unit_other_res,
            left_val,
            unit_other_res,
            overall_val,
            unit_overall,
        ]
        export_df = pd.DataFrame([export_row], columns=export_columns)

        # Download as XLSX (Excel-friendly).
        xlsx_buffer = io.BytesIO()
        with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
            export_df.to_excel(writer, index=False, sheet_name="Carbon footprint")
        xlsx_bytes = xlsx_buffer.getvalue()

        st.download_button(
            "Download results (XLSX)",
            data=xlsx_bytes,
            file_name="carbon_footprint_circular_crop_production.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

        # Stacked bar chart
        components_long = pd.DataFrame(
            [
                {"crop": selected_crop, "component": "Production emission", "value": result["production_emission"]},
                *[
                    {
                        "crop": selected_crop,
                        "component": f"{util}",
                        "value": val,
                    }
                    for util, val in result["residue_components"].items()
                ],
            ]
        )
        fig = gwp_stacked_bar_by_components(
            components_long, unit="kg CO2eq"
        )
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)
        return

    # Terminology hints for the active view
    if active_view == BIOCHAR_VIEW:
        st.caption(
            f"{term_label('Biochar', 'Biochar')} (dry mass) · "
            f"{term_label('Pyrolysis', 'Pyrolysis')} · "
            f"{term_label('Biochar yield', 'Biochar yield')}",
            unsafe_allow_html=True,
        )
    elif active_view == COMPOST_VIEW:
        st.caption(
            f"{term_label('Compost', 'Compost')} (wet mass) · "
            f"{term_label('Residue inventory', 'Residue inventory')}",
            unsafe_allow_html=True,
        )
    elif data_type_label == RESIDUE_VIEW:
        st.caption(
            f"{term_label('Residue inventory', 'Residue inventory')} (wet mass)",
            unsafe_allow_html=True,
        )
    elif active_view == CA_VIEW:
        st.caption(
            f"{term_label('Coumaric acid', 'Coumaric acid')} · "
            f"{term_label('Coumaric acid content', 'Fresh-weight CA content')} · "
            f"{term_label('Residue inventory', 'Residue inventory')} (wet mass). "
            "Crops are included when fresh-weight CA content is available.",
            unsafe_allow_html=True,
        )

    if is_production_view:
        grouped = aggregate_production_for_view(
            prod_df,
            provinces=selected_provinces,
            crops=selected_crops,
        )
        filtered_for_tech = prod_df.copy()
    else:
        df_with_products = add_potential_products(df_year, utilization_rate=utilization_rate)
        grouped = aggregate_for_view(
            df_with_products,
            data_type_label=active_view,
            provinces=selected_provinces,
            crops=selected_crops,
            residue_types=selected_residue_types,
        )
        filtered_for_tech = df_with_products.copy()
        if active_view == CA_VIEW:
            grouped = grouped[grouped["value"] > 0]

    by_crop = summary_by_crop(grouped)
    by_crop = by_crop[by_crop["value"] > 0]
    by_province = summary_by_province(grouped)
    stacked = stacked_by_province_and_crop(grouped)

    value_label = data_type_label
    if is_product_view and selected_product:
        value_label = f"Potential {selected_product.lower()} production"

    summary_bits = [
        f"**View:** {data_type_label}",
        f"**Provinces:** {', '.join(selected_provinces) if selected_provinces else 'None'}",
        f"**Crops:** {', '.join(selected_crops) if selected_crops else 'None'}",
    ]
    if is_product_view and selected_product:
        summary_bits.insert(1, f"**Product:** {selected_product}")
    if selected_residue_types:
        summary_bits.append(f"**Residue type:** {', '.join(selected_residue_types)}")
    if is_product_view:
        summary_bits.append(f"**Residue utilization:** {int(utilization_rate * 100)}%")

    summary_html = "<br/>".join(summary_bits)
    st.markdown(f'<div class="view-summary">{summary_html}</div>', unsafe_allow_html=True)

    if selected_provinces:
        filtered_for_tech = filtered_for_tech[
            filtered_for_tech["province"].isin(selected_provinces)
        ]
    if selected_crops:
        filtered_for_tech = filtered_for_tech[filtered_for_tech["crop"].isin(selected_crops)]
    if selected_residue_types and "residue_type" in filtered_for_tech.columns:
        filtered_for_tech = filtered_for_tech[
            filtered_for_tech["residue_type"].isin(selected_residue_types)
        ]

    hover_info_col = None
    by_crop_with_hover = by_crop.copy()
    if active_view == BIOCHAR_VIEW:
        hover_info_col = "hover_info"

        def _biochar_hover(g: pd.DataFrame) -> pd.Series:
            parts: list[str] = []
            for _, row in g.drop_duplicates(subset=["pyrolysis_tech"]).iterrows():
                tech = str(row.get("pyrolysis_tech", "")).strip()
                if not tech or tech.lower() == "data unavailable":
                    continue
                y = pd.to_numeric(row.get("biochar_yield"), errors="coerce")
                if pd.notna(y) and y > 0:
                    parts.append(f"{tech} — Biochar yield: {y * 100:.1f}%")
                else:
                    parts.append(f"{tech} — Biochar yield: n/a")
            hover = "; ".join(sorted(parts)[:4]) if parts else "No pyrolysis record"
            return pd.Series({"hover_info": hover})

        meta = (
            filtered_for_tech.groupby("crop", as_index=False)
            .apply(_biochar_hover, include_groups=False)
            .reset_index(drop=True)
        )
        by_crop_with_hover = by_crop.merge(meta, on="crop", how="left")

        with st.expander("Pyrolysis technology and biochar yield (reference)", expanded=False):
            ref = (
                filtered_for_tech[pd.to_numeric(filtered_for_tech["biochar_yield"], errors="coerce") > 0]
                .drop_duplicates(subset=["crop", "pyrolysis_tech", "biochar_yield"])
                .sort_values(["crop", "pyrolysis_tech"])
            )
            if ref.empty:
                st.caption("No pyrolysis records for the current selection.")
            else:
                display = ref.assign(
                    **{
                        "Pyrolysis technology": ref["pyrolysis_tech"].astype(str),
                        "Biochar yield": (
                            pd.to_numeric(ref["biochar_yield"], errors="coerce") * 100
                        ).map(lambda x: f"{x:.1f}%"),
                        "Crop": ref["crop"],
                    }
                )
                st.dataframe(
                    display[["Crop", "Pyrolysis technology", "Biochar yield"]],
                    use_container_width=True,
                    hide_index=True,
                )
    elif active_view == COMPOST_VIEW:
        hover_info_col = "hover_info"
        meta = (
            filtered_for_tech.groupby("crop", as_index=False)
            .apply(
                lambda g: pd.Series(
                    {
                        "hover_info": "Composting: "
                        + "; ".join(
                            sorted(
                                g["composting_tech"]
                                .fillna("Data unavailable")
                                .astype(str)
                                .unique()
                            )[:3]
                        )
                    }
                )
            )
            .reset_index(drop=True)
        )
        by_crop_with_hover = by_crop.merge(meta, on="crop", how="left")
    elif active_view == CA_VIEW:
        hover_info_col = "hover_info"

        def _ca_hover(g: pd.DataFrame) -> pd.Series:
            row = g.iloc[0]
            content = pd.to_numeric(row.get("ca_content_mg_per_g_fw"), errors="coerce")
            citation = str(row.get("ca_citation", "")).strip()
            residue = str(row.get("ca_residue", "")).strip()
            parts = []
            if pd.notna(content) and content > 0:
                parts.append(f"CA content: {content:.4g} mg/g FW")
            if residue:
                parts.append(residue)
            if citation:
                parts.append(citation)
            hover = " · ".join(parts) if parts else "No fresh-weight CA content"
            return pd.Series({"hover_info": hover})

        meta = (
            filtered_for_tech.groupby("crop", as_index=False)
            .apply(_ca_hover, include_groups=False)
            .reset_index(drop=True)
        )
        by_crop_with_hover = by_crop.merge(meta, on="crop", how="left")

        with st.expander("Coumaric acid content used in this view", expanded=False):
            ref = (
                filtered_for_tech[
                    pd.to_numeric(filtered_for_tech["ca_content_mg_per_g_fw"], errors="coerce") > 0
                ]
                .drop_duplicates(subset=["crop"])
                .sort_values(["crop"])
            )
            if ref.empty:
                st.caption("No fresh-weight CA content for the current selection.")
            else:
                display = ref.assign(
                    **{
                        "Crop": ref["crop"],
                        "Residue": ref.get("ca_residue", ""),
                        "CA content (mg/g FW)": pd.to_numeric(
                            ref["ca_content_mg_per_g_fw"], errors="coerce"
                        ).map(lambda x: f"{x:.4g}"),
                        "Citation": ref["ca_citation"].astype(str),
                    }
                )
                st.dataframe(
                    display[["Crop", "Residue", "CA content (mg/g FW)", "Citation"]],
                    use_container_width=True,
                    hide_index=True,
                )
                st.caption(
                    "Literature values are labelled with author and year. "
                    "Project measurements are labelled (This project). "
                    "Full sources are listed under References."
                )

    chart_unit = "kg" if active_view == CA_VIEW else "kt"

    tab1, tab2, tab3, tab4 = st.tabs([
        "Crop ranking (Bar)",
        "Province contribution (Pie)",
        "Overview",
        "SNF map",
    ])

    with tab1:
        if is_production_view:
            st.subheader("Horticultural production overview")
            fig_bar = bar_chart_rank_by_crop(
                by_crop,
                "Crop production",
                title="Crop production",
                unit="kt",
            )
        else:
            st.subheader(value_label)
            fig_bar = bar_chart_rank_by_crop(
                by_crop_with_hover,
                value_label,
                title="Crop ranking",
                unit=chart_unit,
                hover_col=hover_info_col,
            )
        st.plotly_chart(fig_bar, use_container_width=True, config=PLOTLY_CONFIG)

    with tab2:
        pie_title = "Provincial contribution" if is_production_view else "Provincial contribution"
        fig_pie = pie_chart_by_province(by_province, value_label, title=pie_title, unit=chart_unit)
        st.plotly_chart(fig_pie, use_container_width=True, config=PLOTLY_CONFIG)

    with tab3:
        stack_label = "Horticultural production" if is_production_view else value_label
        fig_stack = stacked_bar_by_province_and_crop(
            stacked,
            stack_label,
            title="Overview by province and crop",
            unit=chart_unit,
        )
        st.plotly_chart(fig_stack, use_container_width=True, config=PLOTLY_CONFIG)

    with tab4:
        st.subheader("SNF choropleth map")
        fig_map = choropleth_snf(by_province, value_label, unit=chart_unit)
        st.plotly_chart(fig_map, use_container_width=True, config=PLOTLY_CONFIG)


def render_data_contribution_panel():
    st.title(DATA_CONTRIBUTION_PANEL)
    st.markdown(
        """
Help us expand and improve the SNF horticultural database. You can contribute:

- **Production data** for **all horticultural crops** in the study region;
- **Biochar yield** obtained from your residues (dry-mass basis);
- Corresponding **pyrolysis technologies** and process conditions;
- **References and data sources** supporting your submission.

Accepted contributions will be reviewed by the research team. **Contributors whose data are accepted will receive an acknowledgement email.**
"""
    )

    st.markdown("#### Submission guidelines")
    st.markdown(
        f"""
- Use **wet mass (kt)** for residue inventory and **dry mass** for biochar yield unless stated otherwise.
- Align crop names with the project crop list where possible.
- Provide **complete metadata**: province/NUTS ID, crop, residue type, units, and method.
- Include a **standard citation** for your source (see format below).

**Required citation format (example):**

> {CITATION_FORMAT_EXAMPLE}
"""
    )

    year = DEFAULT_YEAR
    df_year, _, _ = load_residue_data_for_year(year, data_mtime=get_ctcdata_mtime())

    missing_prod = df_year[df_year["missing_production"]][["nuts_id", "province", "crop"]].drop_duplicates()
    missing_residue = df_year[df_year["missing_residue"]][
        ["nuts_id", "province", "crop", "residue_type"]
    ].drop_duplicates()
    missing_biochar = df_year[df_year["missing_biochar_yield"]][
        ["nuts_id", "province", "crop", "residue_type"]
    ].drop_duplicates()

    if is_creator():
        c1, c2, c3 = st.columns(3)
        c1.metric("Missing crop production records", len(missing_prod))
        c2.metric("Missing residue records", len(missing_residue))
        c3.metric("Missing biochar-yield records", len(missing_biochar))

        st.subheader("Internal gap tables (maintainers)")
        st.dataframe(missing_prod, use_container_width=True, hide_index=True)
        st.dataframe(missing_residue, use_container_width=True, hide_index=True)
        st.dataframe(missing_biochar, use_container_width=True, hide_index=True)
        st.markdown("---")

    st.subheader("Submit your data")
    st.caption("Fields marked with guidance help us validate and cite your contribution.")

    with st.form("data_contribution_form", clear_on_submit=True):
        st.markdown("**Contact (for acknowledgement email)**")
        contributor_email = st.text_input("Your email address", placeholder="name@institution.edu")

        col1, col2 = st.columns(2)
        nuts_id = col1.text_input("NUTS_ID", value="BE23", help=help_text("NUTS2"))
        province = col2.selectbox("Province", options=SNF_PROVINCES)
        crop = col1.text_input("Crop", value="Blueberry")
        residue_type = col2.selectbox(
            "Residue type",
            options=["Resid", "Farm food loss"],
            help=help_text("Resid"),
        )
        production_kt = col1.number_input("Production (kt, optional)", min_value=0.0, value=0.0, step=0.1)
        residue_kt = col2.number_input(
            "Residue inventory (kt, wet mass)",
            min_value=0.0,
            value=10.0,
            step=0.1,
            help=help_text("Residue inventory"),
        )
        biochar_yield = col1.number_input(
            "Biochar yield (dry mass ratio, e.g. 0.18 = 18%)",
            min_value=0.0,
            max_value=1.0,
            value=0.0,
            step=0.01,
            help=help_text("Biochar yield"),
        )
        pyrolysis_tech = col2.text_input(
            "Pyrolysis technology / conditions",
            help=help_text("Pyrolysis"),
        )
        citation = st.text_area(
            "Reference / citation (required format)",
            placeholder=CITATION_FORMAT_EXAMPLE,
        )
        notes = st.text_area("Notes, methods, and data quality information")
        submitted = st.form_submit_button("Submit contribution")

    if submitted:
        if not contributor_email.strip():
            st.error("Please provide your email address for acknowledgement.")
            return
        if not citation.strip():
            st.error("Please provide a reference/citation for your data.")
            return

        log_path = Path(MISSING_DATA_LOG_PATH)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        row = pd.DataFrame(
            [
                {
                    "submitted_at_utc": datetime.utcnow().isoformat(),
                    "year": year,
                    "contributor_email": contributor_email.strip(),
                    "nuts_id": nuts_id,
                    "province": province,
                    "crop": crop,
                    "residue_type": residue_type,
                    "production_kt": production_kt,
                    "residue_kt": residue_kt,
                    "biochar_yield": biochar_yield,
                    "pyrolysis_tech": pyrolysis_tech,
                    "citation": citation.strip(),
                    "notes": notes,
                }
            ]
        )
        if log_path.exists():
            existing = pd.read_csv(log_path)
            out = pd.concat([existing, row], ignore_index=True)
        else:
            out = row
        out.to_csv(log_path, index=False)
        st.success(
            "Thank you — your contribution was saved and will be reviewed. "
            "If accepted, you will receive an acknowledgement email."
        )


def render_user_manual_panel():
    # Navigation already labels this panel; avoid repeating "User Manual" as a page title.
    manual_path = Path(USER_MANUAL_PATH)
    if manual_path.exists():
        st.markdown(manual_path.read_text(encoding="utf-8"))
    else:
        st.warning("User manual file not found.")


def render_about():
    st.title("Methods & data")
    st.markdown(
        """
### Updating the data

- All core data are loaded from `data/CTCdata.xlsx` (production, residue inventory, conversion parameters, emissions, and coumaric acid content).
- **Horticultural production overview** reads only the `Crop_production` sheet.
- Residue and product views use `Residue_inventory` merged with `Conversion_parameters`.
- Potential coumaric acid production uses fresh-weight CA content from the `CA_content` sheet.
- NUTS2 IDs map to the eight SNF provinces; boundaries come from `data/geo/snf_nuts2.geojson`.

### Maintainer access

- Public users see browsing, visualisation, Data Contribution, and User Manual.
- Maintainers: open the app with `?maintainer=1` and sign in (password in Streamlit secrets as `creator_password`).

### Deployment

Push updates to GitHub and reboot the Streamlit Cloud app to refresh the live deployment.
"""
    )
    st.markdown(deployment_stability_note())


def render_references_panel():
    st.title("References")
    st.markdown(load_references_text())


def main():
    inject_global_styles()
    render_creator_gate()
    render_site_header()

    # Top navigation in the main area so it always works inside an iframe
    # (independent of whether the Streamlit sidebar is open).
    options = navigation_options()
    if "active_subpanel" not in st.session_state or st.session_state["active_subpanel"] not in options:
        st.session_state["active_subpanel"] = options[0]

    subpanel = st.radio(
        "Navigate",
        options=options,
        index=options.index(st.session_state["active_subpanel"]),
        horizontal=True,
        label_visibility="collapsed",
        key="active_subpanel",
    )
    st.markdown("<hr style='margin-top:0.2rem; margin-bottom:0.8rem;'/>", unsafe_allow_html=True)

    if subpanel == "Homepage":
        render_home()
    elif subpanel == "Circular horticultural cultivation value chain":
        render_visualization_panel()
    elif subpanel == DATA_CONTRIBUTION_PANEL:
        render_data_contribution_panel()
    elif subpanel == USER_MANUAL_PANEL:
        render_user_manual_panel()
    elif subpanel == "References":
        render_references_panel()
    elif subpanel == "CIRCULCA (Coming soon)":
        st.title("CIRCULCA")
        st.info("This add-on will be designed in the next version.")
    elif subpanel == "Methods & Data":
        render_about()
    else:
        st.warning("Unknown section.")


if __name__ == "__main__":
    main()
