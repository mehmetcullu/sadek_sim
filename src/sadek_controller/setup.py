from setuptools import setup
import os
from glob import glob

package_name = 'sadek_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
        (os.path.join('share', package_name, 'config'), glob(os.path.join('config', '*.yaml'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='user',
    maintainer_email='user@todo.todo',
    description='Controller package for sadek 6-wheel rover',
    license='TODO',
    entry_points={
        'console_scripts': [
            'sadek_controller = sadek_controller.sadek_controller:main',
            'sadek_bridge = sadek_controller.sadek_bridge:main',
            'rover_teleop = sadek_controller.rover_teleop:main',
            'lidar_centering = sadek_controller.lidar_centering:main',
            'dual_camera_viewer = sadek_controller.dual_camera_viewer:main',
            'tank_drive_controller = sadek_controller.tank_drive_controller:main',
        ],
    },
) 