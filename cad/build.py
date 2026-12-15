# Copyright 2026 VarioBot contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Build VarioBot parts in mm, +X forward, +Y left, Z from each floor underside."""

import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STL = HERE.parent / 'assembly' / 'stl'
R, WALL, FLOOR = 112.5, 3, 3
STANDOFF_R = 104
STANDOFF_ANGLES = (0, 75, 180, 285)
GRID_PITCH, HOLE = 20, 3.4
MOBILITY_PITCH, CONTROLLER_PITCH, POWER_PITCH = 33, 43, 28
LIDAR_STANDOFF = 60
ROOF_POSTS = [(x, y) for x in (-70, 70) for y in (-70, 70)]
LIDAR_HOLES = [(28, 28), (28, -28), (-42, -20), (-42, 20)]
BATTERY, STRAP_W = (74, 65), 20
# The toggle's axis is radial at SWITCH_ANGLE, with its lever and cover swinging along the wall.
SWITCH_ANGLE, SWITCH_Z = 135, (POWER_PITCH + FLOOR) / 2
# Guard plate span along the wall from the bushing axis, from the switch model.
SWITCH_PLATE = (-14, 26.7)
URC_EDGE, URC_Z = -70, 15
URC_HOLES = [(URC_EDGE + x, y) for x in (4.5, 105.5) for y in (-40.5, 40.5)]
IMU_HOLES = [(-12.7, 10.16), (12.7, 10.16)]
PASSAGES = [(-16, side * 75, 16, side * 93) for side in (-1, 1)]
TIES = [(-3, side * y, 3, side * (y + 2)) for side in (-1, 1) for y in (65, 70)]


def standoffs():
    return [
        (STANDOFF_R * math.cos(math.radians(a)), STANDOFF_R * math.sin(math.radians(a)))
        for a in STANDOFF_ANGLES
    ]


def switch_axes():
    """Radial and tangential unit vectors of the switch, with the guard hinge along +tangent."""
    a = math.radians(SWITCH_ANGLE)
    return (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0)


class Script:

    def __init__(self):
        self.cmds = []

    def cmd(self, command, **params):
        self.cmds.append({'command': command, 'params': params})

    def cyl(self, name, d, h, base, op, axis='Z', body=None, targets=None):
        self.cmd(
            'solid.cylinder',
            name=name,
            diameter=d,
            height=h,
            base=base,
            axis=axis,
            operation=op,
            **({'body_name': body} if body else {'targets': targets}),
        )

    def box(self, name, x, y, z, u, v, w, op, body=None, targets=None):
        self.cmd(
            'solid.box',
            name=name,
            length=abs(u - x),
            width=abs(v - y),
            height=abs(w - z),
            corner=[min(x, u), min(y, v), min(z, w)],
            operation=op,
            **({'body_name': body} if body else {'targets': targets}),
        )

    def sketch(self, name, z):
        self.cmd('sketch.create', plane='XY', offset=z, name=name)
        self.curves = []

    def switch_sketch(self, name, radius):
        """Sketch square to the switch axis, x along the wall and y up."""
        radial, tangent = switch_axes()
        origin = [radius * radial[0], radius * radial[1], SWITCH_Z]
        plane = {'origin': origin, 'x_dir': tangent, 'y_dir': [0, 0, 1]}
        self.cmd('sketch.create', plane=plane, name=name)

    def switch_extrude(self, name, body, radius, depth, rects=(), circles=(), op='cut'):
        self.switch_sketch(name + ' sketch', radius)
        for x, y, u, v in rects:
            self.cmd('sketch.rectangle.two_point', p0=[x, y], p1=[u, v])
        for d in circles:
            self.cmd('sketch.circle.center', center=[0, 0], diameter=d)
        self.cmd('sketch.finish')
        self.cmd(
            'solid.extrude',
            distance=depth,
            profiles='all',
            operation=op,
            targets=[body],
            name=name,
        )

    def hexagon(self, across_flats):
        self.cmd(
            'sketch.polygon.circumscribed',
            center=[0, 0],
            diameter=across_flats,
            sides=6,
            angle='30 deg',
        )
        self.curves = [f'l{i}' for i in range(1, 7)]

    def finish(self):
        self.cmd('sketch.constraint.fix', entities=self.curves, fixed=True)
        self.cmd('sketch.finish')

    def grid(self, name, body, z, keepout_rects=(), keepout_circles=()):
        rects = [*keepout_rects, *PASSAGES, *TIES]
        circles = [*keepout_circles, *((x, y, 12) for x, y in standoffs())]
        self.sketch(name + ' sketch', -1)
        for x in range(-80, 81, GRID_PITCH):
            for y in range(-80, 81, GRID_PITCH):
                if math.hypot(x, y) > 98:
                    continue
                if any(math.hypot(x - u, y - v) < d / 2 + 5 for u, v, d in circles):
                    continue
                if any(
                    min(a, c) - 5 <= x <= max(a, c) + 5 and min(b, d) - 5 <= y <= max(b, d) + 5
                    for a, b, c, d in rects
                ):
                    continue
                self.cmd('sketch.circle.center', center=[x, y], diameter=HOLE)
                self.curves.append(f'c{len(self.curves) + 1}')
        self.finish()
        self.cmd('solid.extrude', distance=z + 2, operation='cut', targets=[body], name=name)

    def print_face(self, body, point):
        self.cmd('body.print_face', body=body, point=point)

    def holes(self, body, points, diameter=HOLE, label='Mount', bottom=0, depth=FLOOR):
        for i, (x, y) in enumerate(points):
            self.cyl(
                f'{label} {i}', diameter, depth + 2, (x, y, bottom - 1), 'cut', targets=[body]
            )


