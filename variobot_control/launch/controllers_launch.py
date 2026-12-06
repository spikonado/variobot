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

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def spawn_controllers(context):
    config_dir = Path(get_package_share_directory('variobot_control')) / 'config'
    drive_config_dir = config_dir / 'mobility_systems/mecanum_drive/48mm_n20_mecanum_drive'
    arguments = [
        'joint_state_broadcaster',
        'front_left_coupling_joint_pid_controller',
        'front_right_coupling_joint_pid_controller',
        'rear_left_coupling_joint_pid_controller',
        'rear_right_coupling_joint_pid_controller',
        'mobility_system_controller',
        '--param-file', str(drive_config_dir / 'controllers_config.yaml'),
        '--activate-as-group',
        '--switch-timeout', '60.0',
        '--service-call-timeout', '60.0',
        '--controller-ros-args', '-r /mobility_system_controller/odometry:=/odom',
        '--controller-ros-args', '-r /mobility_system_controller/reference:=/cmd_vel',
        '--controller-ros-args', '-r /mobility_system_controller/tf_odometry:=/tf',
    ]
    if IfCondition(LaunchConfiguration('simulation')).evaluate(context):
        arguments.extend(['--param-file', str(drive_config_dir / 'sim_controllers_config.yaml')])
    return [Node(
        package='controller_manager',
        executable='spawner',
        name='controllers_spawner',
        arguments=arguments,
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('simulation', default_value='false'),
        OpaqueFunction(function=spawn_controllers),
    ])
