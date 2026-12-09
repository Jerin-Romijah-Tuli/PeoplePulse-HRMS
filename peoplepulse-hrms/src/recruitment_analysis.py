"""Module 2 - Recruitment pipeline analytics: time-to-hire, funnel conversion, source performance."""
import pandas as pd
from common import *
import kpis as k

def main():
    c, r = load("candidates"), load("requisitions")
    f, s = k.funnel(c), k.source_performance(c)
    tth = k.time_to_hire_days(c)
    f.to_csv(OUT / "recruitment_funnel.csv", index=False)
    s.to_csv(OUT / "recruitment_source_performance.csv", index=False)
    done = r[r.status == "Filled"]
    ttf = (done.filled_date - done.requisition_date).dt.days
    print("Recruitment funnel\n", f.round(1).to_string(index=False))
    print("\nSource performance\n", s.round(1).to_string(index=False))
    print(f"\nOffer acceptance rate : {k.offer_acceptance_rate(c):.1f}%   (accepted offers / total offers x 100)")
    print(f"Avg time-to-hire      : {tth.mean():.1f} days (application -> offer acceptance), median {tth.median():.0f}")
    print(f"Avg time-to-fill      : {ttf.mean():.1f} days (requisition opened -> position filled)")
    print(f"Open vacancies        : {k.open_vacancies(r)} positions across {int((r.status=='Open').sum())} open requisitions")

if __name__ == "__main__":
    main()
