"""Language-model judge step for event classification (run inside an omp Python eval cell, which provides
`judge_batch`; the rest of the pipeline does not need it).

Writes:
- `data/asx/events_judged.csv`  ambiguous lender/creditor headlines accepted as `covenant`/`administration`
  (confidence ≥ 0.5);
- `data/asx/events_rejected.csv` rule-matched `administration` headlines that concern another company
  (P(self) < 0.45).
Then run `uv run python -m arf.pipeline events`.

Usage in eval:  exec(open(f"{R}/scripts/judge_events.py").read())  with R = repo root and the repo's `src` and
`.venv/.../site-packages` on sys.path.
"""
import time

import pandas as pd

from arf import events as E
from arf import pipeline as P

R = str(P.ROOT)
ACCEPT_CONF = 0.5
SELF_MIN = 0.45

uni = pd.read_csv(f"{R}/data/universe/universe.csv").set_index("ticker")["name"]
cmap = P.code_map()
ann = E.load_announcements(sorted({p.stem for p in E.ANN_DIR.glob("*.csv")}))
ann = ann[ann["code"].isin(cmap)]


def _ambiguous(r) -> bool:
    h = r.headline if isinstance(r.headline, str) else ""
    if not E.AMBIGUOUS.search(h) or E.EXCLUDE.search(h) or E.classify_headline(h, r.code):
        return False
    m = E.FOREIGN_PREFIX.match(h)
    return m is None or m.group(1) == r.code


amb = ann[[_ambiguous(r) for r in ann.itertuples()]].reset_index(drop=True)
adm = E.headline_events(ann, cmap)
adm = adm[adm["event_type"] == "administration"].reset_index(drop=True)

Q_SELF = {"self": {"type": "bool", "instructions": (
    "This is an ASX announcement headline lodged by the company named. Answer yes only if the headline indicates "
    "that THIS company itself (or its listed group/parent) has had voluntary administrators, receivers, receivers "
    "and managers or liquidators appointed, or is in or implementing a deed of company arrangement or a scheme of "
    "arrangement with its creditors (including updates on that process). Answer no if it concerns a customer, "
    "supplier, contractor, investee, joint venture, a subsidiary being placed into administration while the group "
    "continues trading normally, or another company."),
    "criteria": {"true": "the announcing company/group itself is in an insolvency or creditor-scheme process",
                 "false": "someone else, or not an insolvency process"}}}
Q_KIND = {"kind": {"type": "choice", "instructions": (
    "Classify this ASX announcement headline lodged by the company named, about the company's own financing."),
    "criteria": {
        "covenant": "the company's lenders/noteholders granted or are negotiating a covenant waiver, amendment, "
                    "forbearance, standstill, default waiver, or lender support because of a breach or expected breach",
        "administration": "the company itself is in administration, receivership, liquidation, a deed of company "
                          "arrangement or a creditors' scheme (including creditor meetings)",
        "refinancing": "routine new, extended or refinanced debt facilities or notes without signs of lender distress",
        "none": "anything else: routine notices to noteholders, interest payments, unrelated business, or about "
                "another company"}}}

state = lambda r, code: {"company": uni.get(cmap.get(code, code), code), "asx_code": code,  # noqa: E731
                         "headline": r.headline}
b_self = judge_batch([state(r, r.code) for r in adm.itertuples()], Q_SELF, intent="Confirm administration events")
b_kind = judge_batch([state(r, r.code) for r in amb.itertuples()], Q_KIND, intent="Classify lender headlines")
while not (b_self.status()["done"] and b_kind.status()["done"]):
    time.sleep(2)
get = lambda d, i: d.get(i, d.get(str(i)))  # noqa: E731
rs, rk = b_self.results(), b_kind.results()
model = b_kind.status().get("model", "")
adm["p_self"] = [get(rs, i)["self"]["bool"] for i in range(len(adm))]
amb["kind"] = [get(rk, i)["kind"]["choice"] for i in range(len(amb))]
amb["conf"] = [get(rk, i)["kind"]["confidence"] for i in range(len(amb))]
acc = amb[amb["kind"].isin(["covenant", "administration"]) & (amb["conf"] >= ACCEPT_CONF)]
pd.DataFrame({"ids_id": acc["ids_id"], "event_type": acc["kind"], "confidence": acc["conf"], "judge_model": model,
              "rule": f"ambiguous lender headline; accept covenant/administration at confidence >= {ACCEPT_CONF}"}
             ).to_csv(f"{R}/data/asx/events_judged.csv", index=False)
rej = adm[adm["p_self"] < SELF_MIN]
pd.DataFrame({"ids_id": rej["ids_id"], "event_type": "administration", "p_self": rej["p_self"], "judge_model": model,
              "reason": f"judge: concerns another company (p_self < {SELF_MIN})"}
             ).to_csv(f"{R}/data/asx/events_rejected.csv", index=False)
print(f"accepted {len(acc)} ambiguous; rejected {len(rej)} administration rule hits")
