"""Anomalib candidates for the Phase 7 comparison.

These are unsupervised: they fit on normal images only and never see the 68
labelled defective training images the baseline uses. That asymmetry is real
and is reported as a finding rather than engineered away — it is part of what
makes the comparison interesting, because the candidate is being asked to match
a supervised model while being told less.

The anomalib torch models are driven directly rather than through Lightning, so
the fold assignment stays under this harness's control and matches the
baseline's folds exactly. The fit protocol is the library's own: accumulate
embeddings in train mode, then call `fit()` for PaDiM or `subsample_embedding()`
for PatchCore, then score in eval mode.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Sequence

import numpy as np
import torch
from anomalib.models.image.padim.torch_model import PadimModel
from anomalib.models.image.patchcore.torch_model import PatchcoreModel
from harness import Split
from PIL import Image

IMAGE_SIZE = 256
BATCH_SIZE = 8
CORESET_RATIO = 0.1

# ImageNet statistics, matching the pretrained backbones the models load.
_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)


def load_tensor(path: Path) -> torch.Tensor:
    image = Image.open(path).convert("RGB").resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
    array = np.array(image, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(array).permute(2, 0, 1)
    return (tensor - _MEAN) / _STD


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


class AnomalibScorer:
    """Common fit/score protocol for the embedding-based candidates."""

    kind = "abstract"
    normalise = True

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed
        self.model: torch.nn.Module | None = None

    def _build(self) -> torch.nn.Module:
        raise NotImplementedError

    def _finalise(self, model: torch.nn.Module) -> None:
        raise NotImplementedError

    def fit(self, split: Split) -> None:
        # Unsupervised by construction: only the normal images are visible.
        good = split.good_paths
        if not good:
            raise ValueError("An unsupervised candidate needs at least one normal image.")
        seed_everything(self.seed)
        model = self._build()
        model.train()
        with torch.no_grad():
            for start in range(0, len(good), BATCH_SIZE):
                batch = torch.stack([load_tensor(p) for p in good[start : start + BATCH_SIZE]])
                model(batch)
        seed_everything(self.seed)
        self._finalise(model)
        model.eval()
        self.model = model

    def score(self, paths: Sequence[Path]) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("score() called before fit()")
        scores: list[float] = []
        with torch.no_grad():
            for start in range(0, len(paths), BATCH_SIZE):
                chunk = list(paths)[start : start + BATCH_SIZE]
                batch = torch.stack([load_tensor(p) for p in chunk])
                output = self.model(batch)
                pred = output.pred_score
                scores.extend(float(value) for value in torch.atleast_1d(pred).flatten())
        return np.asarray(scores, dtype=np.float64)


class PadimScorer(AnomalibScorer):
    kind = "padim_resnet18"
    layers = ("layer1", "layer2", "layer3")

    def _build(self) -> torch.nn.Module:
        return PadimModel(
            backbone="resnet18",
            layers=list(self.layers),
            pre_trained=True,
        )

    def _finalise(self, model: torch.nn.Module) -> None:
        model.fit()


class PatchcoreScorer(AnomalibScorer):
    kind = "patchcore_resnet18"
    layers = ("layer2", "layer3")

    def _build(self) -> torch.nn.Module:
        return PatchcoreModel(
            layers=list(self.layers),
            backbone="resnet18",
            pre_trained=True,
        )

    def _finalise(self, model: torch.nn.Module) -> None:
        model.subsample_embedding(CORESET_RATIO)


CANDIDATES = {
    PadimScorer.kind: PadimScorer,
    PatchcoreScorer.kind: PatchcoreScorer,
}
