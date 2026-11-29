"""Explainable, rule-based recommendation support for OptiHealth 360.

Prototype heuristics only: not validated clinical/operational standards, causal
inference, staffing determinations or automated management decisions.
"""
from __future__ import annotations
import math


def _n(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _f(value, suffix="", digits=1):
    x = _n(value)
    return "Not available" if x is None else f"{x:.{digits}f}{suffix}"


def generate_recommendations(context: dict) -> list[dict]:
    """Return a list of evidence-linked recommendations for a geography."""
    cur = context.get("current", {})
    base = context.get("baseline", {})
    pb = context.get("performance_benchmarks", {})
    wf = context.get("workforce_current", {})
    wb = context.get("workforce_benchmarks", {})
    recs = []

    ed, ed_base = _n(cur.get("ed_4hr_pct")), _n(base.get("ed_4hr_pct"))
    ed_q25 = _n(pb.get("ed_4hr_pct", {}).get("q25"))
    ed_delta = ed - ed_base if ed is not None and ed_base is not None else None
    ed_pressure = (ed_delta is not None and ed_delta <= -5) or (ed is not None and ed_q25 is not None and ed <= ed_q25)

    wait, wait_base = _n(cur.get("elective_wait_weeks")), _n(base.get("elective_wait_weeks"))
    wait_q75 = _n(pb.get("elective_wait_weeks", {}).get("q75"))
    wait_delta = wait - wait_base if wait is not None and wait_base is not None else None
    wait_pressure = (wait_delta is not None and wait_delta >= 2) or (wait is not None and wait_q75 is not None and wait >= wait_q75)

    icu = _n(cur.get("icu_occupancy_pct"))
    icu_q75 = _n(pb.get("icu_occupancy_pct", {}).get("q75"))
    icu_pressure = icu is not None and icu_q75 is not None and icu >= icu_q75

    vacancy, vacancy_q75 = _n(wf.get("vacancy_rate_pct")), _n(wb.get("vacancy_rate_pct", {}).get("q75"))
    doctors, doctors_q25 = _n(wf.get("doctors_per_1000")), _n(wb.get("doctors_per_1000", {}).get("q25"))
    nurses, nurses_q25 = _n(wf.get("nurses_per_1000")), _n(wb.get("nurses_per_1000", {}).get("q25"))
    vacancy_pressure = vacancy is not None and vacancy_q75 is not None and vacancy >= vacancy_q75
    doctor_low = doctors is not None and doctors_q25 is not None and doctors <= doctors_q25
    nurse_low = nurses is not None and nurses_q25 is not None and nurses <= nurses_q25

    if vacancy_pressure or doctor_low or nurse_low:
        evidence = []
        if vacancy_pressure:
            evidence.append(f"Vacancy rate is {_f(vacancy, '%')}, at or above the sample upper quartile ({_f(vacancy_q75, '%')}).")
        if doctor_low:
            evidence.append(f"Doctor density is {_f(doctors)} per 1,000, at or below the sample lower quartile ({_f(doctors_q25)}).")
        if nurse_low:
            evidence.append(f"Nurse density is {_f(nurses)} per 1,000, at or below the sample lower quartile ({_f(nurses_q25)}).")
        recs.append({
            "title": "Review workforce availability and retention",
            "priority": "High" if vacancy_pressure and (ed_pressure or wait_pressure) else "Moderate",
            "signals": evidence,
            "interpretation": "One or more workforce indicators compare unfavourably with this synthetic sample. These country/region measures do not reveal which hospital unit or shift is understaffed.",
            "options": [
                {"name": "Review establishment and recruitment priorities", "action": "Validate funded posts, vacancy duration and critical specialties before deciding whether targeted recruitment is needed.", "trade_off": "Recruitment can address persistent gaps but requires budget, time and a sustainable staffing pipeline."},
                {"name": "Review deployment and workload distribution", "action": "Examine facility-, unit- and shift-level rosters to identify whether qualified staff can be redeployed safely or administrative burdens reduced.", "trade_off": "Redistribution may relieve one service while creating pressure elsewhere; compare skill mix and safe staffing requirements first."},
                {"name": "Strengthen retention and staff support", "action": "Review turnover, workload, supervision, working conditions and locally feasible incentives.", "trade_off": "Incentives and retention measures have recurring costs and should be linked to retention outcomes."},
            ],
            "additional_data": "Unit-level funded posts, staff FTE by grade/specialty, rosters, shift coverage, turnover, overtime and workload are needed before identifying specific units or recommending redistribution."
        })

    burnout, burnout_q75 = _n(wf.get("burnout_index")), _n(wb.get("burnout_index", {}).get("q75"))
    if burnout is not None and burnout_q75 is not None and burnout >= burnout_q75:
        recs.append({
            "title": "Investigate staff workload and burnout",
            "priority": "Moderate",
            "signals": [f"Burnout index is {_f(burnout)}, at or above the sample upper quartile ({_f(burnout_q75)})."],
            "interpretation": "The survey indicator suggests a need to examine staff experience and workload; it does not identify affected professions, units or causes.",
            "options": [
                {"name": "Review workload and rostering", "action": "Examine overtime, shift patterns, vacancies and workload distribution by unit and staff group.", "trade_off": "Rota changes may improve staff experience but can reduce short-term scheduling flexibility."},
                {"name": "Strengthen staff support", "action": "Consider supervision, protected breaks, wellbeing support and retention measures based on staff feedback.", "trade_off": "Support programmes require resources and should be evaluated rather than assumed to reduce burnout."},
            ],
            "additional_data": "Staff survey results by profession/unit, overtime, sickness absence, turnover and shift-level workload."
        })

    if ed_pressure:
        evidence = [f"Latest ED performance: {_f(ed, '%')}."]
        if ed_delta is not None:
            evidence.append(f"Change from the geography's pre-pandemic average: {_f(ed_delta, ' percentage points')}.")
        if ed_q25 is not None:
            evidence.append(f"Selected-quarter sample lower quartile: {_f(ed_q25, '%')}.")
        recs.append({
            "title": "Investigate emergency department flow",
            "priority": "High" if vacancy_pressure or nurse_low else "Moderate",
            "signals": evidence,
            "interpretation": "ED performance is weaker than the chosen reference. Aggregate data cannot determine whether the main issue is arrivals, triage, diagnostics, inpatient boarding, staffing or another process.",
            "options": [
                {"name": "Map patient-flow bottlenecks", "action": "Review arrival-to-triage, diagnostics, decision-to-admit and discharge intervals using local timestamp data.", "trade_off": "Process redesign may require workflow changes and coordination across departments."},
                {"name": "Review peak-period staffing", "action": "Compare demand by hour/day with roster coverage and skill mix before changing shift allocation.", "trade_off": "Moving staff to peak periods can reduce coverage at other times or units."},
                {"name": "Review downstream capacity", "action": "Examine inpatient bed availability, discharge delays and escalation pathways where boarding is documented.", "trade_off": "More ED capacity alone may not resolve bottlenecks elsewhere in the hospital."},
            ],
            "additional_data": "ED arrival volumes, acuity, timestamps, boarding, diagnostics turnaround, discharge delays and shift-level staffing."
        })

    if wait_pressure:
        evidence = [f"Latest median elective wait: {_f(wait, ' weeks')}."]
        if wait_delta is not None:
            evidence.append(f"Change from pre-pandemic average: {_f(wait_delta, ' weeks')}.")
        if wait_q75 is not None:
            evidence.append(f"Selected-quarter sample upper quartile: {_f(wait_q75, ' weeks')}.")
        recs.append({
            "title": "Review elective-care backlog and throughput",
            "priority": "Moderate",
            "signals": evidence,
            "interpretation": "Longer waits may reflect demand, available sessions, cancellations, staffing or pathway delays. The dataset does not identify which factor is responsible.",
            "options": [
                {"name": "Validate and segment the waiting list", "action": "Review list accuracy, clinical priority, waiting-time bands and patients awaiting next steps.", "trade_off": "List validation needs staff time and must preserve fair, clinically appropriate prioritisation."},
                {"name": "Review session utilisation and cancellations", "action": "Examine theatre/clinic sessions, cancellations, unused slots and reasons for lost capacity.", "trade_off": "Additional sessions may require staffing, equipment and funding."},
                {"name": "Identify pathway bottlenecks", "action": "Map delays between referral, diagnostics, pre-operative assessment and treatment.", "trade_off": "Changes in one pathway stage may shift pressure to another service."},
            ],
            "additional_data": "Waiting-list size and urgency, referrals, completed procedures, available sessions, cancellations and pathway timestamps."
        })

    if icu_pressure:
        recs.append({
            "title": "Review critical-care capacity and patient flow",
            "priority": "Moderate",
            "signals": [f"Latest ICU occupancy: {_f(icu, '%')}; selected-quarter sample upper quartile: {_f(icu_q75, '%')}."],
            "interpretation": "Occupancy is high relative to this synthetic sample. Occupancy alone does not show whether capacity is inadequate or whether acuity and length of stay are driving demand.",
            "options": [
                {"name": "Validate staffed and operational ICU capacity", "action": "Compare physical beds with staffed, equipped and temporarily closed beds.", "trade_off": "Opening beds without trained staff, equipment and support services may not create safe capacity."},
                {"name": "Review step-down and discharge pathways", "action": "Examine criteria and delays for transfers to appropriate lower-acuity settings.", "trade_off": "Transfers must remain clinically appropriate and should not be accelerated solely to improve occupancy."},
                {"name": "Review surge readiness", "action": "Assess escalation plans, staffing contingencies and inter-facility transfer arrangements.", "trade_off": "Maintaining surge capacity can have opportunity costs when demand is low."},
            ],
            "additional_data": "Staffed ICU beds, daily occupancy, acuity, length of stay, admissions, discharges and workforce availability."
        })

    if not recs:
        recs.append({
            "title": "Continue routine monitoring and local validation",
            "priority": "Monitor",
            "signals": ["No pressure pattern met the current prototype's heuristic rules for this selection."],
            "interpretation": "This does not establish that services are adequately resourced. The indicators are aggregated, sample-relative and based on synthetic data.",
            "options": [
                {"name": "Review local operational indicators", "action": "Compare the dashboard with facility-level reports, local targets and operational feedback.", "trade_off": "Local data may use different definitions or reporting periods and should be harmonised before comparison."},
                {"name": "Maintain trend monitoring", "action": "Continue reviewing ED performance, waiting times, occupancy and workforce indicators.", "trade_off": "Monitoring should complement, not replace, local operational review."},
            ],
            "additional_data": "Facility-level data would improve identification of specific units, shifts and underlying operational constraints."
        })
    return recs
