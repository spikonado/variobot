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

"""Place the purchased hardware in the stack and mesh each group for the renders."""

from collections import defaultdict
import math

import build as b
import drive as d
from stack import (
    battery,
    CONTROL,
    DECK,
    drivetrain,
    OUT,
    POWER,
    ROOF,
    Stack,
    structure,
    urc_offset,
)

MODELS = b.HERE / 'models'
HARDWARE = OUT / 'hardware'
SOURCES = HARDWARE / 'source'
WHEEL = MODELS / 'df_robot_48mm_mecanum_wheel_left.step'
MOTOR = MODELS / 'n20_gearmotor_encoder.step'
LIDAR = MODELS / 'rplidar_a1m8.stl'
SWITCH = MODELS / 'toggle_switch_led_cover.step'
SWITCH_PLATE_Z = 5.79  # Underside of the guard plate along the model's bushing axis.
SWITCH_PANEL = 1.9  # Panel thickness the model's nuts are set for.
SWITCH_FINISHES = {
    'Cover': ['Plastic Switch Guard'],
    'Black': ['Switch Body', 'Guard Plate'],
    'Nuts': ['Inside Nut', 'Outside Nut', 'Split Washer'],
    'Chrome': [
        'Threaded Mount',
        'Switch ON or OFF',
        'Switch Pivot Pin',
        'Guard Pivot Pin',
        'LED Connector',
        'Positive Connector',
        'Ground Connector',
    ],
}
MOTOR_SHAFT = 'Körper24'
WHEEL_DATUM = 6.3  # The wheel center is at Y = -6.3, with the hex socket toward -Y.
HUB_SCREW_SEAT = -11.1
HUB_SCREW_R = 10.8
LIDAR_FEET = 25


def pose(at=(0, 0, 0), rz=0, rx=0):
    """Rotate about X, then Z, then translate. Returns a row-major 3x4 matrix."""
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    rows = [[cz, -sz * cx, sz * sx], [sz, cz * cx, -cz * sx], [0, sx, cx]]
    return [[round(v, 12) for v in row] + [t] for row, t in zip(rows, at)]


def compose(outer, inner):
    return [
        [sum(outer[r][k] * inner[k][c] for k in range(3)) + (outer[r][3] if c == 3 else 0)
         for c in range(4)]
        for r in range(3)
    ]


def insert(s, path, matrix, name=None):
    if path.suffix == '.stl':
        s.cmd('file.insert_mesh', path=str(path))
        s.cmd('solid.move', bodies=[path.stem], matrix=sum(matrix, []))
        return
    s.cmd(
        'file.insert_step',
        path=str(path),
        matrix=sum(matrix, []),
        flatten=True,
        link=False,
        **({'name': name} if name else {}),
    )


def solid(name, script):
    path = SOURCES / (name + '.step')
    script.cmd('inspect.measure')
    bodies = b.run(script, '--out', str(path))[-1]['bodies']
    if len(bodies) != 1 or not bodies[0]['closed']:
        raise ValueError(name)
    return path


def catalog(family, size, length=None):
    s = b.Script()
    s.cmd(
        'parts.insert',
        family=family,
        size=size,
        thread='modeled',
        **({'length': length} if length else {}),
    )
    return solid(f'{family}_{size}_{length or "nut"}', s)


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
    return solid(f'post_{size}_{length}_{"male" if male else "female"}', s)


def pan_head_screw():
    """ISO 7045 M2 x 8 with an H1 cross recess, as shipped in the wheel hubs."""
    s, body = b.Script(), 'Screw'
    s.cyl('Head', 4, 1.6, (0, 0, 0), 'new', body=body)
    s.cmd('solid.fillet', edges=[[2, 0, 1.6]], radius=0.5, name='Crown')
    for i, (u, v) in enumerate([(1.1, 0.3), (0.3, 1.1)]):
        s.box(f'Recess {i}', -u, -v, 0.6, u, v, 2, 'cut', targets=[body])
    s.cyl('Shank', 2, 8, (0, 0, -8), 'join', targets=[body])
    s.cmd('solid.thread', face=[1, 0, -4], designation='M2', modeled=True, tip='start')
    return solid('pan_head_screw_M2_8', s)


