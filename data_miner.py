import re
import time
import json
import requests
import streamlit as st

HEADERS = {
    "User-Agent": "EnzyQuantaAI/5.0 (mailto:research@enzyquanta.org; ORCID: 0009-0006-6385-8700)"
}


def _reconstruct_openalex_abstract(inv_index: dict) -> str:
    if not inv_index or not isinstance(inv_index, dict):
        return ""
    pos_map = {}
    for word, positions in inv_index.items():
        for p in positions:
            pos_map[p] = word
    return " ".join(pos_map[i] for i in sorted(pos_map.keys()))


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_literature_multi_source(query: str, max_results: int = 15) -> list:
    papers = []

    # 1. Primary Source: OpenAlex API (Reliable from cloud servers, includes abstracts & DOIs)
    try:
        oa_url = "https://api.openalex.org/works"
        oa_params = {
            "search": query,
            "per-page": max_results,
            "filter": "has_abstract:true",
            "mailto": "research@enzyquanta.org"
        }
        r = requests.get(oa_url, params=oa_params, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            for item in r.json().get("results", []):
                abstract = _reconstruct_openalex_abstract(item.get("abstract_inverted_index"))
                doi = item.get("doi") or "No DOI"
                loc = item.get("primary_location") or {}
                src = loc.get("source") or {}
                papers.append({
                    "title": item.get("title") or "Untitled",
                    "year": str(item.get("publication_year") or "N/A"),
                    "journal": src.get("display_name") or "Scientific Journal",
                    "doi": doi,
                    "abstract": abstract,
                })
    except Exception:
        pass

    # 2. Secondary Source: Europe PMC fallback
    if len(papers) < 5:
        try:
            epmc_url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
            epmc_params = {
                "query": query,
                "format": "json",
                "resultType": "core",
                "pageSize": max_results,
            }
            resp = requests.get(epmc_url, params=epmc_params, headers=HEADERS, timeout=15)
            if resp.status_code == 200:
                for r in resp.json().get("resultList", {}).get("result", []):
                    doi_raw = r.get("doi", "")
                    papers.append({
                        "title": r.get("title", "Untitled"),
                        "year": str(r.get("pubYear", "N/A")),
                        "journal": r.get("journalTitle", "N/A"),
                        "doi": f"https://doi.org/{doi_raw}" if doi_raw else "No DOI",
                        "abstract": r.get("abstractText", "") or "",
                    })
        except Exception:
            pass

    return papers


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_pubchem_compounds_v5(query: str, limit: int = 6) -> list:
    clean_term = re.sub(
        r"\b(glucosidase|synthetase|synthase|reductase|oxidase|dehydrogenase|kinase|hydrolase|esterase|transferase|lyase|isomerase|ligase)\b",
        "",
        query,
        flags=re.IGNORECASE,
    ).strip()
    search_terms = [clean_term, query] if (clean_term and clean_term.lower() != query.lower()) else [query]

    compounds = []
    for term in search_terms:
        try:
            search_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{requests.utils.quote(term)}/cids/JSON"
            r = requests.get(search_url, headers=HEADERS, timeout=12)
            if r.status_code != 200:
                continue
            cids = r.json().get("IdentifierList", {}).get("CID", [])[:limit]
            if not cids:
                continue
            cid_str = ",".join(map(str, cids))
            prop_url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid_str}/property/"
                "Title,MolecularFormula,MolecularWeight,XLogP,HBondDonorCount,HBondAcceptorCount,CanonicalSMILES/JSON"
            )
            time.sleep(0.3)
            pr = requests.get(prop_url, headers=HEADERS, timeout=12)
            if pr.status_code == 200:
                for item in pr.json().get("PropertyTable", {}).get("Properties", []):
                    compounds.append({
                        "CID": item.get("CID"),
                        "Name": item.get("Title", f"CID-{item.get('CID')}"),
                        "Formula": item.get("MolecularFormula", "N/A"),
                        "MW": float(item.get("MolecularWeight", 0) or 0),
                        "XLogP": float(item.get("XLogP", 0) or 0),
                        "HBD": int(item.get("HBondDonorCount", 0) or 0),
                        "HBA": int(item.get("HBondAcceptorCount", 0) or 0),
                        "SMILES": item.get("CanonicalSMILES", ""),
                        "PubChem_URL": f"https://pubchem.ncbi.nlm.nih.gov/compound/{item.get('CID')}"
                    })
            if compounds:
                break
        except Exception:
            continue
    return compounds


def fetch_europe_pmc(query: str, max_results: int = 15) -> list:
    return fetch_literature_multi_source(query, max_results)


