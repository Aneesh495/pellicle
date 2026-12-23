#!/usr/bin/env python3
"""
Pellicle Wafer Surface Topography & Thermal Gradient Map Analyzer
Computes 64-point surface leveling profiles, focal plane tilt vectors,
and thermal chuck expansion gradients across a 300mm silicon substrate.
"""

import math
import sys

def compute_topography_grid(n_points=8):
    if type(n_points) is not int or n_points < 2:
        raise ValueError("grid resolution must be an integer >= 2")
    grid = []
    r_max = 145.0 # mm
    step = (2.0 * r_max) / (n_points - 1)
    
    for row in range(n_points):
        y = r_max - row * step
        row_vals = []
        for col in range(n_points):
            x = -r_max + col * step
            r = math.sqrt(x * x + y * y)
            if r <= r_max:
                # Simulated realistic wafer non-flatness: parabolic bow + 4-fold astigmatic saddle (nm)
                z_bow = 45.0 * (1.0 - (r / r_max)**2)
                z_saddle = 12.0 * (x**2 - y**2) / (r_max**2)
                z_ripple = 3.5 * math.cos(r / 15.0)
                z_total = z_bow + z_saddle + z_ripple
                row_vals.append(z_total)
            else:
                row_vals.append(None)
        grid.append(row_vals)
    return grid

def display_ascii_topography(grid):
    symbols = ['.', ':', '-', '=', '+', '*', '#', '%', '@']
    
    columns = len(grid[0]) if grid else 0
    if any(len(row) != columns for row in grid):
        raise ValueError("expected rectangular topography grid")

    # Find min and max over non-None values
    vals = [v for row in grid for v in row if v is not None]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in vals):
        raise ValueError("expected finite topography sample or None")
    if not vals:
        rows = len(grid)
        print(f"Pellicle Wafer Surface Height Topography ({rows} x {columns}; 0 sampled positions)")
        print("No measured heights in this grid.")
        return
    min_v = min(vals)
    max_v = max(vals)
    span = max_v - min_v
    if not math.isfinite(span):
        raise ValueError("topography height range is not finite")
    v_range = span if span > 0 else 1.0
    
    print("================================================================================")
    rows = len(grid)
    print(f"Pellicle Wafer Surface Height Topography ({rows} x {columns}; {len(vals)} sampled positions)")
    print(f"Height Elevation Range: Min={min_v:.1f} nm, Max={max_v:.1f} nm (PV={max_v - min_v:.1f} nm)")
    print("================================================================================")
    
    for row in grid:
        line = "  "
        for val in row:
            if val is None:
                line += "   "
            else:
                norm = (val - min_v) / v_range
                idx = min(len(symbols) - 1, int(norm * len(symbols)))
                line += f" {symbols[idx]} "
        print(line)
        
    print("================================================================================")
    print(f"Relative height scale: low to high ({' '.join(repr(symbol) for symbol in symbols)})")
    print("================================================================================")

def main():
    grid = compute_topography_grid(10)
    print("Simulated demo: no wafer measurements were read.")
    display_ascii_topography(grid)

if __name__ == '__main__':
    main()
