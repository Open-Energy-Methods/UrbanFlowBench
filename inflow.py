"""Compare the pilot prescription with measured approach data independently of drift."""
import json
from audit import load
from pilot import profile, reference


def compare():
    af, _ = load()
    u_ref = reference()
    rows = []
    for z, u, *_, k in af:
        inlet_u, inlet_k, _ = profile(z, u_ref)
        rows.append(dict(z_m=z, U_measured=u, U_inlet=round(inlet_u, 7),
                         k_measured=k, k_inlet=round(inlet_k, 7),
                         U_bias_pct=round(100*(inlet_u/u-1), 4),
                         k_bias_pct=round(100*(inlet_k/k-1), 4)))
    return rows


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
