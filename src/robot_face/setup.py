
from setuptools import find_packages, setup

package_name = 'robot_face'

setup(
    name=package_name,
    version='0.0.0',

    packages=find_packages(exclude=['test']),

    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        (
            'share/' + package_name,
            ['package.xml']
        ),
    ],

    package_data={
        'robot_face': [
            'assets/face/*.png',
            'assets/eyes/left/*.png',
            'assets/eyes/right/*.png',
            'assets/eyebrows/left/*.png',
            'assets/eyebrows/right/*.png',
            'assets/mouth/emotions/*.png',
            'assets/mouth/visemes/*.png',
            'config/*.yaml',
        ],
    },

    include_package_data=True,
    install_requires=['setuptools'],
    zip_safe=False,

    maintainer='mayumi',
    maintainer_email='mayumi@todo.todo',

    description='Interface facial do robo contador de historias',
    license='TODO: License declaration',

    extras_require={
        'test': ['pytest'],
    },

    entry_points={
        'console_scripts': [
            'face_node = robot_face.face_node:main',
        ],
    },
)
