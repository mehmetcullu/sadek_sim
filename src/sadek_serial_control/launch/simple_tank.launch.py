#!/usr/bin/env python3

from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='sadek_serial_control',
            executable='simple_tank_controller',
            name='simple_tank_controller',
            output='screen',
            parameters=[{
                'serial_port': '/dev/ttyUSB1',
                'baud_rate': 115200,
                'max_speed': 150,
                'track_width': 0.5
            }],
            remappings=[
                ('cmd_vel', '/cmd_vel'),
                ('tank_status', '/tank_status'),
            ]
        )
    ])

