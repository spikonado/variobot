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

"""Run FreeCADCmd clamps.py before rebuilding the two SolidCraft clamp documents."""

from pathlib import Path

import FreeCAD as app
import Import

here = Path(__file__).resolve().parent
out = here / 'parts' / 'source'
out.mkdir(parents=True, exist_ok=True)
doc = app.openDocument(str(here.parent / 'CAD/Motors/N20_Motor/N20_Motor_Parts.FCStd'))
for hand in ('Left', 'Right'):
    label = 'N20_Motor_Clamp_' + hand
    (clamp,) = doc.getObjectsByLabel(label)
    Import.export([clamp], str(out / (label.lower() + '.step')))
app.closeDocument(doc.Name)
