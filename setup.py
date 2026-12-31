import os
import re

from setuptools import setup

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "sqlalchemy_sqlany", "__init__.py")) as v:
    VERSION = re.search(r"__version__ = '(.*?)'", v.read()).group(1)

with open(os.path.join(HERE, "README.rst")) as readme:
    LONG_DESCRIPTION = readme.read()

setup(
    name="sqlalchemy_sqlany",
    version=VERSION,
    description="SAP Sybase SQL Anywhere dialect for SQLAlchemy",
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/x-rst",
    keywords="SAP Sybase SQLAnywhere SQLAlchemy",
    author="Graeme Perrow",
    author_email="graeme.perrow@sap.com",
    url="https://github.com/jamesrusso/sqlalchemy-sqlany",
    python_requires=">=3.10",
    install_requires=["sqlanydb >= 1.0.6", "sqlalchemy >= 2.0, < 2.2"],
    extras_require={"test": ["pytest"]},
    packages=["sqlalchemy_sqlany"],
    zip_safe=False,
    entry_points={
        "sqlalchemy.dialects": [
            "sqlalchemy_sqlany = sqlalchemy_sqlany:base.dialect",
        ]
    },
    license="Apache 2.0",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Topic :: Database",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
