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

"""Export the Eagle BNO086 breakout using FreeCAD and installed KiCad STEP parts."""

import math
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import FreeCAD as App
import MeshPart
import Part

sys.path.insert(0, str(Path.cwd()))
from stack import CONTROL, OUT  # noqa: E402,I100

BOTTOM, THICKNESS = CONTROL + 7, 1.6
MODELS = {
    'LGA-28': ('Package_LGA', 'LGA-28_5.2x3.8mm_P0.5mm', 90, (0, 0)),
    'JST04_1MM_RA': (
        'Connector_JST',
        'JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal',
        0,
        (0, -2),
    ),
    'CRYSTAL-SMD-3.2X1.5MM': (
        'Crystal',
        'Crystal_SMD_3215-2Pin_3.2x1.5mm',
        0,
        (0, 0),
    ),
    'LED-0603': ('LED_SMD', 'LED_0603_1608Metric', 0, (0, 0)),
}


def main():
    library = os.environ.get('KICAD10_3DMODEL_DIR')
    if library is None:
        library = Path(os.environ['SPROCKET_KICAD_LIBRARIES']) / '3dmodels'
    library = Path(library)
    board = ET.parse(OUT / 'imu.brd').find('.//board')
    packages = {
        (lib.get('name'), package.get('name')): package
        for lib in board.findall('libraries/library')
        for package in lib.findall('packages/package')
    }
    elements = board.findall('elements/element')
    chip = next(e for e in elements if e.get('name') == 'U2')
    origin = float(chip.get('x')), float(chip.get('y'))

    def xy(element, x=0, y=0):
        rotation = element.get('rot', 'R0')
        angle = math.radians(float(rotation.split('R')[-1]))
        if 'M' in rotation:
            x = -x
        return (
            float(element.get('x')) + x * math.cos(angle) - y * math.sin(angle) - origin[0],
            float(element.get('y')) + x * math.sin(angle) + y * math.cos(angle) - origin[1],
        )

    edges = []
    for wire in board.findall('plain/wire'):
        if wire.get('layer') == '20':
            assert not wire.get('curve'), 'Curved outlines need arc conversion'
            points = [
                App.Vector(
                    float(wire.get('x' + i)) - origin[0],
                    float(wire.get('y' + i)) - origin[1],
                    BOTTOM,
                )
                for i in ('1', '2')
            ]
            edges.append(Part.makeLine(*points))
    pcb = Part.Face(Part.Wire(edges)).extrude(App.Vector(0, 0, THICKNESS))
    drills = []
    for element in elements:
        package = packages[element.get('library'), element.get('package')]
        for hole in [*package.findall('hole'), *package.findall('pad')]:
            x, y = xy(element, float(hole.get('x')), float(hole.get('y')))
            drills.append((x, y, float(hole.get('drill'))))
    for via in board.findall('signals/signal/via'):
        drills.append(
            (
                float(via.get('x')) - origin[0],
                float(via.get('y')) - origin[1],
                float(via.get('drill')),
            )
        )
    for x, y, diameter in drills:
        pcb = pcb.cut(
            Part.makeCylinder(diameter / 2, THICKNESS + 2, App.Vector(x, y, BOTTOM - 1))
        )
    bodies = [('pcb', pcb)]
    cache = {}
    for element in elements:
        package = element.get('package')
        name = element.get('name')
        model = MODELS.get(package)
        if package == '0603':
            category = 'Capacitor' if name.startswith('C') else 'Resistor'
            model = (category + '_SMD', category[0] + '_0603_1608Metric', 0, (0, 0))
        if model is None:
            continue
        category, filename, correction, offset = model
        path = library / (category + '.3dshapes') / (filename + '.step')
        if path not in cache:
            cache[path] = Part.read(str(path))
        shape = cache[path].copy()
        shape.rotate(App.Vector(), App.Vector(0, 0, 1), correction)
        shape.translate(App.Vector(*offset, 0))
        shape.rotate(
            App.Vector(), App.Vector(0, 0, 1), float(element.get('rot', 'R0').split('R')[-1])
        )
        x, y = xy(element)
        shape.translate(App.Vector(x, y, BOTTOM + THICKNESS))
        bodies.append((name, shape))
    assert all(shape.isValid() and shape.Volume > 0 for _, shape in bodies)
    assert all(
        any(
            abs(x - target) < 1e-6 and abs(y - 10.16) < 1e-6 and abs(d - 3.302) < 1e-6
            for x, y, d in drills
        )
        for target in (-12.7, 12.7)
    )
    hardware = OUT / 'hardware'
    hardware.mkdir(parents=True, exist_ok=True)
    Part.makeCompound([shape for _, shape in bodies]).exportStep(str(OUT / 'BNO086.step'))
    for name, shape in bodies:
        mesh = MeshPart.meshFromShape(
            Shape=shape, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False
        )
        mesh.write(str(hardware / ('1_imu_' + name + '.stl')))
    print('BNO086 exported:', ', '.join(name for name, _ in bodies))
    print(f'WORLD: chip XY=(0,0), PCB bottom={BOTTOM}; mounting holes=(+/-12.7,10.16)')


main()
