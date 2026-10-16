#!/usr/bin/env python3
"""One hypothetical finite-range example; never reads measured benchmark data.

Run: python3 benchmark/packed_minimum/finite_fit_example.py
The sole prechosen parameter set is a=b=1, K=33*131072, N=33*n.
Times have arbitrary units. This is not a performance measurement.
"""

from fractions import Fraction
import json
import math


def main():
    a = b = Fraction(1)
    k = 33 * 131072
    points = []
    previous = None
    for exponent in range(10, 21):
        n = 1 << exponent
        size = 33 * n
        per_item = a + b * Fraction(size, size + k)
        time = size * per_item
        assert size < time < 2 * size
        point = {
            'vertex_equivalent_n': n, 'N': size,
            'T_exact': str(time), 'T': float(time),
            'T_per_N_exact': str(per_item), 'T_per_N': float(per_item),
            'adjacent_alpha': None if previous is None else
                math.log(float(time / previous[1])) / math.log(size / previous[0]),
        }
        points.append(point)
        previous = size, time

    menu = (
        ('1', lambda size: 1), ('lgN', math.log2),
        ('N', lambda size: size), ('NlgN', lambda size: size * math.log2(size)),
        ('N^2', lambda size: size * size),
        ('N^3', lambda size: size * size * size),
    )
    fits = []
    mean_time = sum(point['T'] for point in points) / len(points)
    for name, basis in menu:
        xs = [basis(point['N']) for point in points]
        coefficient = sum(point['T'] * x for point, x in zip(points, xs)) / sum(x*x for x in xs)
        sse = sum((point['T'] - coefficient*x)**2 for point, x in zip(points, xs))
        normalized_rms = math.sqrt(sse / len(points)) / mean_time
        fits.append({'model': name, 'coefficient': coefficient, 'sse': sse,
                     'normalized_rms': normalized_rms,
                     'normalized_rms_percent': 100 * normalized_rms})
    winner = min(fits, key=lambda fit: fit['normalized_rms'])['model']
    assert len(points) == 11 and len(fits) == 6
    assert winner == 'NlgN'
    print(json.dumps({
        'schema': 'hypothetical_bounded_cost_finite_fit_v1',
        'hypothetical': True, 'measured_data_read': False,
        'parameter_sets_evaluated': 1,
        'parameters': {'a': 1, 'b': 1, 'K': k, 'N': '33*n'},
        'time_unit': 'arbitrary', 'formula': 'N*(a+b*N/(N+K))',
        'objective': 'zero-intercept least squares; RMS residual divided by mean(T)',
        'logarithm_base': 2, 'points': points, 'fits': fits, 'selected_model': winner,
    }, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
