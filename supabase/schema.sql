-- DukaanSaathi schema for Supabase (SQL Editor -> paste -> Run).
-- The backend also creates these tables automatically on first start, so this file is optional;
-- use it if you prefer to manage the schema yourself.
-- One row per kirana store. Each store logs in and only sees its own rows (shop_id below).
create table if not exists shops (
  id             serial primary key,
  name           varchar(120) not null,
  owner_name     varchar(120),
  login_id       varchar(60) not null unique,
  password_hash  varchar(255) not null,
  created_at     timestamp default (now() at time zone 'utc')
);

create table if not exists customers (
  shop_id     integer references shops(id),
  id          serial primary key,
  name        varchar(120) not null,
  phone       varchar(24),
  created_at  timestamp default (now() at time zone 'utc')
);

create table if not exists products (
  shop_id              integer references shops(id),
  id                   serial primary key,
  name                 varchar(120) not null,
  name_hi              varchar(120),
  aliases              text default '',
  unit                 varchar(20) default 'kg',
  stock                double precision default 0,
  low_stock_threshold  double precision default 5,
  price                double precision default 0,
  created_at           timestamp default (now() at time zone 'utc')
);

-- Balances are always derived from this table (udhaar minus repayment), never stored.
create table if not exists transactions (
  shop_id      integer references shops(id),
  id           serial primary key,
  type         varchar(20) not null check (type in ('sale','udhaar','repayment','expense','stock_in','stock_out')),
  amount       double precision default 0,
  customer_id  integer references customers(id),
  product_id   integer references products(id),
  quantity     double precision,
  stock_delta  double precision default 0,
  note         varchar(255),
  source       varchar(20) default 'manual',
  raw_text     text,
  created_at   timestamp default (now() at time zone 'utc')
);
create index if not exists ix_customers_shop on customers(shop_id);
create index if not exists ix_products_shop on products(shop_id);
create index if not exists ix_reminders_shop on reminders(shop_id);
create index if not exists ix_tx_shop     on transactions(shop_id);
create index if not exists ix_tx_type     on transactions(type);
create index if not exists ix_tx_customer on transactions(customer_id);
create index if not exists ix_tx_created  on transactions(created_at);

create table if not exists reminders (
  shop_id     integer references shops(id),
  id          serial primary key,
  text        varchar(255) not null,
  due_at      timestamp,
  done        boolean default false,
  created_at  timestamp default (now() at time zone 'utc')
);

-- The FastAPI server connects directly with the database password, so keep the Data API locked down:
alter table shops        enable row level security;
alter table customers    enable row level security;
alter table products     enable row level security;
alter table transactions enable row level security;
alter table reminders    enable row level security;
