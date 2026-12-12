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

"""Extract purchased hardware from the original FreeCAD documents for SolidCraft."""

from pathlib import Path
import sys

import FreeCAD as app
import MeshPart
import Part

sys.path.insert(0, str(Path.cwd()))
import build as b  # noqa: E402,I100
import drive as d  # noqa: E402,I100
import stack  # noqa: E402,I100

out = stack.OUT / 'hardware'
out.mkdir(exist_ok=True)
cad = b.HERE.parent / 'CAD'


def export(name, shapes):
    group = Part.makeCompound(shapes)
    group.exportStep(str(out / (name + '.step')))
    mesh = MeshPart.meshFromShape(
        Shape=group, LinearDeflection=0.04, AngularDeflection=0.2, Relative=False
    )
    mesh.write(str(out / (name + '.stl')))
    print('Geometry', name, mesh.BoundBox)


def features(pattern):
    doc = app.openDocument(str(next(cad.rglob(pattern))))
    result = {
        int(o.Name[13:] or 0): o.Shape.copy()
        for o in doc.Objects
        if o.Name.startswith('Part__Feature')
    }
    app.closeDocument(doc.Name)
    return result


def placed(shape, degrees, xyz):
    result = shape.copy()
    pose = app.Placement(app.Vector(*xyz), app.Rotation(app.Vector(0, 0, 1), degrees))
    result.Placement = pose.multiply(result.Placement)
    return result


wheels = features('48mm_N20_Mecanum_Drive_Parts.FCStd')
motors = features('N20_Motor_Parts.FCStd')
# Clock the output shaft so the flat meets the top grub screw.
motors[23].rotate(app.Vector(), app.Vector(1, 0, 0), -90)
coupling = Part.read(str(stack.OUT / 'wheel_coupling_48mm_mecanum_n20.step'))
for x in (-d.WHEEL_X, d.WHEEL_X):
    for side in (-1, 1):
        tag = f'{x}_{side}'
        indexes = range(29) if x * side > 0 else range(29, 58)
        # Source wheel center is at Y=-6.3, with the hex socket opening toward -Y.
        pose = (x, side * (d.WHEEL_Y + 6.3), d.MOTOR_AXIS_Z)
        shaft = coupling.copy()
        shaft.rotate(app.Vector(), app.Vector(1, 0, 0), -90 * side)
        shaft.translate(app.Vector(x, side * d.HUB_Y, d.MOTOR_AXIS_Z))
        for name, hubs in [('Hub', True), ('Roller', False)]:
            pieces = [
                placed(wheels[i], 180 if side < 0 else 0, pose)
                for i in indexes
                if (i in (0, 1, 56, 57)) == hubs
            ]
            if hubs and any(piece.common(shaft).Volume > 0.001 for piece in pieces):
                raise ValueError(f'Coupling intersects wheel {tag}')
            export('0_' + name + tag, pieces)
        export(
            '0_N20' + tag,
            [
                placed(m, 90 * side, (x, side * d.MOTOR_Y, d.MOTOR_AXIS_Z))
                for m in motors.values()
            ],
        )

lidar = features('Lidar_Parts.FCStd')
# Native Y is up. The front two foot centers locate the optical axis.
foot = lidar[12].Placement.Base
origin = app.Vector(foot.x + 28, foot.y, foot.z - 28)
for shape in lidar.values():
    shape.translate(-origin)
    shape.rotate(app.Vector(), app.Vector(1, 0, 0), 90)
    shape.rotate(app.Vector(), app.Vector(0, 0, 1), 180)
    shape.translate(app.Vector(0, 0, stack.DECK + b.FLOOR))
export('3_Lidar', [s for i, s in lidar.items() if i not in range(12, 16)])
# The stock feet have plain pilot bores. The threaded versions come from fasteners.py.
