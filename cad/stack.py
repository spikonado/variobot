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

"""Assemble native SolidCraft parts and check them against hardware envelopes."""

import argparse

import build as b
import drive as d

OUT = b.HERE / 'parts'
SCENE = OUT / 'scene'
CONTROL = b.MOBILITY_PITCH
POWER = CONTROL + b.CONTROLLER_PITCH
DECK = POWER + b.POWER_PITCH
ROOF = DECK + b.FLOOR + b.LIDAR_STANDOFF


def urc_offset():
    return b.URC_EDGE - 95, 100, CONTROL + b.URC_Z


class Stack(b.Script):

    def __init__(self):
        super().__init__()
        self.files = {}

    def part(self, layer, name, xyz, **rotation):
        self.cmd(
            'component.insert_design', path=str(OUT / (name + '.json')), translate=xyz, **rotation
        )
        self.files[len(self.cmds) - 1] = (layer, name)

    def rod(self, layer, name, dia, x, y, low, high):
        self.cyl(name, dia, high - low, (x, y, low), 'new', body=name)
        self.files[len(self.cmds) - 1] = (layer, name)

    def block(self, layer, name, x, y, z, width, depth, height):
        self.box(
            name,
            x - width / 2,
            y - depth / 2,
            z,
            x + width / 2,
            y + depth / 2,
            z + height,
            'new',
            body=name,
        )
        self.files[len(self.cmds) - 1] = (layer, name)


def structure(s):
    for layer, (name, z) in enumerate(
        [
            ('mobility_layer_48mm_n20_mecanum', 0),
            ('controller_layer_urc', CONTROL),
            ('power_layer_4s1p_18650', POWER),
            ('top_deck_rplidar_a1', DECK),
            ('roof', ROOF),
        ]
    ):
        s.part(layer, name, [0, 0, z])


def mounting_gauges(s):
    for i, (x, y) in enumerate(b.standoffs()):
        for k, (z, h) in enumerate([(0, CONTROL), (CONTROL, POWER), (POWER, DECK)]):
            s.rod(k, f'Standoff{k}_{i}', 5.8, x, y, z + b.FLOOR, h)
            s.rod(k, f'Stud{k}_{i}', 3, x, y, z, z + b.FLOOR)
        s.rod(0, f'BaseScrew{i}', 5.6, x, y, -3, 0)
        s.rod(3, f'DeckScrew{i}', 5.6, x, y, DECK + b.FLOOR, DECK + b.FLOOR + 3)
        s.rod(3, f'DeckStud{i}', 3, x, y, DECK, DECK + b.FLOOR)
    for i, (x, y) in enumerate(b.ROOF_POSTS):
        s.rod(3, f'CanopyStandoff{i}', 5.8, x, y, DECK + b.FLOOR, ROOF)
        for k, z in [(3, DECK), (4, ROOF)]:
            s.rod(k, f'CanopyStud{k}_{i}', 3, x, y, z, z + b.FLOOR)
            low = z - 3 if k == 3 else z + b.FLOOR
            s.rod(k, f'CanopyScrew{k}_{i}', 5.6, x, y, low, low + 3)

    z = DECK + b.FLOOR
    for i, (x, y) in enumerate(b.LIDAR_HOLES):
        s.rod(3, f'LaserScrew{i}', 5, x, y, DECK - 2.5, DECK)
        s.rod(3, f'LaserPin{i}', 2.5, x, y, DECK, z)
    for x in (-d.WHEEL_X, d.WHEEL_X):
        for side in (-1, 1):
            for index, (u, v) in enumerate(d.clamp_holes(x, side)):
                name = f'Clamp{x}_{side}_{index}'
                s.rod(0, name + 'Head', 5.5, u, v, -3, 0)
                s.rod(0, name + 'Bolt', 3, u, v, 0, d.SEAT_Z)