def layer_shell(s, body, height, passages=True):
    s.cyl('Floor', 2 * R, height, (0, 0, 0), 'new', body=body)
    if height > FLOOR:
        s.cyl('Interior', 2 * (R - WALL), height, (0, 0, FLOOR), 'cut', targets=[body])
    s.holes(body, standoffs())
    if passages:
        for i, (x, y, u, v) in enumerate(PASSAGES + TIES):
            s.box(f'Route {i}', x, y, -1, u, v, FLOOR + 1, 'cut', targets=[body])


def controller():
    s, b = Script(), 'Controller layer'
    layer_shell(s, b, CONTROLLER_PITCH)
    s.holes(b, IMU_HOLES, 6, 'Adapter nut access')
    for i, (x, y) in enumerate(URC_HOLES):
        s.cyl(f'URC boss {i}', 8, URC_Z - FLOOR + 1, (x, y, FLOOR - 1), 'join', targets=[b])
        s.cyl(f'URC insert {i}', 4, 7, (x, y, URC_Z - 6), 'cut', targets=[b])
    s.box('J2 UART access', -R - 2, 16.875, URC_Z - 3, -94, 34.875, URC_Z + 9, 'cut', targets=[b])
    s.grid(
        'Grid',
        b,
        FLOOR,
        [(-75, -46, 42, -8), (-75, 8, 42, 46), (-75, -8, -28, 8), (28, -8, 42, 8)],
        [(x, y, 12) for x, y in URC_HOLES] + [(0, 0, 10)],
    )
    s.print_face(b, (10, 10, 0))
    return s


def imu_adapter():
    s, b = Script(), 'BNO086 adapter'
    s.box('Plate', -25, -16, FLOOR, 25, 16, FLOOR + 2, 'new', body=b)
    s.holes(b, [(-20, 0), (20, 0)], bottom=FLOOR, depth=2)
    for i, (x, y) in enumerate(IMU_HOLES):
        s.cyl(f'Foot {i}', 5, 3, (x, y, FLOOR + 1), 'join', targets=[b])
    s.holes(b, IMU_HOLES, 2.8, 'Breakout', FLOOR, 4)
    s.box('Edge rest', -7, -12, FLOOR + 1, 7, -10, FLOOR + 4, 'join', targets=[b])
    s.print_face(b, (0, 0, FLOOR))
    return s


