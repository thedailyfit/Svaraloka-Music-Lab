from setuptools import setup, find_packages

setup(
    name="svaraloka-frequency-tools",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "scipy>=1.10.0",
    ],
    description="Binaural beat and frequency utilities for Svaraloka Music Lab",
)
