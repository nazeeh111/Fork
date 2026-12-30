"""Fresh ngspice replay, checking numerical results separately from exact certificates."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fork.io import q, read, require
from fork.spice import measure


def reproduce():
    from fork import expand, foster, frontier, openport, shunt, spice, stress

    from .verify_release import E, R

    def receipt(key):
        return read(R / key / "receipt.json")

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        for k in ("cell", "mixture", "rail"):
            p = receipt(k)
            spice.export(p, out / k / "cone", simulate=True)
            openport.export(p, read(R / k / "boundary.json"), out / k / "passive", True)
        parent = receipt("rail")
        shunt.export(
            parent,
            read(E / "rail/shunts.json"),
            read(R / "rail/shunts.json"),
            out / "filter",
            simulate=True,
        )
        for k in ("revised", "revised/compact"):
            stress.export(
                receipt("rail/revised"), read(R / "rail" / k / "stress.json"), out / k, True
            )
        for source, key in [
            (receipt("rail/revised"), "nominal-repair"),
            (read(R / "bit/g05-r06/initial.json"), "missing-cell"),
        ]:
            expand.export(source, 1, receipt("expanded/" + key), out / key, True)
        dash = read(R / "rail/hidden/pair.json")
        for key, network in dash["networks"].items():
            foster.simulate(network, save=out / "hidden" / key, replay=True)
        foster.simulate(
            read(R / "foster/g05-r06/embedding.json"), save=out / "archive", replay=True
        )
        frontier.export(
            receipt("contact"), read(R / "contact/frontier.json"), out / "price", simulate=True
        )
        from fork.transient import export as steps

        instance = read(R / "stream/model.json")
        tran = steps(instance["spec"], instance["document"], out / "stream", True)
        old = read(R / "stream/replay/ngspice.json")
        for k, item in tran["worlds"].items():
            require(
                max(
                    abs(q(x) - q(y))
                    for x, y in zip(item["drop_mv"], old["worlds"][k]["drop_mv"], strict=True)
                )
                < q("0.002"),
                "Transient response changed",
            )
        print("Cross-checked synthesized, augmented and composed networks", flush=True)
        for key in ("ring", "flat"):
            base = R / "loops" / key
            source = read(base / "fixture.json")
            ref = read(base / "simulator-audit.json")
            vals = measure(source["payload"], ref["frequencies_hz"])
            require(
                max(abs(q(v) - q(w)) for v, w in zip(vals, ref["full_response_mohm"], strict=True))
                < q("1e-5"),
                "Offline source mismatch",
            )
        o = read(E / "octaves/order.json")
        from fork.model import build

        m = build(**o["inputs"])
        hz = [2**i for i in range(o["octaves"])]
        for k in ("light", "heavy"):
            w = o["certificate"][k]
            val = measure(spice.network(m, w), hz)
            require(
                max(abs(q(v) - q(y)) for v, y in zip(val, m.validate(w), strict=True)) < q("1e-5"),
                "Octave replay drift",
            )
        paths = sorted((R / "boards").glob("*/instrument.json"))
        require(len(paths) == 48, "Unexpected circuit count")
        all_err = []
        for p in paths:
            obj = read(p)
            meta = obj["specification"]
            hz = meta["tones_hz"]
            y = measure(meta["elements"], [hz[k] for k in sorted(hz)])
            raw = [
                obj["values_mohm"][k + "." + field] for k in sorted(hz) for field in ("re", "im")
            ]
            delta = max(abs(q(a) - q(b)) for a, b in zip(y, raw, strict=True))
            require(delta < q("1e-5"), "Simulated board differs from archive")
            all_err.append(delta)
        print(
            len(all_err),
            "fresh simulation fixtures, largest difference",
            float(max(all_err)),
            "mOhm",
            flush=True,
        )


if __name__ == "__main__":
    reproduce()
