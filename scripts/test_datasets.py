"""Network-free fixtures for the data pipeline, run separately from wheel tests."""

import json
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from ring_review.scenarios.records import Payment, Snapshot, project
from scripts.audit_ibm import bank_key
from scripts.pack import build, dump
from scripts.prepare_synthetic import DAY, MIN, TEACHING, export, population, teaching_views
from scripts.verify_datasets import check_inventory


class DatasetTests(unittest.TestCase):
    def test_inventory_rejects_swapped_splits_even_with_correct_total(self) -> None:
        totals = {
            "validation": Counter(
                worlds=1, accounts=1000, payments=6, episodes=1, core_accounts=4
            ),
            "test": Counter(worlds=1, accounts=1000, payments=5, episodes=1, core_accounts=3),
        }
        table = (
            "| Total | 20 | 40 | 60 | 80 | 100 | 120 |\n\n"
            "<!-- relay-v1-inventory -->\n\n"
            "| Validation | 1 | 1,000 | 6 | 0 | 1 | 4 |\n"
            "| Test | 1 | 1,000 | 5 | 0 | 1 | 3 |\n"
            "| Total | 2 | 2,000 | 11 | 0 | 2 | 7 |"
        )
        check_inventory(table, totals)
        swapped = table.replace("1 | 4 |", "1 | 3 |", 1).replace(
            "5 | 0 | 1 | 3 |", "5 | 0 | 1 | 4 |"
        )
        with self.assertRaisesRegex(ValueError, "validation"):
            check_inventory(swapped, totals)

    def test_direct_snapshot_import_is_canonical(self) -> None:
        original = teaching_views()[0].snapshot()
        raw = original.model_dump()
        for key in ("accounts", "payments", "associations"):
            raw[key] = tuple(reversed(raw[key]))
        imported = Snapshot.model_validate(raw)
        self.assertEqual(original, imported)
        self.assertEqual(original.fingerprint(), imported.fingerprint())
        self.assertNotEqual(
            original.fingerprint(),
            original.model_copy(update={"payments": original.payments[:-1]}).fingerprint(),
        )

    def test_malformed_episode(self) -> None:
        world = teaching_views()[0]
        view = world.snapshot()
        ep = world.truth.episodes[0]
        for invalid in (
            replace(ep, relays=[]),
            replace(ep, relays=ep.relays[:1]),
            replace(ep, relays=ep.relays * 2),
            replace(ep, payers=ep.payers[:1]),
            replace(ep, collector=ep.relays[0]),
            replace(ep, witnesses=ep.witnesses[:-1]),
            replace(ep, witnesses=ep.witnesses * 2),
            replace(ep, witnesses=[*ep.witnesses, "missing"]),
            replace(ep, start=ep.start - MIN),
            replace(ep, end=ep.end + MIN),
        ):
            with self.subTest(episode=invalid), self.assertRaises(ValueError):
                replace(world.truth, episodes=[invalid]).validate(view)

        events = {p.id: p for p in view.payments}
        receipt = next(events[k] for k in ep.witnesses if events[k].sender == ep.payers[0])
        for target in (ep.collector, ep.relays[1], None):
            with self.subTest(target=target), self.assertRaises(ValueError):
                ep.validate_paths(
                    {**events, receipt.id: receipt.model_copy(update={"receiver": target})}
                )
        onward = next(events[k] for k in ep.witnesses if events[k].sender == receipt.receiver)
        with self.assertRaises(ValueError):
            ep.validate_paths(
                {
                    **events,
                    onward.id: onward.model_copy(update={"occurred_at": receipt.occurred_at}),
                }
            )

    def test_teaching_pair(self) -> None:
        mixed, settlement = teaching_views()
        a, b = (mixed.snapshot(), settlement.snapshot())
        self.assertEqual((len(a.accounts), len(a.payments), len(a.associations)), (18, 43, 8))
        self.assertEqual((len(b.accounts), len(b.payments), len(b.associations)), (13, 33, 4))
        self.assertLess(set(b.payments), set(a.payments))
        self.assertNotEqual(a.fingerprint(), b.fingerprint())
        self.assertEqual(a, teaching_views()[0].snapshot())
        self.assertEqual(Snapshot.model_validate_json(a.model_dump_json()), a)
        self.assertEqual(len(mixed.snapshot(TEACHING + 4 * MIN).payments), 43)
        self.assertEqual(len(mixed.snapshot(TEACHING + 5 * MIN).payments), 44)
        self.assertEqual(len(settlement.snapshot(TEACHING + 5 * MIN).payments), 34)
        self.assertTrue(not settlement.truth.episodes)
        ep = mixed.truth.episodes[0]
        events = [p for p in a.payments if p.id in ep.witnesses]
        self.assertEqual(
            [(p.occurred_at.strftime("%H:%M"), p.amount_paise) for p in events],
            [
                ("09:00", 48000),
                ("09:02", 52000),
                ("09:06", 44000),
                ("09:29", 46000),
                ("09:40", 85000),
            ],
        )
        self.assertTrue(events[-1].sender == ep.collector and events[-1].receiver is None)
        self.assertEqual(
            len(
                {
                    d.reference
                    for d in a.associations
                    if d.kind == "device" and d.account in ep.relays
                }
            ),
            1,
        )
        self.assertEqual(len({d.reference for d in b.associations if d.kind == "device"}), 2)
        self.assertEqual(sum(p.amount_paise == 10000 for p in b.payments), 8)
        mixed.truth.episodes.clear()
        self.assertEqual(mixed.snapshot(), a)

    def test_duplicates_time_and_unknown_accounts(self) -> None:
        w = teaching_views()[0]
        first = w.payments[0]
        view = w.snapshot()
        w.payments.append(first)
        self.assertEqual(w.snapshot(), view)
        w.payments.reverse()
        self.assertEqual(w.snapshot(), view)
        conflict = first.model_copy(update={"amount_paise": 1})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            project(w.accounts, [first, conflict], [], TEACHING)
        foreign = first.model_copy(update={"sender": "unknown"})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            project(w.accounts, [foreign], [], TEACHING)
        tied = first.model_copy(update={"id": "another"})
        self.assertEqual(len(project(w.accounts, [tied, first], [], TEACHING).payments), 2)

    def test_strict_inputs(self) -> None:
        src = teaching_views()[0].payments[0].model_dump()
        for invalid in (
            {"amount_paise": True},
            {"amount_paise": 0},
            {"amount_paise": 0.5},
            {"currency": "USD"},
            {"role": "relay"},
            {"occurred_at": datetime(2025, 1, 1)},
            {"available_at": src["occurred_at"] - MIN},
        ):
            with self.assertRaises(ValidationError):
                Payment.model_validate({**src, **invalid})

    def test_population_and_export(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        tmp_path = Path(scratch.name)
        w = population(17000, TEACHING)
        v = w.snapshot()
        w.truth.validate(v)
        self.assertEqual(v, population(17000, TEACHING).snapshot())
        self.assertTrue(
            not set(w.people).intersection(population(17001, TEACHING + 10 * DAY).people)
        )
        self.assertLessEqual(
            {
                "household",
                "payroll",
                "merchant",
                "shared_terminal",
                "settlement",
                "ecommerce",
                "subscription",
                "payment_processor",
            },
            set(w.truth.benign_cohorts),
        )
        devices = {
            e.account: e.reference
            for e in v.associations
            if e.kind == "device" and e.occurred_at > TEACHING - DAY
        }
        shared = []
        for ep in w.truth.episodes:
            refs = [devices[a] for a in ep.relays if a in devices]
            shared.append(len(set(refs)) < len(refs))
        self.assertTrue(any(shared) and (not all(shared)))
        export(tmp_path, "example", "train", 17000, w)
        obs = (tmp_path / "observed/train/example.json").read_text()
        self.assertTrue(
            all(
                k not in obs
                for k in ('"seed"', '"core"', '"episode_id"', '"label"', '"benign_cohorts"')
            )
        )
        truth = json.loads((tmp_path / "truth/train/example.json").read_text())
        self.assertEqual(truth["snapshot_id"], v.fingerprint())
        self.assertEqual(len(truth["episodes"]), len(w.truth.episodes))

    def test_banks_and_immutable_output(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        tmp_path = Path(scratch.name)
        self.assertTrue(bank_key("001") == bank_key("01") == bank_key("1"))
        self.assertEqual(bank_key("000"), "0")
        with self.assertRaises(ValueError):
            bank_key("1e5")
        folder = tmp_path / "safe"
        for _ in range(2):
            with build(folder) as stage:
                dump(stage / "manifest.json", {"version": 1})
        with self.assertRaises(FileExistsError), build(folder) as stage:
            dump(stage / "manifest.json", {"version": 2})
        self.assertEqual(json.loads((folder / "manifest.json").read_text()), {"version": 1})
