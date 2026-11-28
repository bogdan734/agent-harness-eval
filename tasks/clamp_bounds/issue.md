`clamp(15, 0, 10)` returns 0 instead of 10, and `clamp(-5, 0, 10)` returns 10 instead of 0. The bounds are applied the wrong way round.
