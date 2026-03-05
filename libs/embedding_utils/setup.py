from setuptools import setup, find_packages

setup(
    name="svaraloka-embedding-utils",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "qdrant-client>=1.7.0",
    ],
    extras_require={
        "clap": ["transformers>=4.30.0", "torch>=2.0.0"],
    },
    description="Audio embedding generation and vector DB utilities for Svaraloka",
)
