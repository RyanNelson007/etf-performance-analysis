create table etf_analysis(
day DATE,
close double precision,
high double precision,
low double precision,
open double precision,
volume bigint,
ticker varchar(10),
primary key (day, ticker));
