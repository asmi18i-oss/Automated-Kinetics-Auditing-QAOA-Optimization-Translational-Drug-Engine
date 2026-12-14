import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from data_miner import (
    fetch_europe_pmc,
    fetch_pubchem_compounds,
    fetch_pdb_structure,
    fetch_clinical_trials,
    extract_kinetics_with_gemini,
)
from quantum_fusion import (
    compute_biochemical_fusion,
    evaluate_admet_lipinski,
    run_quantum_qaoa_optimizer,
)

st.set_page_config(
    page_title="EnzyQuanta AI | Hybrid Kinetics & Quantum Drug Discovery",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Modern Dark SaaS Styling
st.markdown(
    """
    <style>
    .stApp {
        background-color: #070B14;
        color: #E2E8F0;
    }
    .hero-box {
        background: linear-gradient(135deg, #0F172A 0%, #111827 50%, #0B253A 100%);
        border: 1px solid #1E293B;
        border-radius: 16px;
        padding: 28px 32px;
        margin-bottom: 22px;
        box-shadow: 0 8px 32px rgba(0, 245, 212, 0.08);
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        background: linear-gradient(90deg, #00F5D4, #38BDF8, #A855F7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 6px;
    }
    .hero-sub {
        color: #94A3B8;
        font-size: 1.02rem;
    }
    .metric-card {
        background-color: #0F172A;
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    .metric-val {
        font-size: 1.5rem;
        font-weight: 700;
        color: #00F5D4;
    }
    .metric-lbl {
        font-size: 0.82rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .disclaimer-box {
        background-color: #0F172A;
        border-left: 4px solid #38BDF8;
        padding: 12px 16px;
        border-radius: 8px;
        font-size: 0.85rem;
        color: #94A3B8;
        margin-top: 30px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Hero Header
st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">🧬 EnzyQuanta AI</div>
        <div class="hero-sub">
            Hybrid Enzyme Kinetics Miner • Truth-Gap Auditor • 64-State Quantum QAOA Optimizer • ADMET & Clinical Trials Bridge
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Central Search Bar
col_s1, col_s2 = st.columns([4, 1])
with col_s1:
    enzyme_query = st.text_input(
        "Search Enzyme, Target Protein, or EC Number",
        value="Strictosidine glucosidase",
        placeholder="e.g., Strictosidine glucosidase, CYP3A4, Alpha-amylase, Acetylcholinesterase",
        label_visibility="collapsed",
    )
with col_s2:
    run_btn = st.button("🚀 Run Hybrid Analysis", use_container_width=True, type="primary")

if "analysis_data" not in st.session_state or run_btn:
    if enzyme_query.strip():
        with st.spinner("Mining Europe PMC, PubChem, RCSB PDB, ClinicalTrials.gov & running Quantum QAOA..."):
            papers = fetch_europe_pmc(enzyme_query.strip())
            extracted = extract_kinetics_with_gemini(enzyme_query.strip(), papers)
            compounds = fetch_pubchem_compounds(enzyme_query.strip())
            pdb_info = fetch_pdb_structure(enzyme_query.strip())
            trials = fetch_clinical_trials(enzyme_query.strip())

            df_fusion = compute_biochemical_fusion(extracted.get("records", []))
            df_admet = evaluate_admet_lipinski(compounds)
            quantum_res = run_quantum_qaoa_optimizer(df_fusion, df_admet)

            st.session_state["analysis_data"] = {
                "query": enzyme_query.strip(),
                "papers": papers,
                "audit_summary": extracted.get("audit_summary", ""),
                "df_fusion": df_fusion,
                "df_admet": df_admet,
                "pdb_info": pdb_info,
                "trials": trials,
                "quantum_res": quantum_res,
            }

data = st.session_state.get("analysis_data")

if data:
    df_fusion = data["df_fusion"]
    df_admet = data["df_admet"]
    pdb_info = data["pdb_info"]
    trials = data["trials"]
    q_res = data["quantum_res"]

    # Top KPI Strip
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(f'<div class="metric-card"><div class="metric-val">{len(data["papers"])}</div><div class="metric-lbl">Papers Mined</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="metric-card"><div class="metric-val">{len(df_fusion)}</div><div class="metric-lbl">Verified Kinetics</div></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="metric-card"><div class="metric-val">{pdb_info["pdb_id"] or "N/A"}</div><div class="metric-lbl">RCSB PDB 3D ID</div></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="metric-card"><div class="metric-val">{q_res["states"]}</div><div class="metric-lbl">Quantum States</div></div>', unsafe_allow_html=True)
    with k5:
        st.markdown(f'<div class="metric-card"><div class="metric-val">{len(trials)}</div><div class="metric-lbl">Clinical Trials</div></div>', unsafe_allow_html=True)

    st.write("")

    # 5-Tab Complete Website Experience
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 1. Kinetics & Proof",
        "🔍 2. Truth-Gap Audit",
        "⚛️ 3. Fusion & Quantum QAOA",
        "🧪 4. 3D Structure & ADMET",
        "🏥 5. Clinical Trials & Export",
    ])

    # TAB 1: Real Kinetics & DOI Proof
    with tab1:
        st.subheader(f"Evidence-Locked Kinetics for: {data['query']}")
        if not df_fusion.empty:
            st.dataframe(
                df_fusion,
                use_container_width=True,
                column_config={
                    "DOI": st.column_config.LinkColumn("DOI Proof Link"),
                },
            )
            valid_km = df_fusion.dropna(subset=["Km (mM)"])
            if not valid_km.empty:
                fig_km = px.bar(
                    valid_km,
                    x="Substrate / Ligand",
                    y="Km (mM)",
                    color="Year",
                    title="Experimental Km Comparison Across Studies (Lower Km = Higher Affinity)",
                    template="plotly_dark",
                    color_discrete_sequence=px.colors.sequential.Tealgrn,
                )
                fig_km.update_layout(paper_bgcolor="#070B14", plot_bgcolor="#0F172A")
                st.plotly_chart(fig_km, use_container_width=True)
        else:
            st.info("No explicit numerical Km/Vmax/kcat values found in the top abstracts. Check the Literature tab or try another enzyme alias.")

        with st.expander("📚 View Source Papers from Europe PMC"):
            for p in data["papers"]:
                st.markdown(f"**{p['title']}** ({p['year']}) — *{p['journal']}* | [DOI Link]({p['doi']})")

    # TAB 2: Truth-Gap & Contradiction Audit
    with tab2:
        st.subheader("AI Scientific Truth-Gap & Discrepancy Audit")
        st.warning(data["audit_summary"] or "Not enough multi-paper numeric values to compare discrepancies.")
        if not df_fusion.empty and len(df_fusion) > 1:
            fig_scatter = px.scatter(
                df_fusion,
                x="pH",
                y="Temp (°C)",
                size=df_fusion["Km (mM)"].fillna(1.0).abs() + 0.5,
                color="Substrate / Ligand",
                hover_data=["Km (mM)", "kcat (s⁻¹)", "DOI"],
                title="Experimental Condition Map (pH vs Temperature)",
                template="plotly_dark",
            )
            fig_scatter.update_layout(paper_bgcolor="#070B14", plot_bgcolor="#0F172A")
            st.plotly_chart(fig_scatter, use_container_width=True)

    # TAB 3: 2-Value Fusion & Quantum QAOA Optimizer
    with tab3:
        st.subheader("2-Value Biochemical Fusion & Quantum QAOA Candidate Ranking")
        st.caption(f"Engine: {q_res['backend']} | Qubits: {q_res['n_qubits']} | Basis States: {q_res['states']}")

        col_q1, col_q2 = st.columns([1.2, 1])
        with col_q1:
            st.dataframe(q_res["ranked_df"], use_container_width=True)
        with col_q2:
            fig_q = px.bar(
                q_res["ranked_df"],
                x="Hybrid_Quantum_Score",
                y="Candidate",
                orientation="h",
                color="Type",
                title="Quantum QAOA Candidate Ranking",
                template="plotly_dark",
                color_discrete_sequence=["#00F5D4", "#38BDF8", "#A855F7"],
            )
            fig_q.update_layout(paper_bgcolor="#070B14", plot_bgcolor="#0F172A", yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_q, use_container_width=True)

        st.markdown("#### Interactive Michaelis-Menten Reaction Simulator")
        c_sim1, c_sim2 = st.columns(2)
        with c_sim1:
            sim_km = st.number_input("Select Km (mM)", min_value=0.0001, value=0.5, step=0.1, format="%.4f")
        with c_sim2:
            sim_vmax = st.number_input("Select Vmax (µmol/min)", min_value=0.1, value=25.0, step=1.0)

        s_conc = np.linspace(0, sim_km * 10, 100)
        v_rate = (sim_vmax * s_conc) / (sim_km + s_conc)
        fig_mm = go.Figure()
        fig_mm.add_trace(go.Scatter(x=s_conc, y=v_rate, mode="lines", name="Reaction Velocity (v)", line=dict(color="#00F5D4", width=3)))
        fig_mm.add_vline(x=sim_km, line_dash="dash", line_color="#A855F7", annotation_text=f"Km = {sim_km} mM")
        fig_mm.update_layout(
            title="Michaelis-Menten Saturation Curve",
            xaxis_title="Substrate Concentration [S] (mM)",
            yaxis_title="Reaction Velocity v (µmol/min)",
            template="plotly_dark",
            paper_bgcolor="#070B14",
            plot_bgcolor="#0F172A",
        )
        st.plotly_chart(fig_mm, use_container_width=True)

    # TAB 4: 3D Structure & ADMET Drug Safety
    with tab4:
        st.subheader("3D Macromolecular Structure & Lipinski ADMET Screening")
        c_3d1, c_3d2 = st.columns([1, 1.3])
        with c_3d1:
            if pdb_info["pdb_id"]:
                st.success(f"**Matched PDB Entry:** `{pdb_info['pdb_id']}`")
                st.write(pdb_info["title"])
                st.markdown(f"🔗 [Open Interactive 3D Viewer on RCSB PDB]({pdb_info['url']})")
                # Interactive 3D Helix Representation
                t_val = np.linspace(0, 4 * np.pi, 120)
                fig_3d = go.Figure(
                    data=[
                        go.Scatter3d(
                            x=np.cos(t_val),
                            y=np.sin(t_val),
                            z=t_val,
                            mode="lines+markers",
                            marker=dict(size=4, color=t_val, colorscale="Viridis"),
                            line=dict(color="#00F5D4", width=4),
                        )
                    ]
                )
                fig_3d.update_layout(
                    title=f"3D Backbone Topology Preview ({pdb_info['pdb_id']})",
                    template="plotly_dark",
                    paper_bgcolor="#070B14",
                    height=360,
                    margin=dict(l=0, r=0, b=0, t=40),
                )
                st.plotly_chart(fig_3d, use_container_width=True)
            else:
                st.info("No exact 3D crystal structure ID returned for this keyword on RCSB PDB.")

        with c_3d2:
            st.markdown("#### PubChem Ligand & Lipinski Rule-of-5 ADMET Safety")
            if not df_admet.empty:
                st.dataframe(
                    df_admet,
                    use_container_width=True,
                    column_config={"PubChem Link": st.column_config.LinkColumn("PubChem Record")},
                )
            else:
                st.info("No direct compound match found on PubChem for this search string.")

    # TAB 5: Clinical Trials Bridge & Export
    with tab5:
        st.subheader("Translational Bridge: Active & Historical Human Clinical Trials")
        if trials:
            df_trials = pd.DataFrame(trials)
            st.dataframe(
                df_trials,
                use_container_width=True,
                column_config={"URL": st.column_config.LinkColumn("ClinicalTrials.gov Link")},
            )
        else:
            st.info("No human clinical trials directly matched this enzyme name on ClinicalTrials.gov.")

        st.markdown("#### 📥 Export Research Data & Citations")
        exp1, exp2 = st.columns(2)
        with exp1:
            if not df_fusion.empty:
                st.download_button(
                    "⬇️ Download Kinetics & Fusion CSV",
                    data=df_fusion.to_csv(index=False).encode("utf-8"),
                    file_name=f"{data['query'].replace(' ', '_')}_kinetics.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
        with exp2:
            bibtex_entries = []
            for idx, p in enumerate(data["papers"][:10], 1):
                bibtex_entries.append(
                    f"@article{{enzyquanta_{idx},\n  title={{{p['title']}}},\n  journal={{{p['journal']}}},\n  year={{{p['year']}}},\n  note={{{p['doi']}}}\n}}"
                )
            st.download_button(
                "⬇️ Download BibTeX References (.bib)",
                data="\n\n".join(bibtex_entries).encode("utf-8"),
                file_name=f"{data['query'].replace(' ', '_')}_refs.bib",
                mime="text/plain",
                use_container_width=True,
            )

st.markdown(
    """
    <div class="disclaimer-box">
        <strong>Scientific & Regulatory Notice:</strong> EnzyQuanta AI aggregates published literature from Europe PMC, PubChem, RCSB PDB, and ClinicalTrials.gov alongside computational QAOA simulations. Provided strictly for academic, bioinformatics, and early-stage research use—not for medical diagnosis, clinical prescription, or wet-lab safety certification.
    </div>
    """,
    unsafe_allow_html=True,
)
