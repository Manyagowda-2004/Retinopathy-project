"""progression.py

Simple heuristic progression predictor for diabetic retinopathy stages.

This module provides a conservative, non-clinical heuristic to estimate
the likely next DR stage and an approximate timeline (in months) if
no treatment is taken. These are heuristics meant for software demo and
testing purposes only — they are NOT a medical device and should not be
used as clinical advice.

If you have longitudinal labeled data (patient -> [stage_t0, stage_t1, ...])
we can replace these heuristics with a trained progression model.
"""

from typing import Dict, Optional, Tuple

# Stage indices must match your classifier's order
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

# Heuristic transitions: for each current stage index return a tuple
# (predicted_next_stage_index, median_months_to_progression, range_months, base_confidence)
# These numbers are illustrative and conservative. Adjust as needed.
_HEURISTIC_TRANSITIONS = {
    0: (1, 18, (12, 24), 0.60),   # Healthy -> Mild
    1: (2, 12, (8, 18), 0.65),    # Mild -> Moderate
    2: (4, 18, (12, 24), 0.60),   # Moderate -> Severe (some go to Proliferative)
    3: (4, 9, (6, 12), 0.70),     # Proliferate -> Severe (or advanced complications)
    4: (3, 9, (6, 12), 0.55),     # Severe -> Proliferative (complex progression)
}


def predict_progression(current_stage_idx: int, risk_factors: Optional[Dict[str, float]] = None) -> Dict:
    """Predict next DR stage and timeline using a simple heuristic.

    Args:
        current_stage_idx: integer index of the current predicted stage
        risk_factors: optional dict of risk modifiers (e.g., {'hba1c': 8.2, 'duration_years': 10})

    Returns:
        dict with keys: 'current_stage', 'predicted_next_stage', 'confidence',
        'median_months', 'range_months', 'note'
    """
    if current_stage_idx not in range(len(CLASS_NAMES)):
        raise ValueError('Invalid stage index')

    # Base heuristic
    next_idx, median_months, months_range, base_conf = _HEURISTIC_TRANSITIONS.get(
        current_stage_idx, (current_stage_idx, 24, (12, 36), 0.40)
    )

    conf = base_conf

    # Apply simple risk factor adjustments (non-exhaustive)
    note_parts = []
    if risk_factors:
        # Higher HbA1c increases speed and confidence
        hba1c = risk_factors.get('hba1c')
        if hba1c is not None:
            try:
                h = float(hba1c)
                if h >= 8.0:
                    conf = min(0.95, conf + 0.10)
                    median_months = max(1, int(median_months * 0.7))
                    note_parts.append('High HbA1c: faster progression')
                elif h <= 6.5:
                    conf = max(0.20, conf - 0.10)
                    median_months = int(median_months * 1.2)
                    note_parts.append('Good glycemic control: slower progression')
            except Exception:
                pass

        duration = risk_factors.get('diabetes_duration_years')
        if duration is not None:
            try:
                d = float(duration)
                if d >= 10:
                    conf = min(0.95, conf + 0.05)
                    note_parts.append('Long diabetes duration: slightly higher risk')
            except Exception:
                pass

    note = ' | '.join(note_parts) if note_parts else 'Heuristic estimate; not clinical advice.'

    return {
        'current_stage': CLASS_NAMES[current_stage_idx],
        'predicted_next_stage': CLASS_NAMES[next_idx],
        'confidence': round(float(conf), 3),
        'median_months': int(median_months),
        'range_months': (int(months_range[0]), int(months_range[1])),
        'note': note,
    }


def example():
    # quick example
    print(predict_progression(2, {'hba1c': 9.1, 'diabetes_duration_years': 12}))


if __name__ == '__main__':
    example()
