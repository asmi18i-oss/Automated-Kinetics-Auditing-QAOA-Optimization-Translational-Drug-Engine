import re
import time
import json
import requests
import streamlit as st
from google import genai

HEADERS = {
    "User-Agent": "EnzyQuantaAI/1.0 (ORCID: 0009-0006-6385-8700; Computational Research Tool)"
}

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_europe_pmc(query: str, max_results: int = 12) -> list:
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    params = {
        "query": f'({query}) AND (Km OR Vmax OR kcat OR "enzyme kinetics" OR inhibitor)',
        "format": "json",
        "resultType": "core",
        "pageSize": max_results,
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        results = resp.json().get("resultList", {}).get("result", [])
        papers = []
        for r in results:
            doi = r.get("doi", "")
            papers.append({
                "title": r.get("title", "Untitled"),
                "year": r.get("pubYear", "N/A"),
                "journal": r.get("journalTitle", "N/A"),
                "doi": f"https://doi.org/{doi}" if doi else "No DOI",
                "abstract": r.get("abstractText", "") or "",
                "pmid": r.get("pmid", "")
            })
        return papers
    except Exception:
        return []

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_pubchem_compounds(query: str, limit: int = 6) -> list:
    compounds = []
    try:
        search_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{requests.utils.quote(query)}/cids/JSON"
        r = requests.get(search_url, headers=HEADERS, timeout=12)
        if r.status_code != 200:
            return []
        cids = r.json().get("IdentifierList", {}).get("CID", [])[:limit]
        if not cids:
            return []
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
    except Exception:
        pass
    return compounds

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
def fetch_clinical_trials(query: str, max_trials: int = 8) -> list:
    url = "https://clinicaltrials.gov/api/v2/studies"
    params = {"query.term": query, "pageSize": max_trials}
    trials = []
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            for s in r.json().get("studies", []):
                proto = s.get("protocolSection", {})
                id_mod = proto.get("identificationModule", {})
                stat_mod = proto.get("statusModule", {})
                des_mod = proto.get("designModule", {})
                nct = id_mod.get("nctId", "N/A")
                trials.append({
                    "NCT_ID": nct,
                    "Title": id_mod.get("briefTitle", "N/A"),
                    "Status": stat_mod.get("overallStatus", "Unknown"),
                    "Phase": ", ".join(des_mod.get("phases", ["N/A"])),
                    "URL": f"https://clinicaltrials.gov/study/{nct}"
                })
    except Exception:
        pass
    return trials

def extract_kinetics_with_gemini(enzyme_name: str, papers: list) -> dict:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key or not papers:
        return {"records": [], "audit_summary": "API key missing or no papers found."}

    context_blocks = []
    for idx, p in enumerate(papers[:8], 1):
        if p["abstract"]:
            context_blocks.append(
                f"[Paper {idx}] Title: {p['title']} | Year: {p['year']} | DOI: {p['doi']}\nAbstract: {p['abstract'][:1400]}"
            )
    if not context_blocks:
        return {"records": [], "audit_summary": "No abstracts available for extraction."}

    prompt = f"""
You are a strict scientific data extractor for enzyme: "{enzyme_name}".
Extract ONLY numerical kinetic values explicitly written in the provided abstracts.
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
  "audit_summary": "2-3 sentence scientific comparison highlighting any contradictions or differences in Km/pH/temperature across papers."
}}

PAPERS:
{chr(10).join(context_blocks)}
"""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        raw = response.text.strip()
        raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
        return json.loads(raw)
    except Exception as e:
        return {"records": [], "audit_summary": f"Extraction note: {str(e)}"}
