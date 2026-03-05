from setuptools import setup, find_packages

setup(
    name="svaraloka-audio-utils",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "scipy>=1.10.0",
        "soundfile>=0.12.0",
        "librosa>=0.10.0",
    ],
    extras_require={
        "full": ["essentia>=2.1b6"],
    },
    description="Audio I/O and feature extraction for Svaraloka Music Lab",
)
