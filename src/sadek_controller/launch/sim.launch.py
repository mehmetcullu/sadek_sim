#!/usr/bin/env python3

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    # 1. Start the simulation and spawn the robot (from sadek_description)
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("sadek_description"),
                "launch",
                "auto_gazebo.launch.py"
            ])
        )
    )

    # 2. Start the tank drive controller for Twist -> 6-Wheel commands & Odometry
    # Ensure it starts after the joint_state_broadcaster and velocity_controller are active
    tank_drive_node = TimerAction(
        period=15.0,
        actions=[
            Node(
                package='sadek_controller',
                executable='tank_drive_controller',
                name='tank_drive_controller',
                output='screen',
                parameters=[{
                    'wheel_radius': 0.15,
                    'wheel_separation': 0.8,
                    'wheel_base': 1.2,
                    'use_sim_time': True,
                }]
            )
        ]
    )

    return LaunchDescription([
        gazebo_launch,
        tank_drive_node
    ])
