from scripts.export_phase0_dataset import build_phase0_dataset


def test_build_phase0_dataset_basic_shape_and_columns():
    events = [
        {
            "id": 1,
            "scraped_at": "2026-02-26T13:15:00+00:00",
            "actual": "2.5",
            "forecast": "2.0",
            "previous": "1.9",
            "country": "united states",
            "event_name": "CPI",
        }
    ]
    predictions = [
        {
            "event_id": 1,
            "llm_direction_hint": "BULLISH",
            "llm_volatility_hint": 0.8,
        }
    ]

    frame = build_phase0_dataset(events, predictions)

    assert len(frame) == 1
    assert "surprise" in frame.columns
    assert "label" in frame.columns
    assert frame.iloc[0]["label"] in {"BULLISH", "BEARISH", "NEUTRAL"}
