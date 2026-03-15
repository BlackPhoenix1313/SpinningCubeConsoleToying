# Spinning cube rendered in console (wireframe)
# Run this script in a terminal that supports ANSI escape sequences.

import math
import shutil
import time
import os
import sys
import threading
import random
from typing import List, Tuple

# Enable ANSI escape sequences on Windows
def enable_vt_mode():
    if os.name == 'nt':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE = -11
            mode = ctypes.c_uint()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
        except Exception:
            pass

# 3D vector utilities
def rotate(vertex: Tuple[float, float, float], ax: float, ay: float, az: float) -> Tuple[float, float, float]:
    x, y, z = vertex
    # Rotate around X
    cosy = math.cos(ay); siny = math.sin(ay)
    cosx = math.cos(ax); sinx = math.sin(ax)
    cosz = math.cos(az); sinz = math.sin(az)

    # Y rotation
    x1 = x * cosy + z * siny
    z1 = -x * siny + z * cosy
    y1 = y
    # X rotation
    y2 = y1 * cosx - z1 * sinx
    z2 = y1 * sinx + z1 * cosx
    x2 = x1
    # Z rotation
    x3 = x2 * cosz - y2 * sinz
    y3 = x2 * sinz + y2 * cosz
    z3 = z2
    return (x3, y3, z3)

# Simple perspective projection
def project(v: Tuple[float, float, float], width: int, height: int, fov: float, viewer_distance: float) -> Tuple[int, int, float]:
    x, y, z = v
    factor = fov / (viewer_distance + z)
    x_proj = x * factor + width / 2
    y_proj = -y * factor + height / 2
    return int(x_proj), int(y_proj), z

# Bresenham line drawing
def draw_line(buffer: List[List[str]], x0: int, y0: int, x1: int, y1: int, char: str = '#'):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < len(buffer[0]) and 0 <= y0 < len(buffer):
            buffer[y0][x0] = char
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy

def clear_screen():
    # Move cursor to home and clear screen
    sys.stdout.write('\x1b[H\x1b[2J')

def render_frame(vertices, edges, width, height, fov, viewer_distance):
    # Initialize buffer
    buffer = [[" "] * width for _ in range(height)]
    projected = []
    for v in vertices:
        px, py, pz = project(v, width, height, fov, viewer_distance)
        projected.append((px, py, pz))
    # Draw edges
    for (i, j) in edges:
        x0, y0, z0 = projected[i]
        x1, y1, z1 = projected[j]
        draw_line(buffer, x0, y0, x1, y1, char='*')
    # Convert buffer to string
    return "\n".join("".join(row) for row in buffer)

def main():
    enable_vt_mode()
    # Allow user to pause/resume the animation by pressing Enter.
    # When resuming, change color to a random red, green, or blue.
    paused = threading.Event()
    color_lock = threading.Lock()
    color = ["\x1b[37m"]  # current color (as list for mutability)
    reset = "\x1b[0m"

    def wait_for_enter():
        while True:
            line = sys.stdin.readline()
            if line == "":
                # EOF (terminal closed) -> exit thread
                break
            with color_lock:
                if paused.is_set():
                    # resume and pick a new random color
                    color[0] = random.choice(["\x1b[31m", "\x1b[32m", "\x1b[34m"])  # red, green, blue
                    paused.clear()
                else:
                    paused.set()

    t = threading.Thread(target=wait_for_enter, daemon=True)
    t.start()
    # Define cube vertices (centered at origin)
    size = 1.0
    vertices = [
        (-size, -size, -size),
        ( size, -size, -size),
        ( size,  size, -size),
        (-size,  size, -size),
        (-size, -size,  size),
        ( size, -size,  size),
        ( size,  size,  size),
        (-size,  size,  size),
    ]
    # Edges between vertices for wireframe
    edges = [
        (0,1),(1,2),(2,3),(3,0),  # back face
        (4,5),(5,6),(6,7),(7,4),  # front face
        (0,4),(1,5),(2,6),(3,7)   # connecting edges
    ]

    width, height = shutil.get_terminal_size((80, 24))
    # To avoid gutter issues, make sure width/height are reasonable
    width = max(40, width)
    height = max(20, height - 2)

    fov = min(width, height) * 0.8
    viewer_distance = 3.5

    ax = ay = az = 0.0
    try:
        while True:
            # Rotate vertices
            rotated = [rotate(v, ax, ay, az) for v in vertices]
            frame = render_frame(rotated, edges, width, height, fov, viewer_distance)
            clear_screen()
            with color_lock:
                sys.stdout.write(color[0] + frame + reset)
            sys.stdout.flush()
            # If paused, don't advance rotation angles (but keep sleeping)
            if not paused.is_set():
                ax += 0.03
                ay += 0.05
                az += 0.02
            time.sleep(1/30)
    except KeyboardInterrupt:
        clear_screen()
        print('Exiting spinning cube')

if __name__ == '__main__':
    main()

   # this is soooo fucking cool