def power():
    s, b = Script(), 'Power layer'
    layer_shell(s, b, POWER_PITCH)
    for x in (-19.5, 19.5):
        for y in (-37, 37):
            s.box(
                f'Strap {x} {y}',
                x - 11,
                y - 1.5,
                -1,
                x + 11,
                y + 1.5,
                FLOOR + 1,
                'cut',
                targets=[b],
            )
    # A flat 3 mm panel in the curved wall: the guard plate seats on the outside and the
    # inner nut on the inside. The pocket also clears the switch body behind the panel.
    low, high = SWITCH_PLATE
    s.switch_extrude(
        'Switch pad', b, R - 7.5, 7.5, [(low - 1.5, -SWITCH_Z, high + 1.5, 10)], op='join'
    )
    s.switch_extrude('Switch pocket', b, R - 12, 12 - WALL, [(low - 1.5, -9.5, 15, 9.5)])
    # Ø12.2 bushing hole with the drawing's 1.9 mm anti-rotation notch on both sides.
    s.switch_extrude('Switch hole', b, R - 12, 15, [(-7, -0.95, 7, 0.95)], [12.2])
    s.grid('Grid', b, FLOOR, [(-41, -40, 41, 40), (-90, 56, -56, 90)])
    s.print_face(b, (10, 10, 0))
    return s


def deck(lidar):
    s, b = Script(), 'Top deck' if lidar else 'Roof'
    if lidar:
        layer_shell(s, b, FLOOR)
        s.holes(b, LIDAR_HOLES, 2.9, 'Lidar')
    else:
        s.cyl('Plate', 2 * R, FLOOR, (0, 0, 0), 'new', body=b)
        s.cmd('solid.chamfer', edges=[[R, 0, FLOOR]], distance=1.5, name='Top edge')
    s.holes(b, ROOF_POSTS, label='Roof support')
    s.grid(
        'Grid',
        b,
        FLOOR,
        [(-64, -37, 37, 37)] if lidar else [],
        [(x, y, 12) for x, y in ROOF_POSTS],
    )
    s.print_face(b, (10, 10, 0))
    return s


def run(script, *args):
    process = subprocess.run(
        ['solidcraft-cli', 'run', '-', '--results', *args],
        input=json.dumps(script.cmds),
        text=True,
        stdout=subprocess.PIPE,
    )
    if process.returncode:
        raise RuntimeError(process.stdout[-600:])
    return json.loads(process.stdout)


def build(name, script):
    out = HERE / 'parts'
    out.mkdir(exist_ok=True)
    STL.mkdir(exist_ok=True)
    script.cmd('body.print_faces')
    script.cmd('file.export', path=str(out / f'{name}.3mf'), lay_on_print_faces=True)
    script.cmd('inspect.measure')
    results = run(
        script,
        '--save',
        str(out / f'{name}.json'),
        '--out',
        str(out / f'{name}.step'),
        '--out',
        str(STL / f'{name}.stl'),
    )
    bodies = results[-1]['bodies']
    if not results[-3]['all_set'] or len(bodies) != 1 or not bodies[0]['closed']:
        raise ValueError(f'Invalid print body: {name}')
    print(name, round(bodies[0]['volume_mm3']), 'mm³')


if __name__ == '__main__':
    import drive

    parts = {
        'mobility_layer_48mm_n20_mecanum': drive.mobility,
        'n20_motor_clamp_left': lambda: drive.motor_clamp('left'),
        'n20_motor_clamp_right': lambda: drive.motor_clamp('right'),
        'wheel_coupling_48mm_mecanum_n20': drive.coupling,
        'controller_layer_urc': controller,
        'imu_adapter_bno086': imu_adapter,
        'power_layer_4s1p_18650': power,
        'top_deck_rplidar_a1': lambda: deck(True),
        'roof': lambda: deck(False),
    }
    for part in sys.argv[1:] or parts:
        build(part, parts[part]())