def heat_set_insert():
    """M3 insert, Ø4.6 x 5, with its top at Z = 0."""
    s, body = b.Script(), 'Insert'
    s.cyl('Lower knurl', 4.6, 2, (0, 0, -5), 'new', body=body)
    s.cyl('Waist', 4, 1, (0, 0, -3), 'join', targets=[body])
    s.cyl('Upper knurl', 4.6, 2, (0, 0, -2), 'join', targets=[body])
    s.cmd('solid.hole', position=[0, 0, 0], direction=[0, 0, -1], thread='M3', modeled=True)
    return solid('heat_set_insert_M3', s)


def wheel_sources():
    """Split the left wheel into hubs, rollers and roller axles, and mirror it for the right."""
    probe = b.Script()
    insert(probe, WHEEL, pose())
    probe.cmd('inspect.measure', summary=True)
    bodies = b.run(probe)[-1]['bodies']
    names = [body['name'] for body in bodies]
    kinds = defaultdict(list)
    for i, body in enumerate(bodies):
        volume = body['volume_mm3']
        kinds['Hub' if volume > 5000 else 'Roller' if volume > 100 else 'Axles'].append(i)
    if [len(kinds[k]) for k in ('Hub', 'Roller', 'Axles')] != [2, 9, 18]:
        raise ValueError(f'Unexpected wheel bodies: {dict(kinds)}')
    sources = {}
    for hand in ('left', 'right'):
        s = b.Script()
        insert(s, WHEEL, pose())
        targets = names
        if hand == 'right':
            targets = [f'Right {i}' for i in range(len(names))]
            s.cmd('solid.mirror', bodies=names, plane='YZ', body_names=targets)
        for kind, indexes in kinds.items():
            path = SOURCES / f'wheel_{hand}_{kind}.step'
            s.cmd('file.export', path=str(path), bodies=[targets[i] for i in indexes])
            sources[hand, kind] = path
        b.run(s)
    return sources


def motor_source():
    """Clock the output shaft so its flat meets the coupling's grub screw."""
    s = b.Script()
    insert(s, MOTOR, pose())
    s.cmd('solid.move', bodies=[MOTOR_SHAFT], axis=[1, 0, 0], angle='-90 deg', origin=[0, 0, 0])
    path = SOURCES / 'n20_gearmotor_encoder.step'
    s.cmd('file.export', path=str(path))
    b.run(s)
    return path


def wheel_pose(x, side):
    return pose((x, side * (d.WHEEL_Y + WHEEL_DATUM), d.MOTOR_AXIS_Z), 180 if side < 0 else 0)


def motor_pose(x, side):
    return pose((x, side * d.MOTOR_Y, d.MOTOR_AXIS_Z), 90 * side)


def switch_pose():
    """Model +Z out along the bushing, +Y toward the guard hinge."""
    radial, tangent = b.switch_axes()
    down = (0, 0, -1)
    n = b.R - SWITCH_PLATE_Z
    at = (n * radial[0], n * radial[1], POWER + b.SWITCH_Z)
    return [[down[i], tangent[i], radial[i], at[i]] for i in range(3)]


def switch_source():
    """Set the inner nut for the 3 mm wall."""
    s = b.Script()
    insert(s, SWITCH, pose())
    s.cmd('solid.move', bodies=['Inside Nut'], translate=[0, 0, SWITCH_PANEL - b.WALL])
    path = SOURCES / SWITCH.name
    s.cmd('file.export', path=str(path))
    b.run(s)
    return path


def corners():
    for x in (-d.WHEEL_X, d.WHEEL_X):
        for side in (-1, 1):
            yield x, side, f'{x}_{side}'


def check_interference(s, exclude_pairs, label):
    s.cmd('inspect.interference', exclude_pairs=exclude_pairs)
    report = b.run(s)[-1]
    for pair in report['interferences'] + report['unchecked']:
        print(pair['a'], pair['b'], pair.get('volume_mm3', pair.get('reason')))
    if report['count'] or report['unchecked']:
        raise SystemExit(f'Review {label} conflicts')


