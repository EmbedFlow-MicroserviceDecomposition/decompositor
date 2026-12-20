-- The repository's Nacos "prod" configs for admin, search and demo log in as reader/123456.
CREATE USER IF NOT EXISTS 'reader'@'%' IDENTIFIED BY '123456';
GRANT ALL PRIVILEGES ON mall.* TO 'reader'@'%';
