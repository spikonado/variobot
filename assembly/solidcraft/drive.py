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

HUB_D = 10.0
HUB_L = 12.0
HEX_AF = 6.0
HEX_L = 13.0
TAP_D = 2.5  # M3 x 0.5
HUB_Y = WHEEL_Y - 10.85 - HUB_L  # socket mouth is 1.65 inside the wheel envelope
MOTOR_Y = HUB_Y - 0.55 - 10.6  # running gap, then gearbox face to motor datum
MOTOR_W = 12.0
MOTOR_H = 10.0
SEAT_Z = 1.4
MOTOR_AXIS_Z = SEAT_Z + MOTOR_H / 2
GROUND_CLEARANCE = WHEEL_D / 2 - MOTOR_AXIS_Z
POCKET_HALF = MOTOR_W / 2 + 0.2
CLAMP_HALF = 14.0
CLAMP_Y = MOTOR_Y - 7.0  # centre on the can, not the gears or encoder
CLAMP_HALF_LENGTH = 6.0
SCREW_DX = 10.5
SCREW_D = 3.4
CLAMP_Z = MOTOR_AXIS_Z + 0.4  # leave travel before the feet bottom out
CLAMP_TOP = MOTOR_AXIS_Z + MOTOR_H / 2 + 3.0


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
        start = sy * (MOTOR_Y - 14)
        s.box(
            f'Cradle {n}',
            x - CLAMP_HALF,
            start,
            0,
            x + CLAMP_HALF,
            end,
            MOTOR_AXIS_Z,
            'join',
            targets=[b],
        )
        tail = sy * (MOTOR_Y - 22)
        s.box(
            f'Motor and encoder seat {n}',
            x - POCKET_HALF,
            tail,
            SEAT_Z,
            x + POCKET_HALF,
            end + sy,
            MOTOR_AXIS_Z + 1,
            'cut',
            targets=[b],
        )
        keep.append((x - CLAMP_HALF, tail, x + CLAMP_HALF, y))
        for k, offset in enumerate((-SCREW_DX, SCREW_DX), 1):
            s.cyl(
                f'Clamp screw {n}.{k}',
                SCREW_D,
                MOTOR_AXIS_Z + 2,
                (x + offset, sy * CLAMP_Y, -1),
                'cut',
                targets=[b],
            )
    s.grid('Grid', b, FLOOR, keep)
    s.print_face(b, (10, 0, 0))
    return s


def motor_clamp():
    s, b = Script(), 'N20 motor clamp'
    y0, y1 = CLAMP_Y - CLAMP_HALF_LENGTH, CLAMP_Y + CLAMP_HALF_LENGTH
    s.box('Clamp', -CLAMP_HALF, y0, CLAMP_Z, CLAMP_HALF, y1, CLAMP_TOP, 'new', body=b)
    s.box(
        'Can seat',
        -POCKET_HALF,
        y0 - 1,
        CLAMP_Z - 1,
        POCKET_HALF,
        y1 + 1,
        MOTOR_AXIS_Z + MOTOR_H / 2,
        'cut',
        targets=[b],
    )
    for k, dx in enumerate((-SCREW_DX, SCREW_DX), 1):
        s.cyl(
            f'Screw {k}',
            SCREW_D,
            CLAMP_TOP - CLAMP_Z + 2,
            (dx, CLAMP_Y, CLAMP_Z - 1),
            'cut',
            targets=[b],
        )
    s.print_face(b, (0, CLAMP_Y, CLAMP_TOP))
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
    s.cyl('Shaft bore', 3.1, HUB_L + 1, (0, 0, -1), 'cut', targets=[b])
    s.cyl('M3 set screw pilot', TAP_D, HUB_D, (0, 0, 5), 'cut', axis='Y', targets=[b])
    s.cyl('M3 wheel retainer pilot', TAP_D, HEX_L + 2, (0, 0, HUB_L - 1), 'cut', targets=[b])
    s.print_face(b, (HUB_D / 2 - 1, 0, 0))
    return s
