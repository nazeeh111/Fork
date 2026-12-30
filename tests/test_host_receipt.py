"""Host receipt integrity tests independent of local source data or a C compiler."""

from copy import deepcopy
from unittest import TestCase

from fork.io import read
from tools.shape_native import OUT, validate_receipt


class HostReceipt(TestCase):
    def test_offline_c_record(self):
        validate_receipt(read(OUT))

    def test_optimizations_cannot_vouch_for_each_other(self):
        original = read(OUT)
        for field, fake in (
            ("totals", {"updates": 0, "streams": 0}),
            ("digests", {"-O0": "0" * 64, "-O2": "0" * 64}),
            ("inputs", "altered"),
            ("outcomes", "0" * 64),
            ("code", {}),
            ("scope", "hardware"),
        ):
            with self.subTest(field=field):
                changed = deepcopy(original)
                changed[field] = fake
                with self.assertRaises(ValueError):
                    validate_receipt(changed)
