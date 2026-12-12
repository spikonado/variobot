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

"""Combine world-space STEP parts without healing the vendor models' open shells."""

from pathlib import Path
import sys

import FreeCAD as app
import MeshPart
import Part

sys.path.insert(0, str(Path.cwd()))
from stack import OUT, urc_offset  # noqa: E402,I100

board = Part.read(str(OUT / 'URC.step'))
board.translate(app.Vector(*urc_offset()))
mesh = MeshPart.meshFromShape(
    Shape=board, LinearDeflection=0.04, AngularDeflection=0.2, Relative=False
)
mesh.write(str(OUT / 'URC.stl'))
sources = [
    OUT / 'structure.step',
    OUT / 'BNO086.step',
    *sorted((OUT / 'hardware').glob('*.step')),
]
assembly = Part.makeCompound([board, *(Part.read(str(path)) for path in sources)])
assembly.exportStep(str(OUT / 'stack.step'))
print('Stack bounds:', assembly.BoundBox)
