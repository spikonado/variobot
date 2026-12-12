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

"""
Render VarioBot review plates with Blender and Cycles.

    blender -b -t 6 --factory-startup --python-exit-code 1 -P assembly/solidcraft/views.py

Append e.g. `-- assembled section --draft` for selected previews. STL units are
millimetres. Scene bodies are already placed; only local parts need a Z offset.
"""

import argparse
from math import cos, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402,I100
import drive  # noqa: E402,I100
import stack  # noqa: E402,I100

PARTS = HERE / 'parts'
OUT = HERE / 'views'
LAYERS = ('mobility', 'controller', 'power', 'lidar', 'roof')

PITCH = (
    build.MOBILITY_PITCH,
    build.CONTROLLER_PITCH,
    build.POWER_PITCH,
    build.FLOOR + build.LIDAR_STANDOFF,
    build.FLOOR,
)
BASE = [sum(PITCH[:i]) for i in range(len(LAYERS))]
GAP = 114
COLORS = ('23374c', '247492', '36a8a6', '1b435b', 'c4d7de')


def material(color, metal=0.0, roughness=0.36):
    """Convert display swatches to scene-linear reflectance."""
    mat = bpy.data.materials.new(color)
    mat.use_nodes = True
    inputs = mat.node_tree.nodes.get('Principled BSDF').inputs
    inputs['Base Color'].default_value = [
        (channel / 255) ** 2.2 for channel in bytes.fromhex(color)
    ] + [1]
    inputs['Metallic'].default_value = metal
    inputs['Roughness'].default_value = roughness
    return mat


def finish(path, layer):
    name = path.stem.lower()
    if 'screws' in name or 'nuts' in name:
        return material('8894a1', 0.72)
    if 'inserts' in name:
        return material('d89e48', 0.7)
    if '0_hub' in name:
        return material('ffae22')
    if '0_roller' in name:
        return material('222629')
    if '0_n20' in name or '3_feet' in name:
        return material('bcc4cd', 0.65)
    if '1_imu_pcb' in name:
        return material('ca2435')
    if '1_imu_' in name and 'adapter' not in name:
        return material('25262d')
    if 'layer' in name or 'deck' in name or 'roof' in name:
        return material(COLORS[layer])
    if 'standoff' in name or 'spacer' in name or 'coupl' in name:
        return material('e8ac59', 0.72, 0.26)
    if 'wheel' in name or 'mecanum' in name or 'lidar' in name:
        return material('252c38', 0.14)
    if 'clamp' in name or 'adapter' in name or 'switch' in name:
        return material('ff7637')
    if 'motor' in name or 'screw' in name or 'shaft' in name:
        return material('acbbc8', 0.76)
    if 'urc' in name or 'imu' in name or 'bno' in name:
        return material('087659')
    if 'battery' in name or '18650' in name:
        return material('e86a31')
    return material(COLORS[layer])


