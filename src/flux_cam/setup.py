from setuptools import find_packages, setup

package_name = 'flux_cam'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    package_data={
        'flux_cam': ['class_translate_fr.py'],
    },
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools','piper-tts',],
    zip_safe=True,
    maintainer='lisa.nouri',
    maintainer_email='lisa.nouri@todo.todo',
    description='Package ROS2 pour détection et description d\'objets',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'flux_cam = flux_cam.flux_cam:main',
            'detection = flux_cam.detection:main',
            'description = flux_cam.description:main',
        ],
    },
)