def battery(s):
    s.block(2, 'Battery', 0, 0, POWER + b.FLOOR, *b.BATTERY, 19)
    for side in (-1, 1):
        s.block(2, f'Strap{side}', side * 19.5, 0, POWER + b.FLOOR + 19, b.STRAP_W, 68, 2)
        s.block(2, f'Understrap{side}', side * 19.5, 0, POWER - 1, b.STRAP_W, 74, 1)
        for end in (-1, 1):
            s.block(2, f'Loop{side}_{end}', side * 19.5, end * 37, POWER, b.STRAP_W, 1, 24)


def drivetrain(s):
    for x in (-d.WHEEL_X, d.WHEEL_X):
        for side in (-1, 1):
            hand = d.clamp_hand(x, side)
            s.part(
                0,
                'n20_motor_clamp_' + hand,
                [x, side * d.CLAMP_Y, d.CLAMP_Z],
                axis=[0, 0, 1],
                angle=f'{side * (90 if hand == "left" else -90)} deg',
            )
            s.part(
                0,
                'wheel_coupling_48mm_mecanum_n20',
                [x, side * d.HUB_Y, d.MOTOR_AXIS_Z],
                axis=[1, 0, 0],
                angle=f'{-90 * side} deg',
            )


def gauges(s):
    z = DECK + b.FLOOR
    for i, (x, y) in enumerate(b.LIDAR_HOLES):
        s.rod(3, f'LaserFoot{i}', 5.8, x, y, z, z + 19)
    s.rod(3, 'LidarRotor', 71, 0, 0, z + 19, z + 55)
    s.rod(3, 'LidarMotor', 32, -45.5, 0, z + 4, z + 19)
    s.block(3, 'LidarBridge', -44, 0, z + 19, 17, 45, 10)
    for side in (-1, 1):
        s.block(1, f'Passage{side}', 0, side * 84, CONTROL, 30, 16, DECK + b.FLOOR - CONTROL)
        for x in (-d.WHEEL_X, d.WHEEL_X):
            tag = f'{x}_{side}'
            wheel = 'Wheel' + tag
            s.cyl(
                wheel,
                2 * d.SWEEP_R,
                d.WHEEL_W,
                (x, side * d.WHEEL_Y - d.WHEEL_W / 2, d.MOTOR_AXIS_Z),
                'new',
                axis='Y',
                body=wheel,
            )
            s.files[len(s.cmds) - 1] = (0, wheel)
            s.cyl(
                'Socket' + tag,
                11,
                d.WHEEL_W + 2,
                (x, side * d.WHEEL_Y - d.WHEEL_W / 2 - 1, d.MOTOR_AXIS_Z),
                'cut',
                axis='Y',
                targets=[wheel],
            )
            # The round can contacts the FreeCAD clamp. Check that joint with its STEP solids.
            s.block(0, 'Encoder' + tag, x, side * (d.MOTOR_Y - 18.05), d.SEAT_Z, 12, 5.5, 18.5)
    z = CONTROL + b.URC_Z
    x = b.URC_EDGE
    s.block(1, 'URC', x + 55, 0, z, 110, 90, 1.51)
    for i, (u, v) in enumerate(b.URC_HOLES):
        s.cyl(f'Board hole {i}', 3.2, 4, (u, v, z - 1), 'cut', targets=['URC'])
    for i, (lo, hi, y) in enumerate([(32, 96, 37), (14, 78, -37)]):
        s.block(1, f'URCterminals{i}', x + (lo + hi) / 2, y, z + 1.51, hi - lo, 10, 14)
    s.block(1, 'URC antenna', x - 3.3, 0, z + 1.6, 6.6, 18, 1)
    s.block(1, 'Upload plug', x - 24, 25.875, z - 1, 48, 13, 8)
    s.block(1, 'Compute elbow', x - 9, -25.875, z - 1, 18, 14, 9)
    s.block(1, 'Compute tail', x - 13, -42, z, 5, 18, 5)
    s.block(1, 'XT60 low profile', x + 22, 36.55, z + 1.51, 17, 10, 24)
    s.block(1, 'IMU', 0, 0, CONTROL + 7, 30.48, 25.4, 1.6)
    s.block(1, 'IMU chip', 0, 0, CONTROL + 8.6, 5.2, 3.8, 1.2)
    s.block(1, 'Qwiic exit', 19, 0, CONTROL + 8.6, 18, 7, 3.2)


