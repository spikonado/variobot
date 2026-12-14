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
Export the Gazebo meshes and frame dimensions of variobot_description.

    blender -b --factory-startup --python-exit-code 1 -P cad/sim.py

Run after `stack.py` and the hardware exports. Layer meshes are in their link
frame at the layer underside. Wheel meshes are centered on their axle.
"""

import functools
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drive  # noqa: E402,I100
import stack  # noqa: E402,I100
import views  # noqa: E402,I100

DESCRIPTION = HERE.parent / 'variobot_description'
LAYERS = ('mobility', 'controller', 'power', 'lidar_deck', 'roof')
LAYER_Z = (0, stack.CONTROL, stack.POWER, stack.DECK, stack.ROOF)
SHOWN_HARDWARE = ('Hub', 'Roller', 'Axles', 'N20', 'Standoffs', 'Lidar', 'Feet')
WHEEL_PARTS = ('Hub', 'Roller', 'Axles', 'coupling')
A1_SCAN_HEIGHT = 43.25
# Gazebo's default for <inertial auto="true" />.
DENSITY = 1000

views.material = functools.cache(views.material)


def wheel(obj):
    x, y, _ = sum((obj.matrix_world @ Vector(c) for c in obj.bound_box), Vector()) / 8
    name = ('front' if x > 0 else 'rear') + ('_left' if y > 0 else '_right') + '_wheel'
    axle = (drive.WHEEL_X if x > 0 else -drive.WHEEL_X, drive.WHEEL_Y if y > 0 else -drive.WHEEL_Y)
    return name, (*axle, drive.MOTOR_AXIS_Z)


def simplify(obj, faces):
    if len(obj.data.polygons) > faces:
        modifier = obj.modifiers.new('simplify', 'DECIMATE')
        modifier.ratio = faces / len(obj.data.polygons)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)


def export(name, objects, origin):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    joined = bpy.context.object
    joined.data.transform(Matrix.Scale(0.001, 4) @ Matrix.Translation(-Vector(origin)))
    # glTF is Y-up and Gazebo ignores that while RViz applies it. OBJ coordinates load as written.
    bpy.ops.wm.obj_export(
        filepath=str(DESCRIPTION / 'meshes' / f'{name}.obj'),
        export_selected_objects=True,
        forward_axis='Y',
        up_axis='Z',
    )


def mass_properties(mesh):
    """Integrate signed tetrahedra from the origin over a closed triangle mesh."""
    mesh.calc_loop_triangles()
    corners = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', corners)
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get('co', points)
    tris = points.reshape(-1, 3)[corners.reshape(-1, 3)]
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    volumes = np.einsum('ij,ij->i', a, np.cross(b, c)) / 6
    sums = a + b + c
    mass = DENSITY * volumes.sum()
    center = DENSITY * (volumes[:, None] * sums).sum(0) / 4 / mass
    second = np.einsum('n,nki,nkj->ij', volumes, tris, tris)
    second += np.einsum('n,ni,nj->ij', volumes, sums, sums)
    second *= DENSITY / 20
    inertia = np.trace(second) * np.eye(3) - second
    inertia -= mass * (center @ center * np.eye(3) - np.outer(center, center))
    return mass, center, inertia


def inertial(mass, center, inertia):
    i = inertia
    terms = {
        'ixx': i[0, 0],
        'ixy': i[0, 1],
        'ixz': i[0, 2],
        'iyy': i[1, 1],
        'iyz': i[1, 2],
        'izz': i[2, 2],
    }
    pose = ' '.join(f'{v:.6g}' for v in center)
    return [
        '    <inertial>',
        f'      <pose>{pose} 0 0 0</pose>',
        f'      <mass>{mass:.6g}</mass>',
        '      <inertia>',
        *(f'        <{k}>{v:.6g}</{k}>' for k, v in terms.items()),
        '      </inertia>',
        '    </inertial>',
    ]


def collisions():
    """Export each printed shell at full resolution, closed so its mass properties are valid."""
    inertials = {}
    for (_, path, _), name in zip(views.bodies(True), LAYERS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=str(path))
        mesh = bpy.context.object.data
        mesh.transform(Matrix.Scale(0.001, 4))
        inertials[name] = mass_properties(mesh)
        bpy.ops.wm.stl_export(
            filepath=str(DESCRIPTION / 'meshes' / f'{name}_collision.stl'),
            export_selected_objects=True,
            forward_axis='Y',
            up_axis='Z',
        )
    return inertials


def generated(lidar, inertials):
    values = {
        **{f'{layer}_z': z for layer, z in zip(LAYERS[1:], LAYER_Z[1:])},
        **lidar,
        'wheel_x': drive.WHEEL_X,
        'wheel_y': drive.WHEEL_Y,
        'wheel_z': drive.MOTOR_AXIS_Z,
        'wheel_radius': drive.WHEEL_D / 2,
        'wheel_width': drive.WHEEL_W,
    }
    lines = [
        '<?xml version="1.0"?>',
        '<!-- Generated by cad/sim.py. SI units, lengths from the belly origin. -->',
        '<sdf version="1.12" xmlns:xacro="http://www.ros.org/wiki/xacro">',
        *(f'  <xacro:property name="{k}" value="{v / 1000:.5g}" />' for k, v in values.items()),
        *(
            line
            for name, properties in inertials.items()
            for line in (
                f'  <xacro:macro name="{name}_inertial">',
                *inertial(*properties),
                '  </xacro:macro>',
            )
        ),
        '</sdf>',
    ]
    path = DESCRIPTION / 'description' / 'sdf' / 'cad.sdf.xacro'
    path.write_text('\n'.join(lines) + '\n')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    groups = {}
    sources = [(i, path) for i, path, _ in views.bodies(False)]
    sources.append((1, views.PARTS / 'URC.stl'))
    lidar = {}
    for layer, path in sources:
        part = path.stem.split('_', 1)[-1]
        if path.parent.name == 'hardware' and not part.startswith(SHOWN_HARDWARE):
            continue
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.object
        obj.data.materials.append(views.finish(path))
        if part == 'Lidar':
            points = [v.co for v in obj.data.vertices]
            low = Vector(min(p[i] for p in points) for i in range(3))
            high = Vector(max(p[i] for p in points) for i in range(3))
            center, size = (low + high) / 2, high - low
            lidar = {
                'lidar_scan_z': low.z + A1_SCAN_HEIGHT,
                **{f'lidar_body_{axis}': v for axis, v in zip('xyz', center)},
                **{f'lidar_body_size_{axis}': v for axis, v in zip('xyz', size)},
            }
        large = any(word in part for word in ('layer', 'deck', 'roof', 'Lidar', 'URC'))
        simplify(obj, 12000 if large else 4000)
        if any(w in part for w in WHEEL_PARTS):
            name, origin = wheel(obj)
        else:
            name, origin = LAYERS[layer], (0, 0, LAYER_Z[layer])
        groups.setdefault(name, (origin, []))[1].append(obj)

    for name, (origin, objects) in groups.items():
        export(name, objects, origin)
    generated(lidar, collisions())


main()
