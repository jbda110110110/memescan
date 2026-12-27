"""Offline tests for memescan core logic (fixture data, no network)."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from memescan.core import (
    best_pair_per_token,
    normalize_pair,
    passes_filters,
    risk_flags,
    sort_pairs,
)

NOW = 1_767_000_000  # pinned epoch seconds; fixture ages derive from this
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "pairs.json")


def load_pairs():
    with open(FIXTURE, encoding="utf-8") as fh:
        raw = json.load(fh)["pairs"]
    return [normalize_pair(p, now=NOW) for p in raw]


class NormalizeTests(unittest.TestCase):
    def setUp(self):
        self.pairs = load_pairs()
        self.by_symbol = {}
        for pair in self.pairs:
            self.by_symbol.setdefault(pair["base_symbol"], []).append(pair)

    def test_fields_and_age(self):
        healthy = self.by_symbol["HCAT"][0]
        self.assertEqual(healthy["chain"], "solana")
        self.assertEqual(healthy["liquidity_usd"], 250000.0)
        self.assertEqual(healthy["volume_24h_usd"], 1200000.0)
        self.assertEqual(healthy["txns_24h"], 5000)
        self.assertAlmostEqual(healthy["age_hours"], 72.0)

    def test_missing_fields_stay_none(self):
        mystery = self.by_symbol["MYS"][0]
        self.assertIsNone(mystery["price_usd"])
        self.assertIsNone(mystery["liquidity_usd"])
        self.assertIsNone(mystery["volume_24h_usd"])
        self.assertIsNone(mystery["fdv_usd"])
        self.assertIsNone(mystery["age_hours"])
        self.assertIsNone(mystery["txns_24h"])


class RiskFlagTests(unittest.TestCase):
    def setUp(self):
        self.pairs = {}
        for p in load_pairs():  # keep first occurrence per symbol
            self.pairs.setdefault(p["base_symbol"], p)

    def test_healthy_pair_has_no_flags(self):
        self.assertEqual(risk_flags(self.pairs["HCAT"]), [])
        self.assertEqual(risk_flags(self.pairs["BDOG"]), [])

    def test_risky_pair_flags_everything(self):
        flags = risk_flags(self.pairs["RFROG"])
        self.assertEqual(
            set(flags),
            {"LOW_LIQUIDITY", "VERY_YOUNG", "HIGH_FDV_TO_LIQUIDITY", "THIN_TXNS"},
        )

    def test_missing_data_produces_no_flags(self):
        # Unknown values must not be treated as bad values.
        self.assertEqual(risk_flags(self.pairs["MYS"]), [])


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.pairs = {}
        for p in load_pairs():  # keep first occurrence per symbol
            self.pairs.setdefault(p["base_symbol"], p)

    def test_chain_filter_is_case_insensitive(self):
        self.assertTrue(passes_filters(self.pairs["BDOG"], chain="BASE"))
        self.assertFalse(passes_filters(self.pairs["BDOG"], chain="solana"))

    def test_min_liquidity_and_volume(self):
        self.assertTrue(
            passes_filters(self.pairs["HCAT"], min_liquidity=100_000, min_volume=1_000_000)
        )
        self.assertFalse(passes_filters(self.pairs["RFROG"], min_liquidity=1_000))
        self.assertFalse(passes_filters(self.pairs["BDOG"], min_volume=100_000))

    def test_max_age(self):
        self.assertTrue(passes_filters(self.pairs["RFROG"], max_age_hours=1))
        self.assertFalse(passes_filters(self.pairs["HCAT"], max_age_hours=24))

    def test_missing_field_fails_its_filter(self):
        mystery = self.pairs["MYS"]
        self.assertFalse(passes_filters(mystery, min_liquidity=1))
        self.assertFalse(passes_filters(mystery, min_volume=1))
        self.assertFalse(passes_filters(mystery, max_age_hours=9999))
        self.assertTrue(passes_filters(mystery))  # no filters set: passes


class SelectionTests(unittest.TestCase):
    def test_best_pair_per_token_picks_highest_liquidity(self):
        best = best_pair_per_token(load_pairs())
        hcat = [p for p in best if p["base_symbol"] == "HCAT"]
        self.assertEqual(len(hcat), 1)
        self.assertEqual(hcat[0]["dex"], "raydium")  # 250K beats orca's 20K
        self.assertEqual(len(best), 4)  # HCAT, RFROG, BDOG, MYS

    def test_sort_by_volume_desc_unknown_last(self):
        ordered = [p["base_symbol"] for p in sort_pairs(load_pairs())]
        self.assertEqual(ordered[0], "HCAT")       # 1.2M volume
        self.assertEqual(ordered[-1], "MYS")       # unknown volume sinks

    def test_sort_by_liquidity_desc_unknown_last(self):
        ordered = sort_pairs(load_pairs(), sort_by="liquidity")
        liquidities = [p["liquidity_usd"] for p in ordered]
        self.assertEqual(liquidities, [250000.0, 50000.0, 20000.0, 800.0, None])

    def test_sort_by_age_youngest_first_unknown_last(self):
        ordered = [p["base_symbol"] for p in sort_pairs(load_pairs(), sort_by="age")]
        self.assertEqual(ordered[:2], ["RFROG", "BDOG"])  # 0.2h, then 10h
        self.assertEqual(ordered[-1], "MYS")              # unknown age sinks

    def test_sort_rejects_unknown_field(self):
        with self.assertRaises(ValueError):
            sort_pairs(load_pairs(), sort_by="price")


if __name__ == "__main__":
    unittest.main()
