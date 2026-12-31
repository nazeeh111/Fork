"""Single-file CLI entry point. Bundled cases stay inside the read-only zipapp."""

from __future__ import annotations

import sys


def demo():
    from zipfile import ZipFile

    from fork import check
    from fork.foster import check_hidden
    from fork.frontier import check_frontier
    from fork.io import loads, q, require
    from fork.openport import verify_challenge
    from fork.operations import check_step
    from fork.repair import check_harden
    from fork.shunt import check_qualification
    from tools.work_preview import report

    with ZipFile(sys.argv[0]) as z:

        def read(name):
            return loads(z.read("demo/" + name + ".json"))

        print("FORK    /    CPU verification replay")
        print("Simulation evidence. No device operation or external connection.\n")
        pilot = read("rail/receipt")
        result = check(pilot)
        claim = result["claim"]
        price = result["plan"]
        from fork.instrument_check import check as check_sensors

        def input_file(key):
            return loads(z.read("examples/" + key + ".json"))

        from tools.carryover_preview import explain

        explain(lambda k: input_file("carryover/" + k))
        print()
        from tools.qualify_preview import report as show_qualification

        show_qualification(lambda k: read("qualification/" + k))
        from tools.qualify_preview import meters

        meters(input_file, read, lambda k: read("qualification/" + k))
        print()
        print("01  A 40 mA design under a 10 mA test ceiling")
        report(input_file)
        print("\n02  Servo power path")
        print(
            f"    Limit {claim['limit']} mW. Compatible range {claim['outer'][0]} to {claim['outer'][1]} mW."
        )
        print(
            "    A common response can force", price["adaptive_lower"], "credits of measurements."
        )
        for source in ("ring", "flat"):
            before = pilot
            for i in (1, 2):
                if not before["result"]["plan"]["request"]:
                    break
                path = f"loops/{source}/{i}/"
                obs = read(path + "observation")
                after = read(path + "receipt")
                state = check_step(before, obs, after)
                print(
                    f"    {source:<5}  {obs['action']:<9} {state['status']:<13} {state['plan']['spent']:>2} credits spent"
                )
                before = after
        print("\n03  Break the assumption")
        esc = read("escape/original")
        small = check(esc)
        initial = verify_challenge(esc, read("escape/0/passive"))
        print("    Board 07 with the proposed model", small["status"])
        print("    Board 07 after removing the source topology", initial["status"])
        for step in ("0", "1"):
            next_doc = read(f"escape/{step}/child")
            check_step(esc, read(f"escape/{step}/observation"), next_doc, passive=True)
            esc = next_doc
        full = verify_challenge(esc, read("escape/2/passive"))
        print(
            f"    After direct measurements, loss is at least {float(q(full['infimum'])):.3f} mW. Decision {full['status']}."
        )
        print("\n04  Revise the design")
        repair = check_harden(pilot, read("rail/harden"), radius=1)
        print(
            f"    Under 1 mOhm of omitted series response, certify {repair['basis_points'] / 100:.2f}% of the proposed RMS currents."
        )
        shunt = check_qualification(pilot, read("catalog"), read("rail/shunts"))
        print(
            f"    Separate ripple claim at 80 kHz. Choose {shunt['bounded_selection']['id']} under the declared caps, {shunt['passive_selection']['id']} for any passive source."
        )
        print("\n05  Test what terminal measurements can reveal")
        pair = check_hidden(pilot, read("rail/hidden/pair"))
        print(
            f"    L1 sees {float(pair['first_mVrms'][0]):.2f} or {float(pair['second_mVrms'][0]):.2f} mV even with the same eight terminal samples."
        )
        curve = check_frontier(read("contact/receipt"), read("contact/frontier"))
        print(
            f"    Exact costs as the contact uncertainty grows {[r['minimum'] for r in curve['stages']]}."
        )
        from fork.clocked import check_clock
        from fork.stream import check_stream

        pair = read("stream/model")
        r = check_stream(pair["spec"], pair["document"])
        clock = check_clock(pair["spec"], read("clock/plans/model")["clock"])
        low, high = map(q, r["bracket_ms"])
        print("\n06  What even a continuous sensor can miss")
        print(
            f"    Two step responses can share every reading through {float(low):.4f} ms at 5 mV error."
        )
        print(f"    A signed filter separates their margin classes by {float(high):g} ms.")
        print(
            "    On a 500 ms clock, earliest tick",
            clock["by_tick"],
            "with",
            clock["fixed_reads_upper"],
            "fixed readings.",
        )
        sensors = check_sensors(
            *(input_file("shape/" + key) for key in ("spec", "menu", "instruments"))
        )
        print("\n07  One failed sensor group and one lost record")
        print("    Reserve", ", ".join(sensors["buy"]), f"for {sensors['minimum']} credits.")
        print(
            "    Shared electronics cannot count twice. Only the two clear classes are separated."
        )
        require(
            "numpy" not in sys.modules and "scipy" not in sys.modules, "Unexpected solver import"
        )
        print("\nAll included proofs replayed. Results depend on their stated assumptions.")


def extract(target):
    """Export only known synthetic starter cases, with exclusive writes."""
    from pathlib import Path
    from zipfile import ZipFile

    from fork.io import require, write

    base = Path(target).resolve()
    folders = set()
    with ZipFile(sys.argv[0]) as z:
        for name in z.namelist():
            if name.startswith("examples/"):
                relative = Path(name.removeprefix("examples/"))
                require(
                    len(relative.parts) >= 2
                    and relative.parts[0]
                    in {
                        "rail",
                        "step",
                        "work",
                        "shape",
                        "accelerator",
                        "dual-range",
                        "carryover",
                        "transient",
                    },
                    "Unexpected starter kit",
                )
                path = base / relative
                require(
                    path.resolve().is_relative_to(base), "Destination escapes starter directory"
                )
                write(path, z.read(name))
                folders.add(relative.parts[0])
    print(len(folders), "synthetic design kits and C header in", base)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "example":
        extract(sys.argv[2])
    elif sys.argv[1:] in ([], ["demo"]):
        demo()
    else:
        from fork.cli import main

        raise SystemExit(main())
