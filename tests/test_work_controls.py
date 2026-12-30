from copy import deepcopy
from unittest import TestCase

from fork.io import q, read
from fork.work_spice import netlist
from tools.work_parity import run
from tools.work_records import OUT, jobs, validate, validate_row


class Archive(TestCase):
    def test_equal_time_and_unresolved(self):
        self.assertEqual(run()["open_case"], "unresolved")

    def test_check_all_classes(self):
        seen = set()
        for key, s, port, probe, k, v in jobs():
            group = key.split("/")[0]
            if group in seen:
                continue
            seen.add(group)
            expected = q(v["exact_pj"])
            deck = netlist(s, port, probe, slope=k)
            validate_row(v, deck, expected)
            for name in ("points", "error_pj", "exact_pj", "ngspice_pj", "deck"):
                d = deepcopy(v)
                d.pop(name)
                with self.assertRaises(ValueError):
                    validate_row(d, deck, expected)
            with self.assertRaises(ValueError):
                validate_row(dict(v, error_pj=99999), deck, expected)
        self.assertEqual(seen, {"lines", "sector", "attacks", "seven"})

    def test_execution_receipt(self):
        x = read(OUT)
        validate(x)
        next(iter(x["events"].values()))["exit"] = 1
        with self.assertRaises(ValueError):
            validate(x)
