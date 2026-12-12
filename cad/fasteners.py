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

"""Build threaded SolidCraft catalog parts once per size and place them on their seats."""

from collections import defaultdict
from pathlib import Path
import sys

import FreeCAD as app
import MeshPart
import Part

sys.path.insert(0, str(Path.cwd()))
import build as b  # noqa: E402,I100
import drive as d  # noqa: E402,I100
from stack import CONTROL, DECK, OUT, POWER, ROOF  # noqa: E402,I100

hardware = OUT / 'hardware'
hardware.mkdir(exist_ok=True)
groups = defaultdict(list)


def model(name, script):
    path = OUT / (name + '.step')
    script.cmd('inspect.measure')
    bodies = b.run(script, '--out', str(path))[-1]['bodies']
    if len(bodies) != 1 or not bodies[0]['closed']:
        raise ValueError(name)
    return Part.read(str(path))


def catalog(family, size, length=None):
    s = b.Script()
    s.cmd(
        'parts.insert',
        family=family,
        size=size,
        thread='modeled',
        **({'length': length} if length else {}),
    )
    return model(f'{family}_{size}_{length or "nut"}', s)


def post(length, male=False, size='M3'):
    s = b.Script()
    s.sketch('Hex', 0)
    s.hexagon(5)
    s.finish()
    s.cmd('solid.extrude', sketch='Hex', distance=length, operation='new', body_name='Post')
    depth = 6 if size == 'M2.5' else 8
    s.cmd('solid.hole', position=[0, 0, length], depth=depth, thread=size, modeled=True)
    if male:
        s.cyl('Stud', 3, 8, (0, 0, -8), 'join', targets=['Post'])
        s.cmd('solid.thread', face=[1.5, 0, -7], designation=size, modeled=True, tip='start')
    else:
        s.cmd('solid.hole', position=[0, 0, 0], depth=depth, thread=size, modeled=True)
    return model(f'post_{size}_{length}', s)


def place(group, shape, xy, z, inverted=False):
    item = shape.copy()
    if inverted:
        item.rotate(app.Vector(), app.Vector(1, 0, 0), 180)
    item.translate(app.Vector(*xy, z))
    groups[group].append(item)


cap = catalog('socket_head_cap_screw', 'M3', 8)
short = catalog('socket_head_cap_screw', 'M3', 6)
grub = catalog('set_screw', 'M3', 3)
nut = catalog('hex_nut', 'M3')
button = catalog('button_head_cap_screw', 'M2.5', 8)
small_nut = catalog('hex_nut', 'M2.5')
foot_screw = catalog('socket_head_cap_screw', 'M2.5', 8)
for layer, (low, high) in enumerate(
    [(0, CONTROL), (CONTROL, POWER), (POWER, DECK), (DECK, ROOF)]
):
    spacer = post(high - low - b.FLOOR, layer in (1, 2))
    for xy in b.ROOF_POSTS if layer == 3 else b.standoffs():
        place(f'{layer}_Standoffs', spacer, xy, low + b.FLOOR)
for xy in b.standoffs():
    place('0_BaseScrews', cap, xy, 0, True)
    place('3_DeckScrews', cap, xy, DECK + b.FLOOR)
for xy in b.ROOF_POSTS:
    place('3_CanopyScrews', cap, xy, DECK, True)
    place('4_RoofScrews', cap, xy, ROOF + b.FLOOR)
for x in (-d.WHEEL_X, d.WHEEL_X):
    for side in (-1, 1):
        for xy in d.clamp_holes(x, side):
            place('0_ClampScrews', short, xy, 0, True)
        place('0_SetScrews', grub, (x, side * (d.HUB_Y + 5)), d.MOTOR_AXIS_Z + 1 + 3)
for xy in b.URC_HOLES:
    place('1_BoardScrews', short, xy, CONTROL + b.URC_Z + 1.51)
for xy in b.IMU_HOLES:
    place('1_BreakoutScrews', button, xy, CONTROL + 8.6)
    place('1_BreakoutNuts', small_nut, xy, CONTROL + b.FLOOR, True)
for x in (-20, 20):
    place('1_AdapterScrews', cap, (x, 0), CONTROL + 5)
    place('1_AdapterNuts', nut, (x, 0), CONTROL, True)
foot = post(25, size='M2.5')
for xy in b.LIDAR_HOLES:
    place('3_Feet', foot, xy, DECK + b.FLOOR)
    place('3_LaserScrews', foot_screw, xy, DECK, True)
for name, items in groups.items():
    group = Part.makeCompound(items)
    group.exportStep(str(hardware / (name + '.step')))
    mesh = MeshPart.meshFromShape(
        Shape=group, LinearDeflection=0.02, AngularDeflection=0.25, Relative=False
    )
    mesh.write(str(hardware / (name + '.stl')))
    print(name, len(items), mesh.BoundBox)
