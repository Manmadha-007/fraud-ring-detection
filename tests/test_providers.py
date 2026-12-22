import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from ring_review.demo import scenario
from ring_review.model import Export, GraphSAGEProvider, MockModelProvider


class Providers(unittest.TestCase):
    def test_mock(self) -> None:
        view = scenario("empty")
        for name, score in zip(
            ("normal", "suspicious", "critical"), (0.1, 0.6, 0.95), strict=True
        ):
            provider = MockModelProvider(name)
            self.assertEqual(provider.info.provider, "mock")
            self.assertEqual(set(provider.predict(view).values()), {score})
        with self.assertRaises(ValueError):
            MockModelProvider("unknown")

    def test_export_boundary(self) -> None:
        view = scenario("empty")
        with TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaisesRegex(RuntimeError, "artifacts"):
                GraphSAGEProvider(path, None)
            (path / "fixture").touch()
            with self.assertRaisesRegex(RuntimeError, "adapter"):
                GraphSAGEProvider(path, None)
            valid = {a.id: 0.25 for a in view.accounts}
            infer = Mock(side_effect=[valid, valid, {}, dict.fromkeys(valid, float("nan"))])
            load = Mock(return_value=Export("test", "fixture", infer))
            model = GraphSAGEProvider(path, load)
            for _ in range(2):
                self.assertEqual(model.predict(view), valid)
            load.assert_called_once_with(path)
            for _ in range(2):
                with self.assertRaises(ValueError):
                    model.predict(view)
