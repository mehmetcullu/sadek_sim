#!/usr/bin/env python3

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    # Paket dizinlerini al
    sadek_nav2_dir = get_package_share_directory('sadek_nav2')
    sadek_description_dir = get_package_share_directory('sadek_description')
    rf2o_dir = get_package_share_directory('rf2o_laser_odometry')
    zed_dir = get_package_share_directory('zed_wrapper')
    
    # Konfigürasyon dosyalarının yolları
    ekf_config = os.path.join(sadek_nav2_dir, 'config', 'ekf.yaml')
    robot_description_file = os.path.join(sadek_description_dir, 'urdf', 'sadek.xacro')
    
    # Launch argümanları
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    
    return LaunchDescription([
        # Launch argümanları
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use simulation (Gazebo) clock if true'
        ),
        
        # Robot State Publisher (sadek.xacro kullanarak)
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
            arguments=[robot_description_file]
        ),
        
        # RF2O Lazer Odometri Düğümü (TF yayını KAPALI)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(rf2o_dir, 'launch', 'rf2o_laser_odometry.launch.py')
            ),
            launch_arguments={
                'publish_tf': 'false',  # EKF kullanacağı için TF yayını kapalı
                'odom_topic_name': '/odom_rf2o',
                'use_sim_time': use_sim_time
            }.items()
        ),
        
        # ZED Kamera Düğümü (TF yayını KAPALI)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(zed_dir, 'launch', 'zed_camera.launch.py')
            ),
            launch_arguments={
                'camera_model': 'zed2i',
                'publish_tf': 'false',  # EKF kullanacağı için TF yayını kapalı
                'use_sim_time': use_sim_time
            }.items()
        ),
        
        # EKF (robot_localization) Düğümü - Sadece RF2O
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node',
            output='screen',
            parameters=[ekf_config, {'use_sim_time': use_sim_time}],
            remappings=[
                ('/odometry/filtered', '/odom')  # EKF çıktısını /odom konusuna yönlendir
            ]
        ),
    ])