def electronics(s):
    z = CONTROL + b.URC_Z
    for i, (u, v) in enumerate(b.URC_HOLES):
        s.rod(1, f'BoardBolt{i}', 3, u, v, z - 4, z + 1.51)
        s.rod(1, f'BoardScrew{i}', 5.6, u, v, z + 1.51, z + 4.51)
    for i, (u, v) in enumerate(b.IMU_HOLES):
        s.rod(1, f'IMUnut{i}', 5.6, u, v, CONTROL + 1, CONTROL + 3)
    for i, u in enumerate((-20, 20)):
        s.rod(1, f'AdapterBolt{i}', 3, u, 0, CONTROL - 3, CONTROL + 5)
        s.rod(1, f'AdapterHead{i}', 5.6, u, 0, CONTROL + 5, CONTROL + 8)
        s.rod(1, f'AdapterNut{i}', 6.4, u, 0, CONTROL - 2.4, CONTROL)
        s.cyl(f'Nut bore{i}', 3.1, 4, (u, 0, CONTROL - 3), 'cut', targets=[f'AdapterNut{i}'])


def detailed(s):
    sources = sorted((OUT / 'hardware').glob('*.stl'))
    for prefix, count in [
        ('0_Hub', 4),
        ('0_Roller', 4),
        ('0_N20', 4),
        ('3_Lidar', 1),
        ('3_Feet', 1),
        ('1_imu_pcb', 1),
        ('1_Inserts', 1),
        ('0_ClampScrews', 1),
    ]:
        if sum(path.stem.startswith(prefix) for path in sources) != count:
            raise ValueError(f'Check hardware exports for {prefix}')
    for source in [OUT / 'URC.stl', *sources]:
        s.cmd('file.insert_mesh', path=str(source), name=source.stem, units='mm')
    b.run(s, '--save', str(OUT / 'stack.sc'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hardware', action='store_true')
    args = parser.parse_args()
    s = Stack()
    structure(s)
    battery(s)
    drivetrain(s)
    s.part(1, 'imu_adapter_bno086', [0, 0, CONTROL])
    if args.hardware:
        detailed(s)
        return
    b.run(s, '--out', str(OUT / 'structure.step'))
    physical = s.files.copy()
    mounting_gauges(s)
    electronics(s)
    gauges(s)
    s.cmd('inspect.interference')
    # RF separation is an electrical constraint, not a collision between solids.
    s.block(1, 'RF keepout', b.URC_EDGE - 14.1, 0, CONTROL + b.URC_Z - 8, 15, 48, 22)
    s.cmd('inspect.interference', bodies=['RF keepout', 'Upload plug', 'Compute elbow'])
    results = b.run(s, '--save', str(OUT / 'gauges.sc'))
    report = results[-3]
    for pair in results[-1]['interferences']:
        print('RF clearance warning:', pair['a'], pair['b'])
    print(
        report['checked'],
        'bodies;',
        report['count'],
        'overlaps;',
        len(report['unchecked']),
        'unchecked',
    )
    for p in report['interferences'] + report['unchecked']:
        print(p['a'], p['b'], p.get('volume_mm3', p.get('reason')))
    SCENE.mkdir(exist_ok=True)
    for old in SCENE.glob('*.stl'):
        old.unlink()
    exports = b.Script()
    for index, (layer, name) in physical.items():
        exports.cmd(
            'file.export',
            path=str(SCENE / f'{layer}_{name}_{index}.stl'),
            bodies=results[index]['created_bodies'],
        )
    b.run(exports, '--in', str(OUT / 'gauges.sc'))
    if report['count'] or report['unchecked']:
        raise SystemExit('Review mechanical conflicts')


if __name__ == '__main__':
    main()