def check_drive(wheels, motor):
    """Check the real motor and hub against the printed clamp and coupling."""
    s = Stack()
    drivetrain(s)
    own = []
    for i, (x, side, tag) in enumerate(corners()):
        hand = d.clamp_hand(x, side)
        for name, path, matrix in [
            (f'Hub {tag}', wheels[hand, 'Hub'], wheel_pose(x, side)),
            (f'Motor {tag}', motor, motor_pose(x, side)),
        ]:
            insert(s, path, matrix, name)
            own.append([name, name])
        # The coupling hex is flush with the hub socket, and SMLib can't intersect the
        # coincident faces.
        own.append([f'Hub {tag}', 'Wheel coupling' + (f' ({i + 1})' if i else '')])
    check_interference(s, own, 'drivetrain')


def check_switch(switch):
    """Check the real switch against the layers and the supply."""
    s = Stack()
    structure(s)
    battery(s)
    insert(s, switch, switch_pose(), 'Switch')
    # The nuts sit on the bushing thread and the pivot pin in the lever.
    check_interference(s, [['Switch', 'Switch']], 'switch')


def export(path, items):
    s = b.Script()
    for source, matrix in items:
        insert(s, source, matrix)
    s.cmd('file.export', path=str(path))
    b.run(s)
    print(path.name, len(items))


def export_switch(switch):
    s = b.Script()
    insert(s, switch, switch_pose())
    for finish, bodies in SWITCH_FINISHES.items():
        path = HARDWARE / f'2_Switch{finish}.stl'
        s.cmd('file.export', path=str(path), bodies=[f'{switch.stem}: {body}' for body in bodies])
    b.run(s)


def main():
    SOURCES.mkdir(parents=True, exist_ok=True)
    wheels = wheel_sources()
    motor = motor_source()
    check_drive(wheels, motor)
    switch = switch_source()
    check_switch(switch)
    groups = defaultdict(list)
    screw = pan_head_screw()

    def place(group, source, xy, z, inverted=False):
        groups[group].append((source, pose((*xy, z), rx=180 if inverted else 0)))

    for x, side, tag in corners():
        hand = d.clamp_hand(x, side)
        for kind in ('Hub', 'Roller', 'Axles'):
            groups[f'0_{kind}{tag}'].append((wheels[hand, kind], wheel_pose(x, side)))
        groups[f'0_N20{tag}'].append((motor, motor_pose(x, side)))
        for u, v in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
            seat = pose((u * HUB_SCREW_R, HUB_SCREW_SEAT, v * HUB_SCREW_R), rx=90)
            groups['0_WheelScrews'].append((screw, compose(wheel_pose(x, side), seat)))

    cap = catalog('socket_head_cap_screw', 'M3', 8)
    short = catalog('socket_head_cap_screw', 'M3', 6)
    grub = catalog('set_screw', 'M3', 3)
    nut = catalog('hex_nut', 'M3')
    small_cap = catalog('socket_head_cap_screw', 'M2.5', 8)
    small_nut = catalog('hex_nut', 'M2.5')
    knurled = heat_set_insert()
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
    for x, side, _ in corners():
        for xy in d.clamp_holes(x, side):
            place('0_ClampScrews', short, xy, 0, True)
        place('0_SetScrews', grub, (x, side * (d.HUB_Y + 5)), d.MOTOR_AXIS_Z + 1 + 3)
    for xy in b.URC_HOLES:
        place('1_BoardScrews', short, xy, CONTROL + b.URC_Z + 1.51)
        place('1_Inserts', knurled, xy, CONTROL + b.URC_Z)
    for xy in b.IMU_HOLES:
        place('1_BreakoutScrews', small_cap, xy, CONTROL + 8.6)
        place('1_BreakoutNuts', small_nut, xy, CONTROL + b.FLOOR, True)
    for x in (-20, 20):
        place('1_AdapterScrews', cap, (x, 0), CONTROL + 5)
        place('1_AdapterNuts', nut, (x, 0), CONTROL, True)
    foot = post(LIDAR_FEET, size='M2.5')
    for xy in b.LIDAR_HOLES:
        place('3_Feet', foot, xy, DECK + b.FLOOR)
        place('3_LaserScrews', small_cap, xy, DECK, True)
    groups['3_Lidar'].append((LIDAR, pose((0, 0, DECK + b.FLOOR + LIDAR_FEET))))
    for old in HARDWARE.glob('*.stl'):
        old.unlink()
    export(OUT / 'URC.stl', [(OUT / 'URC.step', pose(urc_offset()))])
    for name, items in groups.items():
        export(HARDWARE / f'{name}.stl', items)
    export_switch(switch)


if __name__ == '__main__':
    main()
