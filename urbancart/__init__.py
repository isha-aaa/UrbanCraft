import pymysql
from django.db.backends.mysql.features import DatabaseFeatures

# Allow PyMySQL to act as a drop-in replacement for mysqlclient with Django
pymysql.version_info = (2, 2, 7, "final", 0)
pymysql.install_as_MySQLdb()


# Compatibility shim for XAMPP's bundled MariaDB 10.4.x with Django 6.x
@property
def _minimum_database_version(self):
    if self.connection.mysql_is_mariadb:
        return (10, 4)
    return (8, 0)


@property
def _can_return_columns_from_insert(self):
    return self.connection.mysql_is_mariadb and self.connection.mysql_version >= (10, 5)


@property
def _has_native_uuid_field(self):
    return self.connection.mysql_is_mariadb and self.connection.mysql_version >= (10, 7)


DatabaseFeatures.minimum_database_version = _minimum_database_version
DatabaseFeatures.can_return_columns_from_insert = _can_return_columns_from_insert
DatabaseFeatures.has_native_uuid_field = _has_native_uuid_field
