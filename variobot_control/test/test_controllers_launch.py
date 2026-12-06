# Copyright 2026 Aarav Gupta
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

from pathlib import Path
import runpy

from controller_manager.spawner import parse_native_args
from launch import LaunchContext
import pytest
from rclpy.parameter import parameter_dict_from_yaml_file


@pytest.mark.parametrize(
    'simulation, expected_p, expected_feedforward',
    [('false', 1.0, 0.0), ('true', 0.0, 1.0)],
)
def test_spawner_parameters(monkeypatch, simulation, expected_p, expected_feedforward):
    """Keep real and simulated PID gains separate through the spawner CLI."""
    package_dir = Path(__file__).resolve().parents[1]
    launch_module = runpy.run_path(str(package_dir / 'launch/controllers_launch.py'))
    spawn_controllers = launch_module['spawn_controllers']
    monkeypatch.setitem(spawn_controllers.__globals__, 'Node', lambda **kwargs: kwargs)
    monkeypatch.setitem(
        spawn_controllers.__globals__, 'get_package_share_directory',
        lambda package: str(package_dir),
    )
    context = LaunchContext()
    context.launch_configurations['simulation'] = simulation
    node, = spawn_controllers(context)

    options, controllers = parse_native_args(node['arguments'])
    assert options.activate_as_group
    assert len(options.param_file) == (2 if simulation == 'true' else 1)
    pid_controllers = [c for c in controllers if c['name'].endswith('_pid_controller')]
    assert pid_controllers
    for controller in pid_controllers:
        parameters = {}
        for param_file in controller['param_files']:
            parameters.update(parameter_dict_from_yaml_file(
                param_file, target_nodes=[controller['name']],
            ))
        for dof in parameters['dof_names'].value.string_array_value:
            prefix = f'gains.{dof}.'
            assert parameters[prefix + 'p'].value.double_value == expected_p
            feedforward = parameters.get(prefix + 'feedforward_gain')
            assert (feedforward.value.double_value if feedforward else 0.0) == expected_feedforward
