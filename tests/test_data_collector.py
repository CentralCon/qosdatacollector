import json

from data_collector import DataCollector


def test_failed_heartbeat_is_retried(monkeypatch, tmp_path):
    monkeypatch.setenv("SEED_NODE_TOKEN", "test-token")
    monkeypatch.setenv("SEED_NODE_SYNC_URL", "https://example.invalid/heartbeat")
    outcomes = iter([False, True])
    calls = []

    def fake_send(endpoint, token, interval):
        calls.append((endpoint, token, interval))
        return next(outcomes)

    monkeypatch.setattr("data_collector.send_heartbeat", fake_send)
    collector = DataCollector(log_dir=str(tmp_path))

    assert collector.publish_heartbeat() is False
    assert collector.last_heartbeat == 0
    assert collector.publish_heartbeat() is True
    assert len(calls) == 2


def test_heartbeat_requires_explicit_endpoint(monkeypatch, tmp_path):
    monkeypatch.setenv("SEED_NODE_TOKEN", "test-token")
    monkeypatch.delenv("SEED_NODE_SYNC_URL", raising=False)
    collector = DataCollector(log_dir=str(tmp_path))
    assert collector.publish_heartbeat() is False


def test_metric_logs_rotate_with_bounded_backups(tmp_path):
    collector = DataCollector(log_dir=str(tmp_path), max_log_bytes=1, backup_count=2)
    collector.metrics = {"cpu_usage": 1}

    collector.store_data()
    collector.store_data()
    collector.store_data()
    collector.store_data()

    assert (tmp_path / "cpu_usage.json").exists()
    assert (tmp_path / "cpu_usage.json.1").exists()
    assert (tmp_path / "cpu_usage.json.2").exists()
    assert not (tmp_path / "cpu_usage.json.3").exists()

    with (tmp_path / "cpu_usage.json").open(encoding="utf-8") as handle:
        assert isinstance(json.loads(handle.readline())["value"], int)



class FakeEncoder:
    classes_ = ["cpu"]

    def transform(self, values):
        return [0]


class FakeModel:
    def predict(self, values):
        return [0]


def test_predictor_rejects_unseen_event_type():
    from ml_predictor import MLPredictor
    import pytest

    predictor = MLPredictor.__new__(MLPredictor)
    predictor.le = FakeEncoder()
    predictor.model = FakeModel()

    with pytest.raises(ValueError, match="Unknown event_type"):
        predictor.predict("unseen_metric", 42)


def test_predictor_accepts_known_event_type():
    from ml_predictor import MLPredictor

    predictor = MLPredictor.__new__(MLPredictor)
    predictor.le = FakeEncoder()
    predictor.model = FakeModel()

    assert predictor.predict("cpu", 42) == "No Issue"
