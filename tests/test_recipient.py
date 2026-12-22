import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from fastapi.testclient import TestClient

from ring_review.app import create_app
from ring_review.demo import scenario
from ring_review.model import Export, GraphSAGEProvider, MockModelProvider
from ring_review.payments import Ledger, Policy, RequestPayment
from ring_review.replay import fresh
from ring_review.scenarios.records import Account, Payment, Snapshot


class RecipientRisk(unittest.TestCase):
    def history(self) -> Snapshot:
        view = scenario("relay")
        p = Payment(
            sender="e",
            receiver="a",
            amount_paise=65500,
            kind="transfer",
            id="closer",
            occurred_at=view.cutoff - timedelta(minutes=1),
            available_at=view.cutoff,
        )
        return Snapshot(
            cutoff=view.cutoff,
            accounts=view.accounts,
            payments=(*view.payments, p),
            associations=view.associations,
        )

    def test_recipient_score_and_cycle(self) -> None:
        view, demo = fresh(self.history())
        self.assertFalse(
            any(p.sender == demo.payer or p.receiver == demo.payer for p in view.payments)
        )
        request = RequestPayment(
            request_id="paid", sender=demo.payer, receiver=demo.recipient, amount_paise=30000
        )
        ledger = Ledger(view, MockModelProvider(), Policy())
        prior = ledger.begin(request)
        self.assertEqual(prior.status, "pending")
        self.assertEqual(ledger.view, view)
        verify = ledger.complete(prior)
        self.assertEqual(verify.status, "verification_required")
        if not verify.assessment:
            self.fail("Missing assessment")
        self.assertEqual(verify.assessment.contributors, (demo.recipient,))
        self.assertEqual(verify.assessment.account_scores[demo.payer], 10)
        self.assertTrue(verify.assessment.evidence.cycles)
        with TemporaryDirectory() as folder:
            bundle = Path(folder)
            (bundle / "fixture").touch()
            infer = Mock(
                return_value={
                    a.id: 0.91 if a.id == demo.recipient else 0.01 for a in view.accounts
                }
            )
            provider = GraphSAGEProvider(bundle, lambda _: Export("test", "test", infer))
            held = Ledger(view, provider, Policy())
            self.assertEqual(held.initiate(request).status, "held")
            self.assertEqual(held.view, view)
            infer.assert_called_once_with(view)

    def test_names_do_not_raise_risk(self) -> None:
        view = scenario("empty")
        plain = Snapshot(
            cutoff=view.cutoff,
            payments=(),
            associations=(),
            accounts=tuple(Account(id=k, opened_at=view.cutoff) for k in ("X", "C")),
        )
        ledger = Ledger(plain, MockModelProvider(), Policy())
        result = ledger.initiate(
            RequestPayment(request_id="try", sender="X", receiver="C", amount_paise=30000)
        )
        self.assertEqual(result.status, "settled")

    def test_phased_events(self) -> None:
        with TestClient(create_app(None, None), base_url="http://localhost") as client:
            csrf = client.get("/v1/demo", headers={"x-demo": "local"}).json()["csrf"]
            client.headers.update({"origin": "http://localhost", "x-csrf-token": csrf})
            with client.websocket_connect("ws://localhost/v1/events?phases=1") as socket:
                payment = client.post(
                    "/v1/payments",
                    json={
                        "request_id": "test",
                        "sender": "a",
                        "receiver": "b",
                        "amount_paise": 30000,
                    },
                ).json()
                pending = socket.receive_json()
                self.assertEqual(
                    pending, {"id": payment["id"], "event": "attempt", "status": "pending"}
                )
                self.assertEqual(socket.receive_json()["event"], "payment")
                self.assertEqual(socket.receive_json()["decision"], "allow")
