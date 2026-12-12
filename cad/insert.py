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

"""URC inserts: CNC Kitchen M3 Ø4.6/4.0 fit, shortened to 5 mm with representative knurls."""

import math
from pathlib import Path
import sys

from FreeCAD import Vector
import MeshPart
import Part

sys.path.insert(0, str(Path.cwd()))
import build  # noqa: E402,I100
import stack  # noqa: E402,I100

LENGTH, PITCH = 5, 0.5


def knurl(z, hand):
    sections = []
    for i in range(5):
        points = []
        for j in range(40):
            angle = math.radians(9 * j + hand * 5 * i)
            r = 2.3 if j % 2 == 0 else 2.02
            points.append(Vector(r * math.cos(angle), r * math.sin(angle), z + i * 0.4))
        sections.append(Part.makePolygon([*points, points[0]]))
    return Part.makeLoft(sections, True)


def insert():
    body = Part.makeCylinder(1.95, LENGTH).fuse([knurl(0.6, 1), knurl(2.9, -1)])
    body = body.fuse(Part.makeCylinder(2.3, 0.4, Vector(0, 0, LENGTH - 0.4)))

    # ISO basic internal profile. Extend the 60° flanks inside the minor bore for the cut.
    minor = 1.5 - 5 * math.sqrt(3) * PITCH / 16
    path = Part.makeHelix(PITCH, LENGTH + 2 * PITCH, 1.5)
    half = PITCH / 16
    width = half + 0.3 / math.sqrt(3)
    profile = Part.makePolygon(
        [
            Vector(1.2, 0, -width),
            Vector(1.5, 0, -half),
            Vector(1.5, 0, half),
            Vector(1.2, 0, width),
            Vector(1.2, 0, -width),
        ]
    )
    groove = Part.Wire(path.Edges).makePipeShell([profile], True, True)
    groove.translate(Vector(0, 0, -PITCH))
    body = body.cut(Part.makeCylinder(minor, LENGTH)).cut(groove)
    for z, direction in [(0, 1), (LENGTH, -1)]:
        body = body.cut(Part.makeCone(1.6, 1.2, 0.4, Vector(0, 0, z), Vector(0, 0, direction)))
    assert len(body.Solids) == 1 and body.isValid()
    return body.Solids[0]


part = insert()
bottom = stack.CONTROL + build.URC_Z - LENGTH
group = Part.makeCompound([part.translated(Vector(x, y, bottom)) for x, y in build.URC_HOLES])
out = stack.OUT / 'hardware' / '1_Inserts'
out.parent.mkdir(exist_ok=True, parents=True)
group.exportStep(str(out.with_suffix('.step')))
mesh = MeshPart.meshFromShape(
    Shape=group, LinearDeflection=0.01, AngularDeflection=0.2, Relative=False
)
mesh.write(str(out.with_suffix('.stl')))
