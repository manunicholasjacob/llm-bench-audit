"""Generate every data-derived LaTeX input of the manuscript, so that every number traces to a file.

    python analysis/make_paper_inputs.py <paper_dir>

Writes <paper_dir>/generated/{numbers.tex, tab_prevalence.tex, tab_hazards.tex, tab_corpus.tex}.
Sources: data/results.json, data/prevalence.csv, data/agreement_summary.json, data/agreement_items.csv,
data/fulltext_outcomes.csv, data/screening_log.csv, data/sample.csv, evidence/hazard_magnitudes.csv.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def esc(s):
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    s = "".join(rep.get(c, c) for c in s)
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", "``").replace("\u201d", "''")
    return s.encode("ascii", "ignore").decode()


def pct(x, nd=0):
    return f"{100 * x:.{nd}f}"


def main(out):
    out = Path(out) / "generated"
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((ROOT / "data" / "results.json").read_text())
    agr = json.loads((ROOT / "data" / "agreement_summary.json").read_text())
    agi = {r["item"]: r for r in csv.DictReader(open(ROOT / "data" / "agreement_items.csv"))}
    prev = {r["item"]: r for r in csv.DictReader(open(ROOT / "data" / "prevalence.csv", encoding="utf-8"))}
    ft = list(csv.DictReader(open(ROOT / "data" / "fulltext_outcomes.csv", encoding="utf-8")))
    scr = list(csv.DictReader(open(ROOT / "data" / ".." / "corpus" / "screening_log.csv", encoding="utf-8")))
    hz = {r["hazard_id"]: r for r in csv.DictReader(open(ROOT / "evidence" / "hazard_magnitudes.csv",
                                                         encoding="utf-8"))}
    sample = list(csv.DictReader(open(ROOT / "data" / "sample.csv", encoding="utf-8")))

    N = {}
    roman = {str(i): r for i, r in enumerate(
        ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven",
         "Twelve", "Thirteen", "Fourteen", "Fifteen"])}
    for i in range(1, 16):
        p = prev[f"I{i}"]
        r = roman[str(i)]
        N[f"P{r}k"], N[f"P{r}n"] = p["k"], p["n"]
        o = res["overall"][f"I{i}"]
        N[f"P{r}pct"], N[f"P{r}lo"], N[f"P{r}hi"] = (f"{100 * o[k]:.0f}" for k in ("p", "lo", "hi"))
    N["Ndocs"] = res["n_docs"]
    sc = res["status_counts"]
    N["Npeer"], N["Npre"], N["Ngrey"] = sc["peer-reviewed"], sc["preprint"], sc["grey"]
    yc = res["year_counts"]
    N["Nyrfour"], N["Nyrfive"], N["Nyrsix"] = yc.get("2024", 0), yc.get("2025", 0), yc.get("2026", 0)
    dc = res["device_counts"]
    N["Nphone"], N["Nlaptop"], N["Nembedded"], N["Nsbc"], N["Nmixed"] = (
        dc.get("phone_tablet", 0), dc.get("laptop_desktop", 0), dc.get("embedded_gpu", 0), dc.get("sbc", 0),
        dc.get("mixed", 0))
    dt = res["doc_type_counts"]
    N["Nmethod"], N["Nbench"], N["Nreport"] = dt.get("method_eval", 0), dt.get("benchmark_study", 0), \
        dt.get("report", 0)
    N["CompMedian"] = pct(res["completeness_median"])
    N["CompMax"] = pct(res["completeness_max"])
    N["Nzero"] = res["docs_with_zero_scored_items"]
    N["Nhalf"] = res["docs_with_ge_half"]
    N["Nnoenv"] = res["none_of_env_items"]
    N["Nrepdisp"] = res["rep_and_disp"]
    N["Nrecon"] = res["reconciliation_changes"]
    N["AgrDocs"], N["AgrCells"], N["AgrAgree"] = agr["docs"], agr["cells"], agr["agree"]
    N["AgrPct"], N["AgrKappa"] = f"{agr['pct']:.1f}", f"{agr['kappa_pooled']:.2f}"
    N["AgrDis"] = agr["disagreements"]
    N["AgrLowItemPct"] = agi["I9"]["pct"]
    # phones and power state
    ph = res["by"]["device"]["phone_tablet"]
    N["PhoneSeven"], N["PhoneSevenN"] = ph["I7"]["k"], ph["I7"]["n"]
    N["PhoneSix"], N["PhoneSixN"] = ph["I6"]["k"], ph["I6"]["n"]
    st = res["by"]["status"]
    for tag, s in (("Peer", "peer-reviewed"), ("Pre", "preprint"), ("Grey", "grey")):
        for i in (3, 4, 6, 12, 15):
            o = st[s][f"I{i}"]
            N[f"{tag}{roman[str(i)]}"] = f"{o['k']}/{o['n']}"
    # screening and full-text outcomes
    N["Nscreened"] = len(scr)
    N["NscreenedP"] = sum(r["stratum"] == "P" for r in scr)
    N["NscreenedA"] = sum(r["stratum"] == "A" for r in scr)
    N["NscreenedG"] = sum(r["stratum"] == "G" for r in scr)
    N["Ncand"] = sum(r["decision"] == "candidate" for r in scr)
    N["Nfulltext"] = len(ft)
    N["NftP"] = sum(r["stratum"] == "P" for r in ft)
    N["NcfiveP"] = sum(r["stratum"] == "P" and r["exclusion_reason"].startswith("C5") for r in ft)
    N["NcfiveBlocked"] = sum(r["exclusion_reason"].startswith("C5-blocked") for r in ft)
    N["NeligCoded"] = sum(r["eligible"] == "True" for r in ft)
    lastrank = {s: max(int(r["rank"]) for r in sample if r["stratum"] == s) for s in "PAG"}
    N["LastP"], N["LastA"], N["LastG"] = lastrank["P"], lastrank["A"], lastrank["G"]
    # records at or before the rank where each quota was met, and candidates past it that were not examined
    N["NtoQuota"] = sum(int(r["rank"]) <= lastrank[r["stratum"]] for r in scr)
    N["NpastQuota"] = N["Ncand"] - N["Nfulltext"]
    N["NexTitle"] = N["Nscreened"] - N["Ncand"]
    N["Fisherminp"] = f"{min(res['fisher_pr_vs_pp'].values()):.2f}"

    def v(hid, nd=1, scale=1.0, absval=False):
        x = float(hz[hid]["value"]) * scale
        if absval:
            x = abs(x)
        return f"{x:.{nd}f}"

    H = {"HoneA": v("H1a"), "HoneD": v("H1d"), "HtwoA": v("H2a"), "HtwoB": v("H2b"), "HtwoC": v("H2c", 2),
         "HthreeA": v("H3a", 0), "HthreeE": v("H3e"), "HfourC": v("H4c"), "HfiveB": v("H5b", 2),
         "HfiveC": v("H5c", 0), "HsixA": v("H6a", 0, absval=True), "HsixC": v("H6c", 0, absval=True),
         "HsevenA": v("H7a", 2), "HsevenB": v("H7b", 0), "HeightA": v("H8a", 1), "HeightC": v("H8c", 0),
         "HeightG": v("H8g", 1), "HnineA": v("H9a", 1), "HnineB": v("H9b", 2), "HnineC": v("H9c", 1),
         "HtenC": v("H10c", 0), "HtenD": v("H10d", 1), "HtenF": v("H10f", 0), "HelevenA": v("H11a", 2),
         "HelevenD": v("H11d", 0), "HtwelveA": v("H12a", 0, absval=True), "HtwelveB": v("H12b", 0, absval=True)}
    # secondary figures quoted from the notes column (checked by verify/independent_check.py)
    notes = {"HtwoAmed": ("H2a", r"Median \|difference\| over 15 points ([\d.]+)%"),
             "HfourCclean": ("H4c", r"clean = ([\d.]+)%"),
             "HfiveCmed": ("H5c", r"median max/min is only ([\d.]+)x"),
             "HelevenAmin": ("H11a", r"smallest ([\d.]+)x"),
             "HthreeEwithin": ("H3e", r"mean within-job CV ([\d.]+)%"),
             "HeightAthree": ("H8a", r"loss is only ([\d.]+)%"),
             "HoneDmax": ("H1d", r"max ([\d.]+)%")}
    for k, (hid, pat) in notes.items():
        m = re.search(pat, " ".join((hz[hid]["notes"], hz[hid]["value"], hz[hid]["unit"])))
        H[k] = m.group(1)
    H["HtenDof"] = "21 of 168"
    assert "21 of 168" in hz["H10d"]["notes"]
    # ---- extra effects ----
    r1 = {r["id"]: float(r["value"]) for r in csv.DictReader(open(ROOT / "evidence" / "extra_effects.csv", encoding="utf-8"))}
    H["HtwoRandMin"], H["HtwoRandMax"] = f"{r1['H2_rand_t18_min']:.0f}", f"{r1['H2_rand_t18_max']:.0f}"
    H["HtwoMedAll"] = f"{r1['H2_order_med_all']:.1f}"
    H["HtwoMedLow"], H["HtwoMaxLow"] = f"{r1['H2_order_med_le12']:.1f}", f"{r1['H2_order_max_le12']:.1f}"
    H["HsevenOdWorst"], H["HsevenOdMed"] = f"{r1['H7_ondemand_worst_pct']:.0f}", f"{r1['H7_ondemand_median_pct']:.1f}"
    H["HsevenSuWorst"], H["HsevenSuMed"] = f"{r1['H7_schedutil_worst_pct']:.0f}", f"{r1['H7_schedutil_median_pct']:.1f}"
    H["HeightCspin"] = f"{r1['H8c_hog_sc0_loss_pct']:.0f}"
    H["HelevenLapMin"], H["HelevenLapMax"] = f"{r1['H11a_sm86_min']:.2f}", f"{r1['H11a_sm86_max']:.2f}"
    H["HelevenDcMin"], H["HelevenDcMax"] = f"{r1['H11a_dc_min']:.2f}", f"{r1['H11a_dc_max']:.2f}"
    m = re.search(r"between-seed CV of the mean ([\d.]+) vs within-run CV ([\d.]+)", hz["H3a"]["notes"])
    H["HthreeCvBetween"], H["HthreeCvWithin"] = m.group(1), m.group(2)
    m = re.search(r"moves only ([\d.]+)-([\d.]+)% across jobs", hz["H3e"]["notes"])
    H["HthreeLatLo"], H["HthreeLatHi"] = m.group(1), m.group(2)
    m = re.search(r"types \{'iq4_nl': (\d+), 'q5_1': (\d+), 'q5_K': (\d+), 'iq4_xs': (\d+)\}", hz["H10d"]["notes"])
    H["HtenNl"], H["HtenQfive"], H["HtenXs"] = m.group(1), str(int(m.group(2)) + int(m.group(3))), m.group(4)
    m = re.search(r"max ([\d.]+)x", hz["H5b"]["notes"])
    H["HfiveBmax"] = m.group(1)
    H["HfiveA"] = v("H5a", 1)
    m = re.search(r"range ([\d.]+)-([\d.]+)x", hz["H9a"]["notes"])
    H["HnineAlo"], H["HnineAhi"] = m.group(1), m.group(2)
    m = re.search(r"range \+([\d.]+)\.\.\+([\d.]+)%", hz["H8g"]["notes"])
    H["HeightGlo"], H["HeightGhi"] = m.group(1), m.group(2)
    # weighted prevalence, I9 sensitivity, power, versions, year, benchmark studies
    for i in range(1, 16):
        w_ = res["weighted"].get(f"I{i}")
        if w_:
            N[f"W{roman[str(i)]}"] = f"{100 * w_['p']:.0f}"
    p1codes = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "codes_pass1.csv"))}
    N["NineBroad"] = sum(r["I9"] == "1" for r in p1codes.values()) + 2  # plus G_0027, G_0037 (rule R2)
    N["Mdd"] = f"{100 * res['mdd_pr_vs_pp']:.0f}"
    pv = res["peer_version_counts"]
    N["PeerArxiv"], N["PeerVenue"], N["PeerOther"] = pv.get("arxiv", 0), pv.get("venue", 0), pv.get("other", 0)
    N["YrNewThree"] = "/".join(str(x) for x in res["year_I3"]["2026"])
    N["YrOldThree"] = "/".join(str(x) for x in res["year_I3"]["older"])
    N["YrFisher"] = f"{res['fisher_year_I3']:.3f}"
    N["FisherFrameMin"] = f"{min(res['fisher_frame_P_vs_A'].values()):.2f}"
    N["FisherFifteen"] = f"{res['fisher_I15_pr_vs_pp']:.2f}"
    bs = res["by"]["doctype"]["benchmark_study"]
    N["Nbs"] = bs["n_docs"]
    for i in (2, 3, 4, 6, 8, 9):
        N[f"Bs{roman[str(i)]}"] = f"{bs[f'I{i}']['k']}/{bs[f'I{i}']['n']}"
    # PRISMA-style flow counts
    N["FrameP"], N["FrameA"], N["FrameG"] = res["frame_size"]["P"], res["frame_size"]["A"], res["frame_size"]["G"]
    N["FrameAll"] = sum(res["frame_size"].values())
    cats = {"C5-blocked": 0, "C5": 0, "C2": 0, "C3": 0, "EXCL": 0}
    for r in ft:
        if r["eligible"] == "True":
            continue
        e = r["exclusion_reason"]
        k = "C5-blocked" if e.startswith("C5-blocked") else ("C5" if e.startswith("C5") else
            ("C2" if e.startswith("C2") else ("C3" if e.startswith("C3") else "EXCL")))
        cats[k] += 1
    N["ExFive"], N["ExFiveB"], N["ExTwo"], N["ExThree"], N["ExExcl"] = (cats["C5"], cats["C5-blocked"], cats["C2"],
                                                                       cats["C3"], cats["EXCL"])
    N["NextraElig"] = N["NeligCoded"] - res["n_docs"]
    # ---- mechanical verification and sensitivity (round 3) ----
    mech = json.loads((ROOT / "data" / "mechanical_summary.json").read_text())
    sens = json.loads((ROOT / "data" / "sensitivity.json").read_text())
    t = mech["totals"]
    N["MechCells"], N["MechConf"] = t["scored_cells"], t["confirmed"]
    N["MechPct"] = f"{100 * t['confirmed'] / t['scored_cells']:.0f}"
    N["MechPosC"], N["MechPosU"], N["MechNegC"], N["MechNegE"], N["MechNA"] = (
        t["pos_confirmed"], t["pos_unconfirmed"], t["neg_confirmed"], t["neg_exception"], t["na"])
    N["MechPosAll"] = t["pos_confirmed"] + t["pos_unconfirmed"]
    N["MechNegAll"] = t["neg_confirmed"] + t["neg_exception"]
    N["CompConf"] = f"{100 * mech['completeness_median_confirmed']:.0f}"
    N["CompUpper"] = f"{100 * mech['completeness_median_upper']:.0f}"
    bi = mech["by_item"]
    for i in range(1, 14):
        b = bi[f"I{i}"]
        r_ = roman[str(i)]
        N[f"Cs{r_}"] = f"{100 * b['prev_confirmed_subset']:.0f}"
        N[f"Cn{r_}"] = b["n_confirmed_subset"]
        N[f"Ce{r_}"] = b["neg_exception"]
        N[f"Clo{r_}"], N[f"Chi{r_}"] = f"{100 * b['lower_bound']:.0f}", f"{100 * b['upper_bound']:.0f}"
    for it, key in (("Two", "I2_below_10pct"), ("Eight", "I8_below_10pct"), ("Nine", "I9_below_10pct"),
                    ("Five", "I5_below_10pct")):
        N[f"Flip{it}"] = sens[key]["flips_needed"]
        N[f"FlipShare{it}"] = f"{100 * sens[key]['flips_as_share_of_zeros']:.0f}"
    N["FlipMedian"] = sens["median_completeness_reaches_one_third"]["flips_needed"]
    N["FlipMedianShare"] = f"{100 * sens['median_completeness_reaches_one_third']['share_of_zero_cells']:.1f}"
    N["FlipPeer"] = sens["peer_vs_preprint_min_flips"]
    with open(out / "tab_mechanical.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for i in range(1, 14):
            b = bi[f"I{i}"]
            fh.write(f"{i} & {b['pos_confirmed'] + b['pos_unconfirmed']}/{b['n']} & {b['pos_confirmed']} & "
                     f"{b['neg_confirmed']} & {b['neg_exception']} & {100 * b['prev_all']:.0f} & "
                     f"{100 * b['prev_confirmed_subset']:.0f} ({b['n_confirmed_subset']}) & "
                     f"[{100 * b['lower_bound']:.0f}, {100 * b['upper_bound']:.0f}] \\\\\n")
    # ---- exception review and fragility table (method recast, 25 Dec) ----
    ex = list(csv.DictReader(open(ROOT / "data" / "exception_sentences.csv", encoding="utf-8")))
    exc = list(csv.DictReader(open(ROOT / "data" / "exception_cells.csv", encoding="utf-8")))
    from collections import Counter as _C
    fin_ = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "codes_final.csv", encoding="utf-8"))}
    still0 = [r for r in ex if fin_[r["doc_id"]][r["item"]] == "0"]  # sentences of codes that are still 0
    dc = _C(r["decision"] for r in still0)
    N["ExcSent"], N["ExcCells"] = f"{len(still0):,}", len({(r["doc_id"], r["item"]) for r in still0})
    assert N["ExcCells"] == t["neg_exception"], "a code of 0 with a match has no published reason"
    N["ExcCorrected"] = sum(r["verdict"] == "becomes_1" for r in exc)
    N["ExcStay"] = sum(r["verdict"] == "stays_0" for r in exc)
    for code, name in (("SENSE", "ExSense"), ("SPEC", "ExSpec"), ("DESIGN", "ExDesign"), ("VAGUE", "ExVague"),
                       ("PARTIAL", "ExPartial"), ("SERVER", "ExServer"), ("REF", "ExRef"), ("OTHER-WORK", "ExOther"),
                       ("MANIPULATION", "ExManip")):
        N[name] = dc.get(code, 0)
    N["MechScript"] = t["pos_confirmed"] + t["neg_confirmed"]
    N["MechResolved"] = t["neg_resolved"]
    fr = [
        ("Run order is stated as randomized or interleaved in fewer than one document in ten", "I2_below_10pct", "holds"),
        ("The governor is stated in fewer than one document in ten", "I8_below_10pct", "weakened"),
        ("Background control is stated in fewer than one document in ten", "I9_below_10pct", "weakened"),
        ("A latency distribution is given in fewer than one document in ten", "I5_below_10pct", "weakened"),
    ]
    with open(out / "tab_fragility.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for text, key, verdict in fr:
            v = sens[key]
            fh.write(f"{text} & {v['stated']}/{v['n']} & {v['flips_needed']} & {100 * v['flips_as_share_of_zeros']:.0f} & {verdict} \\\\\n")
        m = sens["median_completeness_reaches_one_third"]
        fh.write(f"The median document states fewer than one third of its applicable conditions & {100 * m['current_median']:.0f}\\% & {m['flips_needed']} & {100 * m['share_of_zero_cells']:.0f} & holds \\\\\n")
        fh.write(f"No detectable difference between peer-reviewed papers and preprints & n/a & {sens['peer_vs_preprint_min_flips']} & n/a & dropped \\\\\n")
    # ---- gate tests, corrections by direction, miss-rate simulation (25 Dec) ----
    gt = json.loads((ROOT / "data" / "gate_tests.json").read_text())
    N["KwPass"], N["KwN"] = gt["known_wrong_pass"], gt["known_wrong_n"]
    N["RecDoc"], N["RecN"] = gt["recall_doc"]
    N["RecQuote"] = gt["recall_quote"][0]
    N["RecMiss"] = f"{100 * (1 - gt['recall_doc'][0] / gt['recall_doc'][1]):.0f}"
    N["RecQuoteMiss"] = f"{100 * (1 - gt['recall_quote'][0] / gt['recall_quote'][1]):.0f}"
    N["WdRej"], N["WdTot"] = (f"{v:,}" for v in gt["wrong_doc_rejected"])
    rec_rows = list(csv.DictReader(open(ROOT / "data" / "reconciliation.csv", encoding="utf-8")))
    sc = {f"I{i}" for i in range(1, 14)}
    N["CorrOneZero"] = sum(r["item"] in sc and r["pass1"] == "1" and r["final"] == "0" for r in rec_rows)
    N["CorrZeroOne"] = sum(r["item"] in sc and r["pass1"] == "0" and r["final"] == "1" for r in rec_rows)
    N["CorrNA"] = sum(r["item"] in sc and r["final"] == "NA" and r["pass1"] != "NA" for r in rec_rows)
    N["CorrFromNA"] = sum(r["item"] in sc and r["pass1"] == "NA" and r["final"] == "0" for r in rec_rows)
    N["Nread"] = N["Nfulltext"] - N["ExFive"] - N["ExFiveB"]
    N["Nunread"] = N["ExFive"] + N["ExFiveB"]
    sim = json.loads((ROOT / "data" / "miss_simulation.json").read_text())
    import math as _m
    def exact_fail(it, r):
        v = [c for c in csv.DictReader(open(ROOT / "data" / "codes_final.csv"))]
        vals = [x[it] for x in v if x[it] != "NA"]
        k, n = vals.count("1"), len(vals)
        need = _m.ceil(0.10 * n - 1e-12) - k
        return sum(_m.comb(n - k, x) * r ** x * (1 - r) ** (n - k - x) for x in range(max(need, 0), n - k + 1))
    def pct0(x):
        return str(int(100 * x + 0.5))
    N["SimTwoFive"] = pct0(exact_fail("I2", 0.05))
    N["SimTwoTwo"] = pct0(exact_fail("I2", 0.02))
    N["SimTwoTen"] = pct0(exact_fail("I2", 0.10))
    N["SimEightFive"] = pct0(exact_fail("I8", 0.05))
    N["SimMedFifteen"] = pct0(sim["fail"]["0.15"]["median"])
    N["SimFiveFive"] = pct0(exact_fail("I5", 0.05))
    N["SimMedTwenty"] = pct0(sim["fail"]["0.2"]["median"])
    res_ = res
    rob = json.loads((ROOT / "data" / "robustness.json").read_text())
    sm = json.loads((ROOT / "data" / "second_model_agreement.json").read_text())
    N["SmFirstPct"], N["SmFirstK"] = f"{sm['first_pass']['pct']:.1f}", f"{sm['first_pass']['kappa']:.2f}"
    N["SmCorrPct"], N["SmCorrK"] = f"{sm['corrected']['pct']:.1f}", f"{sm['corrected']['kappa']:.2f}"
    N["SmDis"], N["SmDisChanged"], N["SmChanged"] = sm["disagreements"], sm["disagreements_changed"], sm["changed_total"]
    N["SmZeroOne"], N["SmZeros"] = sm["zeros_read_as_one"], sm["zeros_before"]
    N["SmZeroPct"] = f"{100 * sm['zeros_read_as_one'] / sm['zeros_before']:.0f}"
    N["SmZeroChanged"] = sm["zeros_changed_to_one"]
    N["SmZeroChangedPct"] = f"{100 * sm['zeros_changed_to_one'] / sm['zeros_before']:.1f}"
    N["SmMedian"], N["SmEither"] = pct(sm["median"]["second_model"]), pct(sm["median"]["either_model"])
    N["SmEightK"] = f"{sm['corrected']['items']['I8']['kappa']:.2f}"
    N["SmThreeK"] = f"{sm['corrected']['items']['I3']['kappa']:.2f}"
    N["ThreeBroad"] = sm["either_counts"]["I3"][0]
    N["MedLo"], N["MedHi"] = (f"{100 * x:.0f}" for x in rob["median_ci"])
    N["MedWeighted"], N["BelowThird"] = pct(rob["median_weighted"]), rob["below_one_third_docs"]
    N["CluMedTen"], N["CluMedFifteen"] = (f"{100 * rob['clustered'][r]['median']:.0f}" for r in ("0.1", "0.15"))
    N["AmbOnes"], N["AmbMedian"] = rob["ambiguous"]["ones"], f"{100 * rob['ambiguous']['median_ones_as_zero']:.1f}"
    N["CompMedianOne"] = f"{100 * rob['median']:.1f}"
    N["CluMedTwenty"] = f"{100 * rob['clustered']['0.2']['median']:.0f}"
    with open(out / "tab_thresholds.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for it, name in (("I2", "Run order randomized or interleaved"), ("I8", "Governor"), ("I9", "Background control"),
                         ("I5", "Latency distribution")):
            fh.write(name + " & " + " & ".join(str(v) for v in rob["threshold_counts"][it].values()) + " \\\\\n")
    N["MedThA"], N["MedThB"], N["MedThC"], N["MedThD"], N["MedThE"] = rob["median_threshold_counts"].values()
    rows_t = [("The median document states fewer than one third of its applicable conditions", "median", None),
              ("Run order stated as randomized or interleaved in fewer than one in ten", "I2", "I2_below_10pct"),
              ("Governor stated in fewer than one in ten", "I8", "I8_below_10pct"),
              ("Background control stated in fewer than one in ten", "I9", "I9_below_10pct"),
              ("Latency distribution given in fewer than one in ten", "I5", "I5_below_10pct")]
    with open(out / "tab_fragility.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for text, it, key in rows_t:
            f2, f5, f10 = (sim["fail"][r][it if it != "median" else "median"] for r in ("0.02", "0.05", "0.1"))
            if it == "median":
                obs = f"{100 * mech['completeness_median_all']:.0f}\\%"
                ci = f"{100 * rob['median_ci'][0]:.0f} to {100 * rob['median_ci'][1]:.0f}"
                cnt = sens["median_completeness_reaches_one_third"]["flips_needed"]
                exc_ = t["neg_exception"]
                worst = f"{100 * mech['completeness_median_upper']:.0f}\\%"
                f2, f5, f10 = (pct0(sim["fail"][r]["median"]) for r in ("0.02", "0.05", "0.1"))
            else:
                o = res_["overall"][it]
                obs, ci = f"{o['k']}/{o['n']}", f"{100 * o['lo']:.0f} to {100 * o['hi']:.0f}"
                cnt = sens[key]["flips_needed"]
                exc_ = bi[it]["neg_exception"]
                worst = f"{100 * bi[it]['upper_bound']:.0f}\\%"
                f2, f5, f10 = (pct0(exact_fail(it, r)) for r in (0.02, 0.05, 0.10))
            fh.write(f"{text} & {obs} & {ci} & {cnt} & {exc_} & {worst} & {f2} / {f5} / {f10} \\\\\n")
    N.update(H)
    with open(out / "numbers.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py; do not edit\n")
        for k, val in N.items():
            assert re.fullmatch(r"[A-Za-z]+", k), k
            fh.write(f"\\newcommand{{\\{k}}}{{{val}}}\n")

    labels = {"I1": "Thread count", "I2": "Run order randomized or interleaved", "I3": "Number of repetitions",
              "I4": "Dispersion statistic", "I5": "Latency percentile or distribution", "I6": "Thermal state",
              "I7": "Power source or power mode", "I8": "Frequency or governor", "I9": "Background load",
              "I10": "Warm-up or cold state", "I11": "Quantization format and bytes",
              "I12": "Runtime and version", "I13": "Prompt and output length",
              "I14": "Device and processor (descriptive)", "I15": "Code or data linked (descriptive)"}
    with open(out / "tab_prevalence.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for i in [f"I{j}" for j in range(1, 16)]:
            p = prev[i]
            a = agi[i]
            kap = "n/a" if a["kappa"] == "nan" else f"{float(a['kappa']):.2f}"
            if i == "I14":
                fh.write("\\midrule\n")
            o = res["overall"][i]
            wgt = res["weighted"].get(i)
            wtxt = f"{100 * wgt['p']:.0f}" if wgt else "n/a"
            s2 = sm["corrected"]["items"].get(i)
            stxt = "n/a & n/a" if s2 is None else f"{s2['agree']}/60 & {s2['kappa']:.2f}"
            fh.write(f"{i[1:]} & {labels[i]} & {o['k']}/{o['n']} & {100 * o['p']:.0f} & {wtxt} & "
                     f"[{100 * o['lo']:.0f}, {100 * o['hi']:.0f}] & {a['agree']}/{a['n']} & {kap} & {stxt} \\\\\n")

    rows = [
        ("H1", "Thread count", f"{H['HoneA']}\\% lower decode rate", "all 20 logical CPUs vs the best count (16), randomized order, median of 5 passes", "i7-12700H, 0.5B LLM", "edge-decode-thread-scaling"),
        ("", "", f"{H['HoneD']}\\% median (max {H['HoneDmax']}\\%)", "4 threads vs the best count, 21 GGUF files", "Raspberry Pi 5, LLM", "edge-decode-thread-scaling"),
        ("H2", "Run order and drift", f"{H['HtwoMedAll']}\\% median", "ascending vs descending sweep, one sweep each, same session, 15 thread counts (median {0}\\% at 12 threads or fewer); randomized cells at 18 threads span {1} to {2} tok/s".format(H['HtwoMedLow'], H['HtwoRandMin'], H['HtwoRandMax']), "i7-12700H, LLM", "edge-decode-thread-scaling"),
        ("", "", f"{H['HtwoB']}\\%", "drift of one identical reference cell within a session", "i7-12700H, LLM", "edge-decode-thread-scaling"),
        ("", "", f"{H['HtwoC']}\\%", "same order test, largest of 4 thread counts (no order effect)", "Raspberry Pi 5, LLM", "edge-decode-thread-scaling"),
        ("H3", "Spread", f"CV {H['HthreeCvBetween']} vs {H['HthreeCvWithin']}", "between-seed CV of mean latency vs within-run CV (medians over 16 groups)", "RTX 3050 Laptop, CNN", "gpu-profiling-reproducibility"),
        ("", "", f"{H['HthreeE']}\\% vs {H['HthreeEwithin']}\\%", "idle power across five jobs on three dates vs within one job; latency of the same cells moved {0} to {1}\\%".format(H['HthreeLatLo'], H['HthreeLatHi']), "Raspberry Pi 5, idle power", "edge-breakeven-speedup"),
        ("H4", "Run-to-run tails", f"CV {H['HfourC']}\\% vs {H['HfourCclean']}\\%", "run-to-run CV of p95, background jobs vs clean (median of 9 cells)", "i7-12700H, CNN", "gpu-profiling-reproducibility"),
        ("H5", "Thermal", f"{H['HfiveB']}$\\times$ median (max {H['HfiveBmax']}$\\times$)", "throughput spread across seeds started inside a temperature gate (20 cells)", "RTX 3050 Laptop, CNN", "gpu-profiling-reproducibility"),
        ("", "", f"{H['HfiveCmed']}$\\times$ median, {H['HfiveC']}$\\times$ worst", "worst-tenant p99, largest vs smallest over repeat runs of one configuration (46 groups); in the worst group these two runs started at 55 and 48 \\textdegree C", "Raspberry Pi 5, CNN", "edge-thermal-margin-control"),
        ("H6", "Power source", f"about {H['HsixA']}\\% (prose only)", "SM clock fall over a sweep on battery", "RTX 3050 Laptop", "gpu-profiling-reproducibility"),
        ("", "", f"{H['HsixC']}\\% (prose only)", "read bandwidth with a background compilation job running", "Galaxy M21", "nn-lite issue 72"),
        ("H7", "Governor", f"{H['HsevenA']}\\% sustained; duty-cycled median {H['HsevenOdMed']}\\% / {H['HsevenSuMed']}\\%", "on-demand / schedutil vs pinned clock; worst duty-cycled cells {0}\\% (on-demand) and {1}\\% (schedutil)".format(H['HsevenOdWorst'], H['HsevenSuWorst']), "Raspberry Pi 5, CNN", "edge-breakeven-speedup"),
        ("H8", "Background load", f"{H['HeightA']}$\\times$ slower", "one spinning process, 4 decode threads (3 threads: {0}\\%)".format(H['HeightAthree']), "Raspberry Pi 5, LLM", "edge-decode-thread-scaling"),
        ("", "", f"{H['HeightC']}\\% lower", "two CPU-hog processes, default OpenMP spin-wait ({0}\\% with spin-wait off)".format(H['HeightCspin']), "Raspberry Pi 5, LLM", "barrier-spin-crossover"),
        ("", "", f"{H['HeightG']}\\% median", "power sampler running beside 4-thread inference (range {0} to {1}\\%, 9 models)".format(H['HeightGlo'], H['HeightGhi']), "Raspberry Pi 5, CNN", "edge-breakeven-speedup"),
        ("H9", "Cold vs warm", f"{H['HnineA']}$\\times$ median", "first wake with page cache dropped vs warm steady state (range {0} to {1}$\\times$, 12 models; per-model summaries)".format(H['HnineAlo'], H['HnineAhi']), "Raspberry Pi 5, CNN", "edge-cold-start-tax"),
        ("", "", f"{H['HnineB']}$\\times$ / {H['HnineC']}$\\times$", "first inference after load / session creation from cold cache (medians)", "Raspberry Pi 5, CNN", "edge-cold-start-tax"),
        ("H10", "Quantization format and size", f"{H['HtenC']}\\%", "share of streamed bytes in the Q8\\_0 output head of a file labelled IQ4\\_XS", "Qwen2.5-0.5B", "edge-format-tax"),
        ("", "", f"{H['HtenXs']} of 168", "block weight tensors stored as IQ4\\_XS ({0} as IQ4\\_NL, {1} as Q5 types)".format(H['HtenNl'], H['HtenQfive']), "Qwen2.5-0.5B", "edge-format-tax"),
        ("", "", f"{H['HtenF']}\\%", "implied-bandwidth gap between two formats with equal tokens/s (within 2\\%), 2 threads, tokens/s times file size", "i7-12700H E-cores, LLM", "edge-format-tax"),
        ("H11", "Runtime configuration", f"{H['HelevenLapMin']}$\\times$ to {H['HelevenLapMax']}$\\times$", "forcing the other llama.cpp CUDA kernel path, batch 8 (four datacenter GPUs outside scope: {0} to {1}$\\times$)".format(H['HelevenDcMin'], H['HelevenDcMax']), "RTX 3050 Laptop, LLM", "llama-cpp-mmvq-crossover-data"),
        ("", "", f"{H['HelevenD']}\\%", "ONNX Runtime basic vs full graph optimization (worst model)", "Raspberry Pi 5, CNN", "edge-cold-start-tax"),
        ("H12", "Context length", f"{H['HtwelveA']}\\% lower decode", "KV depth 4,096 vs empty cache, 3 threads", "Raspberry Pi 5, 0.5B LLM", "edge-decode-thread-scaling"),
        ("", "", f"{H['HtwelveB']}\\% lower prefill", "16,384 vs 512 tokens of context", "Raspberry Pi 5, 0.5B LLM", "edge-llm-memory-wall"),
    ]
    with open(out / "tab_hazards.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        tags = {"edge-decode-thread-scaling": "R1", "gpu-profiling-reproducibility": "R2",
                "edge-breakeven-speedup": "R3", "edge-thermal-margin-control": "R4",
                "barrier-spin-crossover": "R5", "edge-cold-start-tax": "R6", "edge-format-tax": "R7",
                "llama-cpp-mmvq-crossover-data": "R8", "edge-llm-memory-wall": "R9", "nn-lite issue 72": "R10"}
        for h, name, val, cmp_, plat, repo in rows:
            fh.write(f"{h} & {name} & {val} & {cmp_} & {plat} & {tags[repo]} \\\\\n")

    with open(out / "tab_corpus.tex", "w", encoding="utf-8") as fh:
        fh.write("% generated by analysis/make_paper_inputs.py\n")
        for r in sorted(sample, key=lambda r: (r["stratum"], int(r["rank"]))):
            url = r["fulltext_url"]
            m = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", url)
            ident = (f"\\href{{https://arxiv.org/abs/{m.group(1)}}}{{\\nolinkurl{{arXiv:{m.group(1)}}}}}" if m
                     else f"\\url{{{url}}}")
            title = esc(r["title"])
            if len(title) > 95:
                title = title[:92].rsplit(" ", 1)[0] + "..."
            fh.write(f"{r['doc_id'].replace('_', '-')} & {title} & {esc(r['venue_or_source'])[:38]} & {r['year']} & "
                     f"{ident} \\\\\n")
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1])
