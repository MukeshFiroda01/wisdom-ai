"""Alternative noise-tolerant Mealy learner: majority denoising + EDSM.

This keeps prefix-conditioned label aggregation separate from the EDSM-style
state-merging strategy, allowing the two post-denoising merge algorithms to be
compared without changing either established baseline.
"""
from __future__ import annotations

from typing import Sequence

from research.nra_event.stateful_edsm import EDSMMealy, discover_edsm_mealy
from research.nra_event.stateful_noise_tolerant import prefix_majority_denoise
from research.nra_event.stateful_primitives import Trace


def discover_noise_tolerant_edsm(
    examples: Sequence[Trace],
) -> EDSMMealy | None:
    """Denoise repeated prefix/event labels, then run the EDSM-style learner."""
    if not examples:
        return None
    denoised = prefix_majority_denoise(examples)
    return discover_edsm_mealy(denoised)
