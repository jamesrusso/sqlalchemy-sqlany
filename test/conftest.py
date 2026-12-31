from sqlalchemy.dialects import registry

registry.register("sqlalchemy_sqlany", "sqlalchemy_sqlany.base", "dialect")
# the suite asks for "<database>+<driver>"
registry.register("sqlalchemy_sqlany.sqlanydb", "sqlalchemy_sqlany.base", "dialect")

from sqlalchemy.testing.plugin.pytestplugin import *
