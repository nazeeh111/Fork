"""Exact finite passive histories and optional numerical resonator realization.

A truncated cosine polynomial need not be nonnegative for the prescribed
moments to come from a positive measure. The Toeplitz test is necessary
and sufficient. The proof path uses rational arithmetic only.
"""

from __future__ import annotations

from .io import Q, items, q, require


def complete(lags, size):
    """Levinson recursion including singular pivots and unspecified tail.

    The data are physical impulse coefficients. All except the first are
    twice the corresponding cosine moment. With no next coefficient we
    set the reflection to zero, never the moment itself.
    """
    values = tuple(q(v) / (2 if j else 1) for j, v in enumerate(items(lags, size)))
    residual = values[0]
    require(residual >= 0, "Negative instantaneous coefficient")
    moments = [residual]
    predictor = []
    for t in range(1, size):
        estimate = sum((a * moments[t - j - 1] for j, a in enumerate(predictor)), Q(0))
        x = values[t] if t < len(values) else estimate
        innovation = x - estimate
        require(
            abs(innovation) <= residual, "The Toeplitz moment matrix is not positive semidefinite"
        )
        if residual and innovation:
            k = innovation / residual
            predictor = [a - k * b for a, b in zip(predictor, reversed(predictor), strict=True)] + [
                k
            ]
            residual *= 1 - k * k
        # For a zero reflection the appended predictor coefficient is
        # zero. It still matters when a later update reverses the vector.
        elif residual:
            predictor.append(Q(0))
        # At a singular pivot the old recurrence holds at all later lags.
        for v in (residual, x):
            require(
                max(v.numerator.bit_length(), v.denominator.bit_length()) <= 32768,
                "Toeplitz certificate coefficient exceeds the arithmetic limit",
            )
        moments.append(x)
    return tuple(moments)


def nodes(moments):
    """Numerical realization by extending a Gram-vector shift to an isometry.

    Only used for SPICE export. Reject inaccurate factorizations rather
    than silently treating a numerical approximation as the certificate.
    """
    import numpy as np

    n = len(moments)
    if moments[0] == 0:
        return []
    c = np.asarray([float(v / moments[0]) for v in moments])
    i = np.arange(n)
    gram = c[np.abs(i[:, None] - i[None, :])]
    eigen, basis = np.linalg.eigh(gram)
    keep = eigen > n * np.finfo(float).eps * eigen[-1]
    vectors = (basis[:, keep] * np.sqrt(eigen[keep])).T
    u, _, vt = np.linalg.svd(vectors[:, 1:] @ vectors[:, :-1].T)
    rotation = u @ vt
    points, axes = np.linalg.eigh((rotation + rotation.T) / 2)
    angles = np.arccos(np.clip(points, -1, 1))
    weights = (axes.T @ vectors[:, 0]) ** 2
    weights[weights < 1e-15] = 0
    recovered = np.cos(i[:, None] * angles) @ weights
    require(
        np.max(np.abs(recovered - c)) <= 2e-8,
        "Inaccurate numerical moment realization. The rational proof is still available.",
    )
    return [
        (float(t), float(w) * float(moments[0]))
        for t, w in zip(angles, weights, strict=True)
        if w > 0
    ]
