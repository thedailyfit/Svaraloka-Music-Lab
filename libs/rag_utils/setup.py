from setuptools import setup, find_packages

setup(
    name="svaraloka-rag-utils",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "qdrant-client>=1.7.0",
        "openai>=1.0.0",
    ],
    description="RAG pipeline utilities for Svaraloka Music Lab",
)