def section(obj, normal, point, cap):
    """Bisect each solid separately so the cap preserves nested openings."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    result = bmesh.ops.bisect_plane(
        bm,
        geom=[*bm.verts, *bm.edges, *bm.faces],
        dist=0.0001,
        plane_co=Vector(point) - obj.location,
        plane_no=normal,
        clear_outer=True,
    )
    edges = [e for e in result['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
    if edges:
        mesh.materials.append(cap)
        fill = bmesh.ops.triangle_fill(bm, edges=edges, normal=normal)
        for face in fill['geom']:
            if isinstance(face, bmesh.types.BMFace):
                face.material_index = 1
    bm.to_mesh(mesh)
    bm.free()


def bodies(local):
    if not local:
        for i in range(len(LAYERS)):
            group = sorted((PARTS / 'scene').glob(f'{i}_*.stl'))
            if not group:
                raise FileNotFoundError(f'Missing parts/scene/{i}_*.stl')
            for path in group + sorted((PARTS / 'hardware').glob(f'{i}_*.stl')):
                yield i, path, 0
    else:
        for i, name in enumerate(
            (
                'mobility_layer_48mm_n20_mecanum',
                'controller_layer_urc',
                'power_layer_4s1p_18650',
                'top_deck_rplidar_a1',
                'roof',
            )
        ):
            yield i, PARTS / f'{name}.stl', BASE[i]


def load(name, local):
    cap = material('ff8a38')
    if not local and name in ('controller', 'assembled', 'exploded', 'section', 'drive_section'):
        bpy.ops.import_scene.gltf(filepath=str(PARTS / 'URC.glb'))
        offset = Vector(stack.urc_offset())
        if name == 'exploded':
            offset.z += GAP
        for obj in list(bpy.context.scene.objects):
            if obj.type != 'MESH':
                continue
            matrix = Matrix.Translation(offset) @ Matrix.Scale(1000, 4) @ obj.matrix_world
            obj.parent = None
            obj.data = obj.data.copy()
            obj.data.transform(matrix)
            obj.matrix_world = Matrix.Identity(4)
            if name in ('section', 'drive_section'):
                section(
                    obj,
                    (0, -1, 0) if name == 'section' else (-1, 0, 0),
                    (-drive.WHEEL_X, 0, 0),
                    cap,
                )
    for i, path, z in bodies(local):
        if name == 'clamp' and i != 0:
            continue
        if name == 'imu' and (i != 1 or path.name.startswith('1_Board')):
            continue
        if name in LAYERS and name != LAYERS[i]:
            continue
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.object
        obj.location.z = z + (i * GAP if name == 'exploded' else 0)
        mesh = obj.data
        mesh.materials.append(finish(path, i))
        if name == 'section':
            section(obj, (0, -1, 0), (0, 0, 0), cap)
        if name == 'drive_section':
            section(obj, (-1, 0, 0), (-drive.WHEEL_X, 0, 0), cap)
        if name == 'clamp':
            section(obj, (0, 1, 0), (0, drive.CLAMP_Y + drive.SCREW_DY, 0), mesh.materials[0])
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(35))


def studio(scene, name):
    h = sum(PITCH)
    z = (h - drive.GROUND_CLEARANCE) / 2
    azimuth, elevation, width, height = 216, 23, 300, 290
    ground = -drive.GROUND_CLEARANCE
    if name in LAYERS:
        i = LAYERS.index(name)
        ground = BASE[i] + min(ground, 0) if not i else BASE[i]
        z = BASE[i] + PITCH[i] / 2
        elevation, width, height = 54, 276, 248
    elif name == 'clamp':
        ground, z = -drive.GROUND_CLEARANCE, 5
        azimuth, elevation, width, height = 90, 0, 38, 24
    elif name == 'imu':
        ground, z = BASE[1], BASE[1] + 7
        elevation, width, height = 62, 76, 64
    elif name == 'exploded':
        z += 2 * GAP
        elevation, width, height = 24, 302, 720
    elif name in ('section', 'drive_section'):
        azimuth = 270 if name == 'section' else 180
        elevation, width, height = 0, 274, 232

    scale = {'imu': 16, 'clamp': 36}.get(name, 4)
    scene.render.resolution_x = scale * width
    scene.render.resolution_y = scale * height
    target = Vector((0, 0, z))
    if name == 'clamp':
        target = Vector((drive.WHEEL_X, drive.CLAMP_Y + drive.SCREW_DY, z))
    a, e = radians(azimuth), radians(elevation)
    eye = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
    bpy.ops.object.camera_add(location=target + eye * 1500)
    camera = scene.camera = bpy.context.object
    camera.rotation_euler = (-eye).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(width, height)
    camera.data.clip_end = 6000

    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color = (0.56, 0.62, 0.69)
    if elevation:
        bpy.ops.mesh.primitive_plane_add(size=10000, location=(0, 0, ground - 0.02))
        bpy.context.object.data.materials.append(material('e2e8ee', roughness=0.8))
    for offset, size, power in [
        ((-380, 100, 470), 380, 4800000),
        ((-80, -400, 210), 340, 2400000),
        ((350, 200, 300), 240, 4000000),
    ]:
        bpy.ops.object.light_add(type='AREA', location=target + Vector(offset))
        lamp = bpy.context.object
        lamp.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.size = size
        lamp.data.energy = power


def render(name, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 3 if args.draft else 12
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_percentage = (34 if name == 'exploded' else 50) if args.draft else 100
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = str(OUT / f'{name}.png')
    load(name, args.local)
    studio(scene, name)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft', action='store_true')
    parser.add_argument('--local', action='store_true', help='Only render the bare shells')
    parser.add_argument('views', nargs='*')
    start = sys.argv.index('--') + 1 if '--' in sys.argv else len(sys.argv)
    options = parser.parse_args(sys.argv[start:])
    views = ('assembled', 'exploded', 'section', 'drive_section', 'imu', 'clamp', *LAYERS)
    for view in options.views or views:
        if view not in views:
            parser.error(f'Unknown view {view}; choose from {views}')
        render(view, options)
