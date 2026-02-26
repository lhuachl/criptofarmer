from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn


class _MLP(nn.Module):
    def __init__(self, in_features: int = 7):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 3),
        )

    def forward(self, x):
        return self.net(x)


class NeuralEngine:
    def __init__(self, config):
        self.config = config
        model_path = config["models"]["neural_path"]
        self.model_path = Path(model_path)
        self.model = _MLP(in_features=7)
        self.load_model()

    def load_model(self):
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        if self.model_path.exists():
            state = torch.load(self.model_path, map_location="cpu")
            self.model.load_state_dict(state)
        self.model.eval()

    def predict(self, features: dict) -> dict:
        ordered = [
            features.get("hour_utc", 0.0),
            features.get("surprise", 0.0),
            features.get("delta_prev", 0.0),
            features.get("momentum_1m", 0.0),
            features.get("volume_spike", 0.0),
            features.get("volatility_hint", 0.5),
            features.get("direction_hint", 0.0),
        ]
        x = torch.tensor([ordered], dtype=torch.float32)

        with torch.no_grad():
            logits = self.model(x)
            probs = torch.softmax(logits, dim=1).squeeze().tolist()

        labels = ["BEARISH", "NEUTRAL", "BULLISH"]
        max_idx = int(torch.argmax(torch.tensor(probs)).item())
        confidence = float(probs[max_idx])

        directional_score = float(probs[0] + probs[2])
        return {
            "direction": labels[max_idx],
            "tradeability_score": directional_score,
            "confidence": confidence,
            "class_probs": {"bearish": probs[0], "neutral": probs[1], "bullish": probs[2]},
        }

    def train(self, historical_data):
        if not historical_data:
            return {"status": "skipped", "reason": "no_data"}

        optimizer = torch.optim.Adam(self.model.parameters(), lr=1e-3)
        criterion = nn.CrossEntropyLoss()
        self.model.train()

        features = torch.tensor([item["x"] for item in historical_data], dtype=torch.float32)
        labels = torch.tensor([item["y"] for item in historical_data], dtype=torch.long)

        for _ in range(50):
            optimizer.zero_grad()
            logits = self.model(features)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

        torch.save(self.model.state_dict(), self.model_path)
        self.model.eval()
        return {"status": "ok", "loss": float(loss.item())}
