CREATE DATABASE IF NOT EXISTS customer_db;
CREATE DATABASE IF NOT EXISTS inventory_db;
CREATE DATABASE IF NOT EXISTS order_db;
CREATE DATABASE IF NOT EXISTS keycloak_db;
CREATE USER IF NOT EXISTS 'customer'@'%' IDENTIFIED BY 'customer-dev';
CREATE USER IF NOT EXISTS 'inventory'@'%' IDENTIFIED BY 'inventory-dev';
CREATE USER IF NOT EXISTS 'orders'@'%' IDENTIFIED BY 'orders-dev';
CREATE USER IF NOT EXISTS 'keycloak'@'%' IDENTIFIED BY 'keycloak-dev';
GRANT ALL PRIVILEGES ON customer_db.* TO 'customer'@'%';
GRANT ALL PRIVILEGES ON inventory_db.* TO 'inventory'@'%';
GRANT ALL PRIVILEGES ON order_db.* TO 'orders'@'%';
GRANT ALL PRIVILEGES ON keycloak_db.* TO 'keycloak'@'%';

