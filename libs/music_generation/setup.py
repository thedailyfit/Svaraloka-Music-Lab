from setuptools import setup, find_packages

setup(
    name="svaraloka-music-generation",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "scipy>=1.10.0",
    ],
    extras_require={
        "musicgen": ["audiocraft>=1.0.0", "torch>=2.0.0"],
    },
    description="Music generation wrappers for Svaraloka Music Lab",
)
