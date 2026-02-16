# Copyright VMC Motion Technologies Co., Ltd.
# Licensed under the Apache-2.0 license. See LICENSE.

# For ros2 execution
from glob import glob
from setuptools import setup, find_packages

package_name = 'cdz200l_agxpy_standalone'

setup(
    name=package_name,
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml', '../LICENSE', '../NOTICE']),
        ('lib/agx_file', glob('../agx_file/*')),
    ],
    entry_points={
        'console_scripts': [
            'cdz200l_on_ground = cdz200l_agxpy_standalone.apps.cdz200l_on_ground:main',
            'cdz200l_on_terrain = cdz200l_agxpy_standalone.apps.cdz200l_on_terrain:main',
        ],
    },
)
