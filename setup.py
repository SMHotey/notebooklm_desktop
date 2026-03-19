# setup.py (в корневой папке проекта, рядом с папкой notebooklm_desktop)
from setuptools import setup, find_packages

setup(
    name="notebooklm-desktop",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "PyQt6>=6.4.0",
        "qasync>=0.23.0",
        "notebooklm-py",
        "playwright>=1.35.0",
        "qtawesome>=1.2.0",
        "loguru>=0.7.0",
        "sqlalchemy>=2.0.0",
        "packaging>=23.0",
        "requests>=2.28.0",
    ],
    python_requires=">=3.12",
)