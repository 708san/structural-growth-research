"""Offline JSON interface. No network, trading, or implicit unit conversion."""
import argparse
import json
from pathlib import Path
from analysis.metrics import finite
from analysis.engine import scenario, assess
from analysis.reverse import implied_growth
from analysis.evidence import validate
from analysis.funding import funding_valuation
import hashlib
from datetime import date
from analysis.observations import validate_observations, decode_observation
from analysis.comparison import breakdown
from analysis.review import review_status
from analysis.periods import annual_periods, quarterly_periods
from analysis.transition import transition, START as TRANSITION_START, TERMINAL as TRANSITION_TERMINAL, FIELDS as TRANSITION_FIELDS
from analysis.industry import ANNUAL_MODELS
from analysis.adoption import market_adoption, competitive_capture, ADOPTION_START, ADOPTION_FIELDS, CAPTURE_START, CAPTURE_FIELDS
from analysis.linked_finance import linked_finance, LINK_START, LINK_FIELDS, LINK_TERMINAL
from analysis.consolidation import segment_projection, consolidate, segment_id, SEGMENT_FIELDS, COMMON_FIELDS, BASIS

RUBRIC=Path(__file__).resolve().parents[1]/"methodology/rubric.json"
RISK_IDS={"liquidity","accounting","shareholder","technology","rights","regulation"}
MODELS={
    "scenario": (scenario, {"current_cap":"money","market":"money","share":"ratio","margin":"ratio","pe":"multiple","dilution":"ratio","years":"years"}),
    "reverse_dcf": (implied_growth, {"revenue":"money","margin":"ratio","years":"years","wacc":"ratio","terminal_growth":"ratio","cash":"money","debt":"money","target_equity":"money"})
}

FUNDING_FIELDS={k:"money" for k in ("revenue","cash_opex","capex","working_capital_increase","cash_tax","cash_interest","debt_net_flow","equity_raise","minimum_cash")}
FUNDING_FIELDS.update(gross_margin="ratio",issue_price="price_per_share")
FUNDING_START={"initial_cash":"money","initial_shares":"shares","current_cap":"money","terminal_profit":"money","terminal_pe":"multiple"}