def fetch_pubchem_compounds(query: str, limit: int = 6) -> list:
    return fetch_pubchem_compounds_v5(query, limit)


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_pdb_structure(query: str) -> dict:
    search_url = "https://search.rcsb.org/rcsbsearch/v2/query"
    payload = {
        "query": {
            "type": "terminal",
            "service": "full_text",
            "parameters": {"value": query}
        },
        "return_type": "entry",
        "request_options": {"paginate": {"start": 0, "rows": 1}}
    }
    try:
        r = requests.post(search_url, json=payload, headers=HEADERS, timeout=12)
        if r.status_code == 200:
            hits = r.json().get("result_set", [])
            if hits:
                pdb_id = hits[0]["identifier"]
                info_r = requests.get(f"https://data.rcsb.org/rest/v1/core/entry/{pdb_id}", headers=HEADERS, timeout=10)
                title = info_r.json().get("struct", {}).get("title", pdb_id) if info_r.status_code == 200 else pdb_id
                return {
                    "pdb_id": pdb_id,
                    "title": title,
                    "url": f"https://www.rcsb.org/structure/{pdb_id}"
                }
    except Exception:
        pass
    return {"pdb_id": "", "title": "Not Found", "url": ""}


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_clinical_trials_and_who(query: str, max_trials: int = 10) -> list:
    trials = []

    # 1. ClinicalTrials.gov v2 API
    try:
        url = "https://clinicaltrials.gov/api/v2/studies"
        params = {"query.term": query, "pageSize": max_trials}
        r = requests.get(url, params=params, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            for s in r.json().get("studies", []):
                proto = s.get("protocolSection", {})
                id_mod = proto.get("identificationModule", {})
                stat_mod = proto.get("statusModule", {})
                des_mod = proto.get("designModule", {})
                nct = id_mod.get("nctId", "N/A")
                trials.append({
                    "Registry_Source": "ClinicalTrials.gov (US/Global)",
                    "Trial_or_Report_ID": nct,
                    "Title": id_mod.get("briefTitle", "N/A"),
                    "Status": stat_mod.get("overallStatus", "Unknown"),
                    "Phase": ", ".join(des_mod.get("phases", ["N/A"])),
                    "URL": f"https://clinicaltrials.gov/study/{nct}"
                })
    except Exception:
        pass

    # 2. WHO ICTRP / CTRI / EU-CTR Indexed Reports via OpenAlex
    try:
        who_url = "https://api.openalex.org/works"
        who_params = {
            "search": f'"{query}" AND ("WHO" OR "World Health Organization" OR "ICTRP" OR "clinical trial" OR "CTRI")',
            "per-page": 6,
            "mailto": "research@enzyquanta.org"
        }
        wr = requests.get(who_url, params=who_params, headers=HEADERS, timeout=15)
        if wr.status_code == 200:
            for item in wr.json().get("results", []):
                doi = item.get("doi") or item.get("id", "")
                yr = item.get("publication_year", "N/A")
                trials.append({
                    "Registry_Source": "WHO ICTRP / Global Report",
                    "Trial_or_Report_ID": f"WHO-IDX-{yr}",
                    "Title": item.get("title", "WHO / Global Clinical Report"),
                    "Status": f"Published / Indexed ({yr})",
                    "Phase": "WHO / Multi-Registry",
                    "URL": doi
                })
    except Exception:
        pass

    # 3. Direct WHO ICTRP Live Search Portal Link
    encoded_q = requests.utils.quote(query)
    trials.append({
        "Registry_Source": "WHO ICTRP Live Portal",
        "Trial_or_Report_ID": "WHO-ICTRP-LIVE",
        "Title": f"Direct WHO International Clinical Trials Search for: {query}",
        "Status": "Live WHO Database Query",
        "Phase": "All Phases (Global)",
        "URL": f"https://trialsearch.who.int/?Title={encoded_q}"
    })

    return trials


def fetch_clinical_trials(query: str, max_trials: int = 10) -> list:
    return fetch_clinical_trials_and_who(query, max_trials)


def _get_gemini_key() -> str:
    # Check multiple common secret key names automatically
    for k in ["GEMINI_API_KEY", "GOOGLE_API_KEY", "API_KEY"]:
        val = st.secrets.get(k, "")
        if val and str(val).strip():
            return str(val).strip()
    return ""


def extract_kinetics_with_gemini(enzyme_name: str, papers: list) -> dict:
    api_key = _get_gemini_key()
    if not api_key:
        return {
            "records": [],
            "audit_summary": "⚠️ GEMINI_API_KEY not found! Go to Manage App -> Settings -> Secrets and add: GEMINI_API_KEY = \"your_key\""
        }
    if not papers:
        return {"records": [], "audit_summary": "No research papers found for this query."}

    context_blocks = []
    for idx, p in enumerate(papers[:12], 1):
        if p["abstract"]:
            context_blocks.append(
                f"[Paper {idx}] Title: {p['title']} | Year: {p['year']} | DOI: {p['doi']}\nAbstract: {p['abstract'][:1500]}"
            )
    if not context_blocks:
        return {"records": [], "audit_summary": "Papers retrieved, but abstracts were empty."}

    prompt = f"""
You are a strict scientific data extractor for enzyme: "{enzyme_name}".
Extract ONLY numerical kinetic or biochemical values explicitly written in the provided abstracts (Km, Vmax, kcat, optimum pH, optimum temperature, or IC50).
NEVER guess, estimate, or invent numbers. If a value is not explicitly stated, output null.

Return ONLY valid JSON with this exact schema:
{{
  "records": [
    {{
      "substrate_or_ligand": "string",
      "km_value": number or null,
      "km_unit": "mM or uM or null",
      "vmax_value": number or null,
      "vmax_unit": "string or null",
      "kcat_value": number or null,
      "kcat_unit": "s^-1 or min^-1 or null",
      "ph": number or null,
      "temp_c": number or null,
      "year": "string",
      "doi": "string",
      "exact_quote": "exact short sentence from abstract proving the number"
    }}
  ],
  "audit_summary": "2-3 sentence scientific comparison highlighting any differences or agreements in Km/pH/temperature/properties across papers."
}}

PAPERS:
{chr(10).join(context_blocks)}
"""

    # Direct Gemini REST API call (works reliably without SDK version conflicts)
    for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1}
            }
            resp = requests.post(endpoint, json=payload, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                raw = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
                return json.loads(raw)
            elif resp.status_code in (400, 403):
                err_msg = resp.json().get("error", {}).get("message", resp.text)
                return {"records": [], "audit_summary": f"Gemini API Key Error ({resp.status_code}): {err_msg}"}
        except Exception as e:
            last_err = str(e)
            continue

    return {"records": [], "audit_summary": f"Gemini connection issue: {locals().get('last_err', 'Unknown error')}"}
