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

"""48 mm mecanum drive. Distances along a shaft increase outwards from y=0."""

from build import FLOOR, layer_shell, MOBILITY_PITCH, Script

WHEEL_X = 48.0
WHEEL_Y = 60.0
WHEEL_D = 48.0
WHEEL_W = 25.0
SWEEP_R = 25.0  # Roller tips extend beyond the nominal wheel radius.
WELL_GAP = 2.0
WELL_WALL = 2.0

HUB_D = 10.14
HUB_L = 12.0
HEX_AF = 3.3 * 3**0.5
HEX_L = 13.0
HUB_Y = WHEEL_Y - 10.85 - HUB_L  # socket mouth is 1.65 inside the wheel envelope
MOTOR_Y = HUB_Y - 0.55 - 10.6  # running gap, then gearbox face to motor datum
MOTOR_W = 12.0
MOTOR_H = 10.0
SEAT_Z = 1.4
MOTOR_AXIS_Z = SEAT_Z + MOTOR_H / 2
GROUND_CLEARANCE = WHEEL_D / 2 - MOTOR_AXIS_Z
MOTOR_IN_CLAMP = 2.45  # The motor datum is the can and gearbox joint.
CLAMP_Y = MOTOR_Y - MOTOR_IN_CLAMP
CLAMP_Z = MOTOR_AXIS_Z + 1
CLAMP_L = 24.0
CLAMP_HALF_W = 12.4
CLAMP_H = 12.0
CLAMP_WALL = 2.0
GEARBOX_START = 3.0
POCKET_HALF = CLAMP_HALF_W + 0.3
SCREW_DX = 9.2
SCREW_DY = 8.8
SCREW_D = 3.4
CLAMP_TAP_DEPTH = 5.0


def clamp_hand(x, side):
    return 'left' if x * side > 0 else 'right'


def clamp_holes(x, side):
    front = side * (CLAMP_Y + SCREW_DY)
    outer = SCREW_DX if x > 0 else -SCREW_DX
    return [
        (x - SCREW_DX, front),
        (x + SCREW_DX, front),
        (x + outer, side * (CLAMP_Y - SCREW_DY)),
    ]


def mobility():
    s, b = Script(), 'Mobility layer'
    layer_shell(s, b, MOBILITY_PITCH, passages=False)
    hw = SWEEP_R + WELL_GAP
    hl = WHEEL_W / 2 + WELL_GAP
    keep = []
    for n, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)), 1):
        x, y = sx * WHEEL_X, sy * WHEEL_Y
        dx, dy = hw + WELL_WALL, hl + WELL_WALL
        s.box(
            f'Wheel well {n}',
            x - dx,
            y - dy,
            0,
            x + dx,
            y + dy,
            MOBILITY_PITCH,
            'join',
            targets=[b],
        )
        keep.append((x - dx, y - dy, x + dx, y + dy))
        s.box(
            f'Wheel opening {n}',
            x - hw,
            y - hl,
            -1,
            x + hw,
            y + hl,
            MOBILITY_PITCH + 1,
            'cut',
            targets=[b],
        )

        # Drop the preassembled drive in from above. The hub must clear the well lip and floor.
        end = sy * (MOTOR_Y + 10.8)
        s.box(f'Hub slot {n}', x - 7, end, -1, x + 7, y, MOBILITY_PITCH + 1, 'cut', targets=[b])
        tail = sy * (MOTOR_Y - 22)
        s.box(
            f'Clamp and motor seat {n}',
            x - POCKET_HALF,
            tail,
            SEAT_Z,
            x + POCKET_HALF,
            end,
            FLOOR + 1,
            'cut',
            targets=[b],
        )
        keep.append((x - POCKET_HALF, tail, x + POCKET_HALF, y))
        s.holes(b, clamp_holes(x, sy), SCREW_D, f'Clamp screw {n}', depth=SEAT_Z)
    s.grid('Grid', b, FLOOR, keep)
    s.print_face(b, (10, 0, 0))
    return s


def motor_clamp(hand):
    """+X runs to the wheel for the left hand. The motor axis is at Z = -1."""
    s, b = Script(), f'N20 motor clamp {hand}'
    u = 1 if hand == 'left' else -1
    x, y, z = CLAMP_L / 2, CLAMP_HALF_W, CLAMP_H / 2
    inner = MOTOR_W / 2
    top = MOTOR_H - z
    s.box('Saddle', -x, -y, -z, x, inner + CLAMP_WALL, z, 'new', body=b)
    s.box('Gearbox ear', u * GEARBOX_START, inner, -z, u * x, y, z, 'join', targets=[b])
    for name, edge, size in [
        ('Screw side bevel', [0, -y, z], y - inner),
        ('Gearbox ear bevel', [u * (x + GEARBOX_START) / 2, y, z], y - inner),
        ('Can side bevel', [-u * (x - GEARBOX_START) / 2, inner + CLAMP_WALL, z], CLAMP_WALL),
    ]:
        s.cmd('solid.chamfer', edges=[edge], distance=size, name=name)
    s.box('Motor pocket', -x - 1, -inner, -z - 1, x + 1, inner, top, 'cut', targets=[b])
    for v, w in [(-SCREW_DY, -SCREW_DX), (SCREW_DY, -SCREW_DX), (u * SCREW_DY, SCREW_DX)]:
        s.cmd(
            'solid.hole',
            name='Clamp tap',
            position=[v, w, -z],
            direction=[0, 0, 1],
            depth=CLAMP_TAP_DEPTH,
            thread='M3',
            modeled=True,
            targets=[b],
        )
    s.print_face(b, (u * x / 2, 0, z))
    return s


def coupling():
    s, b = Script(), 'Wheel coupling'
    s.cyl('Hub', HUB_D, HUB_L, (0, 0, 0), 'new', body=b)
    s.sketch('Hex sketch', HUB_L)
    s.hexagon(HEX_AF)
    s.finish()
    s.cmd(
        'solid.extrude',
        sketch='Hex sketch',
        distance=HEX_L,
        operation='join',
        targets=[b],
        name='Hex',
    )
    s.cyl('Shaft bore', 3.3, HUB_L + 1, (0, 0, -1), 'cut', targets=[b])
    s.cmd(
        'solid.hole',
        name='Cross tap',
        position=[0, HUB_D / 2, 5],
        direction=[0, -1, 0],
        thread='M3',
        modeled=True,
        targets=[b],
    )
    s.print_face(b, (HUB_D / 2 - 1, 0, 0))
    return s
