* mg_prep.gms -- load community c into the working parameters.
* $INCLUDE inside a loop over c.
GHI(m,'norm',h)  = NormFactor(c,m)*GHI_all(c,m,h);
GHI(m,'cloud',h) = CloudFactor(c,m)*GHI_all(c,m,h);
D(m,dt,h)         = dem_mult*D_all(c,m,h);
HH               = HH_c(c);
