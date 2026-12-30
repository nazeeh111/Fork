"""Direct analytical verification of the four intended nominal controls."""

from __future__ import annotations

import math

from fork.nodal import port as port


def equivalents(spec):
    """Recover independent ideal Foster witnesses for the four nominal families."""
    family = spec["family"]
    if family not in ("contact", "ladder", "resonant", "split"):
        return None
    nums = [float(z.split()[-1]) for z in spec["elements"]]
    modes = []

    def add(name, freq, weight):
        modes.append([name, format(freq, ".15g"), format(weight, ".15g")])

    add("contact", 1, 1000 * nums[0])
    add("trace", 1, math.tau * 1e6 * nums[1])
    if family == "contact":
        r, c = nums[2:]
        add("bulk", 1 / (math.tau * r * c), 1000 * r)
    elif family == "ladder":
        # Port impedance is the (1,1) element of (G+sC)^(-1).
        # The two eigenvalues of C^(-1/2)G C^(-1/2) give the poles.
        r1, c1, r2, r3, c2 = nums[2:]
        a = (1 / r1 + 1 / r2) / c1
        d = (1 / r2 + 1 / r3) / c2
        b = 1 / (r2 * math.sqrt(c1 * c2))
        delta = math.hypot(a - d, 2 * b)
        small = (a + d - delta) / 2
        large = (a + d + delta) / 2
        add("bulk", small / math.tau, 1000 * (d - small) / (c1 * small * delta))
        add("bulk", large / math.tau, 1000 * (large - d) / (c1 * large * delta))
    else:
        for i in range(2, len(nums), 3):
            r, c, ind = nums[i : i + 3]
            if abs(r * math.sqrt(c / ind) - 22) > 1e-9:
                raise ValueError("Unregistered quality")
            add("antiresonance", 1 / (math.tau * math.sqrt(c * ind)), 1000 * r)
    return modes