def run(record):
    if not isinstance(record,dict) or type(record.get("schema_version")) is not int or record.get("schema_version") not in (1,2):
        raise ValueError("unsupported record")
    if not isinstance(record.get("sources"),list) or not isinstance(record.get("claims"),list) or not all(isinstance(x,dict) for x in record["sources"]+record["claims"]):
        raise ValueError("invalid evidence collections")
    errors=validate(record)
    if errors:
        raise ValueError("; ".join(errors))
    claims={c["id"]:c for c in record["claims"]}
    strict=record["schema_version"]==2
    entity=record.get("entity")
    if strict and (not isinstance(entity,str) or not entity.strip()):
        raise ValueError("entity required")
    observations=validate_observations(record.get("observations"),claims,date.fromisoformat(record["as_of"])) if strict else {}
    def linked(refs):
        return isinstance(refs,list) and bool(refs) and all(isinstance(r,str) and r in claims and claims[r]["kind"]!="unknown" for r in refs)
    def observed(refs):
        return linked(refs) and any(claims[r]["kind"] in ("fact","third_party","company_claim") for r in refs)
    currency=record.get("currency")
    unit=record.get("money_unit")
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or unit not in ("units","thousands","millions","billions"):
        raise ValueError("invalid currency or money unit")
    rubric=json.loads(RUBRIC.read_text(encoding="utf-8"))
    if record.get("rubric_version")!=rubric["version"]:
        raise ValueError("rubric version mismatch")
    ratings=record.get("ratings")
    if not isinstance(ratings,dict) or set(ratings)!=set(rubric["weights"]):
        raise ValueError("rating keys mismatch")
    for key,r in ratings.items():
        if not isinstance(r,dict) or "value" not in r:
            raise ValueError("invalid rating")
        if r["value"] is not None and (not linked(r.get("claim_ids")) or r.get("confidence") not in ("low","medium","high") or not r.get("reason")):
            raise ValueError("rating lacks rationale or evidence: "+key)
    risks=record.get("risks")
    if not isinstance(risks,dict) or set(risks)!=RISK_IDS:
        raise ValueError("risk checklist incomplete")
    for r in risks.values():
        if not isinstance(r,dict) or r.get("state") not in ("clear","unresolved","confirmed") or not r.get("reason"):
            raise ValueError("invalid risk")
        if r["state"]!="unresolved" and not observed(r.get("claim_ids")):
            raise ValueError("risk evidence missing")
    assessment=assess(rubric["weights"],{k:r["value"] for k,r in ratings.items()},[r["state"] for r in risks.values()])
    assessment["breakdown"]=breakdown(rubric["weights"],{k:r["value"] for k,r in ratings.items()})
    review=review_status(record.get("review"),claims)
    outputs=[]
    def decode(inputs,spec,quantity_unit=None):
        if not isinstance(inputs,dict) or set(inputs)!=set(spec):
            raise ValueError("model inputs mismatch")
        args={}
        bases={}
        for k,u in spec.items():
            item=inputs[k]
            expected={"money":currency+":"+unit,"shares":"shares:"+unit,"price_per_share":currency+"/share"}.get(u,u)
            if u in ("quantity","money_per_quantity"):
                if not quantity_unit:
                    raise ValueError("quantity unit required")
                expected=("quantity:" if u=="quantity" else currency+":"+unit+"/quantity:")+quantity_unit
            if strict:
                o=decode_observation(item,expected,observations,k,entity)
                item={"value":o["value"],"unit":o["unit"],"claim_ids":o["claim_ids"]}
            if not isinstance(item,dict) or not finite(item.get("value")) or not linked(item.get("claim_ids")):
                raise ValueError("missing number or basis: "+k)
            if item.get("unit")!=expected:
                raise ValueError("unit mismatch: "+k)
            args[k]=item["value"]
            bases[k]=sorted(set(claims[r]["kind"] for r in item["claim_ids"]))
        return args,bases
    models=record.get("models",[])
    if not isinstance(models,list):
        raise ValueError("models must be list")
    for model in models:
        if not isinstance(model,dict):
            raise ValueError("invalid model")
        kind=model.get("kind")
        periods=None
        if kind=="funding_valuation":
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!=set(FUNDING_START)|{"years"}:
                raise ValueError("funding inputs mismatch")
            args,bases=decode({k:inputs[k] for k in FUNDING_START},FUNDING_START)
            if not isinstance(inputs["years"],list) or not 1<=len(inputs["years"])<=50:
                raise ValueError("invalid funding horizon")
            pairs=[decode(y,FUNDING_FIELDS) for y in inputs["years"]]
            if strict:
                periods=annual_periods(inputs["years"],observations,date.fromisoformat(record["as_of"]))
            args["years"]=[p[0] for p in pairs]
            bases["years"]=[p[1] for p in pairs]
            result=funding_valuation(**args)
            if result["status"]!="modeled_funded":
                assessment["gate"]="hold"
        elif kind=="quarterly_transition":
            if not strict or model.get("scope")!="whole_company":
                raise ValueError("quarterly transition requires strict v2 whole-company scope")
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!=set(TRANSITION_START)|set(TRANSITION_TERMINAL)|{"quarters"}:
                raise ValueError("quarterly transition inputs mismatch")
            start={k:inputs[k] for k in TRANSITION_START}
            args,bases=decode(start,TRANSITION_START)
            for v in start.values():
                o=observations[v["observation_id"]]
                if o["period_start"]!=record["as_of"] or o["period_end"]!=record["as_of"] or o["kind"]=="company_forecast":
                    raise ValueError("transition opening stock must be at cutoff")
            qs=inputs["quarters"]
            if not isinstance(qs,list) or not 4<=len(qs)<=200 or len(qs)%4:
                raise ValueError("invalid transition horizon")
            pairs=[decode(q,TRANSITION_FIELDS) for q in qs]
            periods=quarterly_periods(qs,observations,date.fromisoformat(record["as_of"]))
            terminal,terminal_bases=decode({"terminal_pe":inputs["terminal_pe"]},TRANSITION_TERMINAL)
            o=observations[inputs["terminal_pe"]["observation_id"]]
            if o["period_start"]!=periods[-1]["end"] or o["period_end"]!=periods[-1]["end"] or o["kind"]=="actual":
                raise ValueError("terminal PE must be a future endpoint assumption")
            args.update(terminal)
            bases.update(terminal_bases)
            args["quarters"]=[p[0] for p in pairs]
            bases["quarters"]=[p[1] for p in pairs]
            result=transition(**args)
            result["money_unit"]=currency+":"+unit
            if result["status"]!="modeled_funded":
                assessment["gate"]="hold"
        elif kind in ("segment_projection","consolidated_operations"):
            if not strict:
                raise ValueError("segment aggregation requires strict v2")
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!={"years"} or not isinstance(inputs["years"],list) or not 1<=len(inputs["years"])<=50:
                raise ValueError("invalid segment annual inputs")
            if model.get("basis")!=BASIS:
                raise ValueError("explicit external-only basis required")
            if kind=="segment_projection":
                sid=model.get("segment_id")
                if not segment_id(sid) or model.get("scope")!="segment:"+sid:
                    raise ValueError("explicit segment scope required")
                scope="segment:"+sid
                spec=SEGMENT_FIELDS
            else:
                if model.get("scope")!="whole_company" or not linked(model.get("coverage_claim_ids")):
                    raise ValueError("whole-company coverage rationale required")
                scope="corporate_unallocated"
                spec=COMMON_FIELDS
            pairs=[decode(y,spec) for y in inputs["years"]]
            periods=annual_periods(inputs["years"],observations,date.fromisoformat(record["as_of"]))
            if any(observations[v["observation_id"]]["scope"]!=scope for y in inputs["years"] for v in y.values()):
                raise ValueError("segment or corporate observation scope mismatch")
            years=[p[0] for p in pairs]
            bases={"years":[p[1] for p in pairs]}
            if kind=="segment_projection":
                result=segment_projection(years)
                result["segment_id"]=sid
            else:
                ids=model.get("source_model_indices")
                expected=model.get("expected_segment_ids")
                if not isinstance(ids,list) or len(ids)<2 or any(type(j) is not int or not 0<=j<len(outputs) for j in ids) or len(set(ids))!=len(ids):
                    raise ValueError("distinct earlier segment models required")
                segments={}
                used_refs=set()
                for j in ids:
                    src=outputs[j]
                    definition=models[j]
                    sid=definition.get("segment_id")
                    if src["kind"] not in set(ANNUAL_MODELS)|{"competitive_capture","segment_projection"}:
                        raise ValueError("source must be a leaf operating model")
                    if not segment_id(sid) or sid in segments or definition.get("scope")!="segment:"+sid or definition.get("basis")!=BASIS:
                        raise ValueError("duplicate or invalid segment scope/basis")
                    if src.get("periods")!=periods or src["result"].get("money_unit")!=currency+":"+unit:
                        raise ValueError("segment period or money unit mismatch")
                    # Verify input scope at the operating leaf. Adoption market inputs can be shared
                    # as market assumptions, but not the operating leaf's own observations.
                    def refs(items):
                        for v in items.values():
                            if isinstance(v,list):
                                for row in v:
                                    yield from refs(row)
                            else:
                                yield v["observation_id"]
                    rids=set(refs(definition["inputs"]))
                    if rids&used_refs or any(observations[r]["scope"]!="segment:"+sid for r in rids):
                        raise ValueError("overlapping or mis-scoped segment observations")
                    used_refs.update(rids)
                    segments[sid]=src["result"]["years"]
                result=consolidate(segments,expected,years)
                result["source_model_indices"]=ids
                result["coverage_claim_ids"]=model["coverage_claim_ids"]
            result["money_unit"]=currency+":"+unit
        elif kind=="linked_finance":
            if not strict:
                raise ValueError("linked finance requires schema_version=2")
            # A reference to an already executed model prevents circularity and double counting.
            source_index=model.get("source_model_index")
            if type(source_index) is not int or not 0<=source_index<len(outputs):
                raise ValueError("linked finance needs earlier operating model index")
            source=outputs[source_index]
            if source["kind"] not in set(ANNUAL_MODELS)|{"competitive_capture","consolidated_operations"}:
                raise ValueError("linked source must be operating model")
            if model.get("scope")!="whole_company" or models[source_index].get("scope")!="whole_company":
                raise ValueError("linked model requires explicit whole-company scope")
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!=set(LINK_START)|set(LINK_TERMINAL)|{"years"}:
                raise ValueError("linked finance inputs mismatch")
            start_inputs={k:inputs[k] for k in LINK_START}
            args,bases=decode(start_inputs,LINK_START)
            for v in start_inputs.values():
                o=observations[v["observation_id"]]
                if o["period_start"]!=record["as_of"] or o["period_end"]!=record["as_of"] or o["kind"]=="company_forecast":
                    raise ValueError("linked opening stock must be at cutoff")
            if not isinstance(inputs["years"],list) or not 1<=len(inputs["years"])<=50:
                raise ValueError("invalid linked horizon")
            pairs=[decode(y,LINK_FIELDS) for y in inputs["years"]]
            periods=annual_periods(inputs["years"],observations,date.fromisoformat(record["as_of"]))
            if periods!=source["periods"]:
                raise ValueError("operating and financial periods mismatch")
            terminal,terminal_bases=decode({"terminal_pe":inputs["terminal_pe"]},LINK_TERMINAL)
            o=observations[inputs["terminal_pe"]["observation_id"]]
            if o["period_start"]!=periods[-1]["end"] or o["period_end"]!=periods[-1]["end"] or o["kind"]=="actual":
                raise ValueError("terminal PE must be a future endpoint assumption")
            args.update(terminal)
            bases.update(terminal_bases)
            args["years"]=[p[0] for p in pairs]
            bases["years"]=[p[1] for p in pairs]
            if source["kind"]=="consolidated_operations":
                refs=list(start_inputs.values())+[inputs["terminal_pe"]]+[v for y in inputs["years"] for v in y.values()]
                if any(observations[v["observation_id"]]["scope"]!="whole_company" for v in refs):
                    raise ValueError("consolidated finance requires whole-company observations")
            result=linked_finance(source["result"]["years"],**args)
            if source["kind"]=="consolidated_operations":
                result["operating_scope"]="declared_consolidated_segments"
            result["money_unit"]=currency+":"+unit
            result["source_model_index"]=source_index
            if result["status"]!="modeled_funded":
                assessment["gate"]="hold"
        elif kind in ("market_adoption","competitive_capture"):
            if not strict:
                raise ValueError("adoption/capture requires schema_version=2")
            quantity_unit=model.get("quantity_unit")
            market_id=model.get("market_id")
            if not isinstance(quantity_unit,str) or not quantity_unit.strip() or quantity_unit!=quantity_unit.strip() or any(c in quantity_unit for c in ":/"):
                raise ValueError("explicit quantity unit required")
            if not isinstance(market_id,str) or not market_id.strip() or market_id!=market_id.strip():
                raise ValueError("explicit market ID required")
            fn,start_spec,row_spec=(market_adoption,ADOPTION_START,ADOPTION_FIELDS) if kind=="market_adoption" else (competitive_capture,CAPTURE_START,CAPTURE_FIELDS)
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!=set(start_spec)|{"years"}:
                raise ValueError("adoption/capture inputs mismatch")
            start_inputs={k:inputs[k] for k in start_spec}
            args,bases=decode(start_inputs,start_spec,quantity_unit)
            for v in start_inputs.values():
                o=observations[v["observation_id"]]
                if o["period_start"]!=record["as_of"] or o["period_end"]!=record["as_of"] or o["kind"]=="company_forecast":
                    raise ValueError("opening stock must be point-in-time at cutoff")
            if not isinstance(inputs["years"],list) or not 1<=len(inputs["years"])<=50:
                raise ValueError("invalid adoption/capture horizon")
            pairs=[decode(y,row_spec,quantity_unit) for y in inputs["years"]]
            periods=annual_periods(inputs["years"],observations,date.fromisoformat(record["as_of"]))
            args["years"]=[p[0] for p in pairs]
            bases["years"]=[p[1] for p in pairs]
            if kind=="competitive_capture":
                source_index=model.get("source_model_index")
                if type(source_index) is not int or not 0<=source_index<len(outputs):
                    raise ValueError("capture needs earlier adoption model")
                source=outputs[source_index]
                if source["kind"]!="market_adoption" or source["periods"]!=periods:
                    raise ValueError("capture source kind/period mismatch")
                if source["result"]["quantity_unit"]!=quantity_unit or source["result"]["market_id"]!=market_id:
                    raise ValueError("capture source market/unit mismatch")
                args["market_years"]=source["result"]["years"]
            result=fn(**args)
            result.update(quantity_unit=quantity_unit,market_id=market_id,money_unit=currency+":"+unit)
            if kind=="competitive_capture":
                result["source_model_index"]=source_index
        elif kind in ANNUAL_MODELS:
            if not strict:
                raise ValueError("annual industry models require schema_version=2")
            quantity_unit=model.get("quantity_unit")
            if not isinstance(quantity_unit,str) or not quantity_unit.strip() or quantity_unit!=quantity_unit.strip() or any(c in quantity_unit for c in ":/"):
                raise ValueError("explicit quantity unit required; no colon or slash")
            fn,start_spec,row_spec=ANNUAL_MODELS[kind]
            inputs=model.get("inputs")
            if not isinstance(inputs,dict) or set(inputs)!=set(start_spec)|{"years"}:
                raise ValueError("industry inputs mismatch")
            start_inputs={k:inputs[k] for k in start_spec}
            args,bases=decode(start_inputs,start_spec,quantity_unit)
            for v in start_inputs.values():
                o=observations[v["observation_id"]]
                if o["period_start"]!=record["as_of"] or o["period_end"]!=record["as_of"] or o["kind"]=="company_forecast":
                    raise ValueError("opening stock must be point-in-time at cutoff")
            if not isinstance(inputs["years"],list) or not 1<=len(inputs["years"])<=50:
                raise ValueError("invalid industry horizon")
            pairs=[decode(y,row_spec,quantity_unit) for y in inputs["years"]]
            periods=annual_periods(inputs["years"],observations,date.fromisoformat(record["as_of"]))
            args["years"]=[p[0] for p in pairs]
            bases["years"]=[p[1] for p in pairs]
            result=fn(**args)
            result["quantity_unit"]=quantity_unit
            result["money_unit"]=currency+":"+unit
        elif kind in MODELS:
            fn,spec=MODELS[kind]
            args,bases=decode(model.get("inputs"),spec)
            result=fn(**args)
        else:
            raise ValueError("unknown model")
        output={"kind":kind,"result":result,"basis_kinds":bases}
        if strict:
            def kinds(items):
                return {k:([kinds(y) for y in v] if isinstance(v,list) else observations[v["observation_id"]]["kind"]) for k,v in items.items()}
            output["observation_kinds"]=kinds(model["inputs"])
        if periods is not None:
            output["periods"]=periods
        outputs.append(output)
    digest=hashlib.sha256(json.dumps(record,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return {"review":review,"assessment":assessment,"models":outputs,"input_sha256":digest,"rubric_version":rubric["version"],"limitations":"Structural checks only; not verification of source truth or investment merit."}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("record",type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(run(json.loads(args.record.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        parser.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
