from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'sadek_serial_control'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/sadek_serial_control']),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'pyserial'],
    zip_safe=True,
    maintainer='gunes',
    maintainer_email='hikmetselcukgunes@gmail.com',
    description='ROS2 Arduino Serial Control Package for Vehicle Movement',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'sadek_serial_controller = sadek_serial_control.sadek_serial_controller:main',
            'simple_tank_controller = sadek_serial_control.simple_tank_controller:main',
        ],
    },
)
