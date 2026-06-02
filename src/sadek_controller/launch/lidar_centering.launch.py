#!/usr/bin/env python3

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    # Package directory
    pkg_dir = get_package_share_directory('sadek_controller')
    
    # Launch arguments
    scan_topic_arg = DeclareLaunchArgument(
        'scan_topic',
        default_value='/scan',
        description='Laser scan topic name'
    )
    
    cmd_vel_topic_arg = DeclareLaunchArgument(
        'cmd_vel_topic',
        default_value='/cmd_vel',
        description='Command velocity topic name'
    )
    
    forward_speed_arg = DeclareLaunchArgument(
        'forward_speed',
        default_value='0.3',
        description='Forward speed in m/s'
    )
    
    # Node
    lidar_centering_node = Node(
        package='sadek_controller',
        executable='lidar_centering',
        name='lidar_centering_node',
        output='screen',
        parameters=[
            os.path.join(pkg_dir, 'config', 'lidar_centering_params.yaml'),
            {
                'scan_topic': LaunchConfiguration('scan_topic'),
                'cmd_vel_topic': LaunchConfiguration('cmd_vel_topic'),
                'forward_speed': LaunchConfiguration('forward_speed'),
            }
        ],
        remappings=[
            ('scan', LaunchConfiguration('scan_topic')),
            ('cmd_vel', LaunchConfiguration('cmd_vel_topic')),
        ],
        arguments=[
            '--ros-args',
            '--log-level', 'info'
        ]
    )
    
    return LaunchDescription([
        scan_topic_arg,
        cmd_vel_topic_arg,
        forward_speed_arg,
        lidar_centering_node,
    ])
