`parse_row('a,"b,c",d')` returns ['a', '"b', 'c"', 'd']. A quoted field may contain commas and must come back unquoted: ['a', 'b,c', 'd'].
