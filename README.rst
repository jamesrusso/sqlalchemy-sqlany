.. ***************************************************************************
.. Copyright (c) 2013 SAP AG or an SAP affiliate company. All rights reserved.
.. ***************************************************************************

sqlalchemy-sqlany
=================
This project provides a SQLAlchemy dialect for communicating with a SQL Anywhere
database server. It is built upon the Python SQL Anywhere Database Interface.

This is a maintained fork of https://github.com/sqlanywhere/sqlalchemy-sqlany,
whose last release (1.0.4) predates SQLAlchemy 2.

Changes in 2.0.0
----------------
* SQLAlchemy 2.0 and 2.1 are supported; older versions no longer are.
* Reflection, ``Table.create()`` / ``drop()`` and ``with_for_update()`` work
  again. They raised ``TypeError`` on SQLAlchemy 2.
* Compiled statements are cached. The SQL sent for a query is unchanged.
* ``limit(1)`` with an ``offset()`` works. It was a syntax error.
* Foreign keys are reflected with their own names and columns, and table
  comments and check constraints are reflected.

Known limits
------------
* SQL Anywhere has no ``TOP 0``. ``limit(0)`` returns every row, as it always
  has in this dialect.
* ``limit()`` on a ``UNION`` is ignored. Apply it to a select from a subquery.
* Date and time columns are returned as text, as ``sqlanydb`` supplies them.

Requirements
------------
The following software is required to use the SQL Anywhere dialect for SQLAlchemy:

* SQL Anywhere 11.0.1 or higher
* Python 3.10 or higher
* The Python SQL Anywhere Database Interface version 1.0.6 or later
* SQLAlchemy 2.0 or 2.1

Installing the required software
--------------------------------

The dialect uses the SQL Anywhere Python driver, which must also be installed.
If you are using pip to install the sqlalchemy-sqlany dialect, you can skip
this step since the SQL Anywhere Python driver will be installed as part of
that step.

The SQL Anywhere Database Interface for Python provides a Database API v2
compliant driver (see Python PEP 249) for accessing SQL Anywhere
databases from Python. The SQL Anywhere backend for Django is built on
top of this interface so installing it is required.
    
You can use pip to make this easy::

    $ pip install sqlanydb

Alternatively, you can obtain the Python SQL Anywhere Database Interface 
from https://github.com/sqlanywhere/sqlanydb. Install the driver by
downloading the source and running the following command::
    
    $ python setup.py install

Installing the sqlalchemy-sqlany dialect
----------------------------------------

Again, use pip to install this easily::

    $ pip install sqlalchemy-sqlany

This will install the SQL Anywhere python driver if it was not already installed.

Or you can obtain the dialect from 
https://github.com/sqlanywhere/sqlalchemy-sqlany/. Install the dialect by
downloading the source and running the following command::
    
    $ python setup.py install


Testing the dialect
-------------------

Once the Python SQL Anywhere Database Interface driver and the sqlalchemy-sqlany
dialect are installed, you can run the standard SQLAlchemy tests by following the
following instructions:

1. Create an empty database.
2. Start a SQL Anywhere server on that database. Make sure the server is
   listening for TCP/IP connections on the default port (2638) using 
   -x "tcpip(port=2638)".
3. Execute

::

     $ python run_tests.py

``test/test_dialect.py`` holds this dialect's own tests. Most only need
``sqlanydb`` installed. The rest create and drop tables, and run when
``SQLANY_TEST_URL`` names an empty scratch database::

     $ SQLANY_TEST_URL=sqlalchemy_sqlany://user:password@localhost:2638/scratch \
         pytest -p no:cacheprovider -c /dev/null --rootdir . test/test_dialect.py

License
-------
This package is licensed under the terms of the Apache License, Version 2.0. See
the LICENSE file for details.

Feedback and Questions
----------------------
For feedback on this project, or for general questions about using SQL Anywhere
please use the SQL Anywhere Forum at http://sqlanywhere-forum.sap.com/
